#!/usr/bin/env python3
"""Nightly data sync daemon — keeps the current F1 season fresh.

Runs as its own container (see the `sportsona-scheduler` service in
docker-compose.yml). Once a day at SYNC_HOUR_UTC it syncs the current
season's schedule, race results, qualifying, and standings. Each step is
independently fault-isolated: one failed round never aborts the run, and a
failed run never kills the daemon — it just logs, alerts, and waits for
tomorrow.

On boot the daemon checks whether any completed race this season is missing
results (the signature of downtime across a race weekend) and runs a
catch-up sync if so, so an outage heals itself on restart.

Between nightly runs it re-checks for missing rounds every
STALE_RECHECK_MINUTES and syncs just those rounds, so a race that finishes on
Sunday afternoon appears within the hour instead of at the next 04:00 run.

Configuration (env):
    SYNC_HOUR_UTC     Hour of day (0-23) to run. Default 4 — after even the
                      latest-finishing race days, before most users wake.
    SYNC_ON_STARTUP   "1" to always run one sync at boot, even when nothing
                      looks stale, then fall into the daily schedule.
    STALE_RECHECK_MINUTES
                      How often to look for completed rounds with no results
                      between nightly runs. Default 60.
    ALERT_EMAIL       Where to send a summary when a sync pass has failures.
                      Empty = log-only (delivery uses common.email, so it
                      also needs RESEND_API_KEY to actually send).
"""
from __future__ import annotations

import logging
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("scheduled_sync")

SYNC_HOUR_UTC = int(os.environ.get("SYNC_HOUR_UTC", "4"))
SYNC_ON_STARTUP = os.environ.get("SYNC_ON_STARTUP", "0") == "1"
ALERT_EMAIL = os.environ.get("ALERT_EMAIL", "").strip()
STALE_RECHECK_S = int(os.environ.get("STALE_RECHECK_MINUTES", "60")) * 60

# How long to keep retrying the boot-time staleness check while the DB is
# still coming up (compose healthchecks cover the normal path; this covers
# a scheduler that outlives a DB restart).
_BOOT_RETRIES = 12
_BOOT_RETRY_DELAY_S = 10


def _current_season() -> int:
    return datetime.now(timezone.utc).year


def _seconds_until_next_run() -> float:
    now = datetime.now(timezone.utc)
    next_run = now.replace(hour=SYNC_HOUR_UTC, minute=0, second=0, microsecond=0)
    if next_run <= now:
        next_run += timedelta(days=1)
    return (next_run - now).total_seconds()


def _rounds_missing_results() -> list[int] | None:
    """Rounds this season whose race date has arrived but have no results.

    Includes today's race: on race day the hourly re-check keeps asking until
    the classification is published. Returns None when the DB can't be
    reached (caller decides how to retry).
    """
    from app.core.database import SessionLocal
    from app.models import Race, RaceResult

    db = SessionLocal()
    try:
        rows = (
            db.query(Race.round)
            .filter(
                Race.season == _current_season(),
                Race.date <= date.today(),
                # A row without a position is a placeholder, not a result.
                ~db.query(RaceResult.id)
                .filter(RaceResult.race_id == Race.id, RaceResult.position.isnot(None))
                .exists(),
            )
            .order_by(Race.round)
            .all()
        )
        return [r.round for r in rows]
    except Exception:
        logger.exception("Staleness check failed (DB not ready?)")
        return None
    finally:
        db.close()


def _send_alert(subject: str, body: str) -> None:
    """Best-effort failure notification. Never raises."""
    if not ALERT_EMAIL:
        logger.warning("ALERT (no ALERT_EMAIL set): %s\n%s", subject, body)
        return
    try:
        from app.common.email import get_email_service

        get_email_service().send(to=ALERT_EMAIL, subject=subject, body=body)
        logger.info("Alert sent to %s: %s", ALERT_EMAIL, subject)
    except Exception:
        logger.exception("Alert delivery failed for: %s", subject)


def run_sync(rounds: list[int] | None = None) -> list[str]:
    """One sync pass for the current season.

    With ``rounds=None`` this is the full nightly pass: schedule, every
    completed round, standings. With an explicit list it syncs only those
    rounds (plus standings) and bypasses the FastF1 cache, because a cached
    "not published yet" response would otherwise hide the result for hours.

    Never raises; returns a list of human-readable failure descriptions
    (empty = clean pass).
    """
    # Imports deferred so a transient DB outage at boot doesn't kill the
    # daemon before its first retry.
    from app.core.database import SessionLocal
    from app.sports.f1.services import F1DataService

    year = _current_season()
    failures: list[str] = []
    targeted = rounds is not None
    logger.info("Sync starting for season %s%s", year, f" (rounds {rounds})" if targeted else "")
    db = SessionLocal()
    try:
        if targeted:
            import fastf1

            with fastf1.Cache.disabled():
                _sync_rounds(db, F1DataService(db), year, rounds, failures)
        else:
            _sync_rounds(db, F1DataService(db), year, None, failures)
        logger.info("Sync finished for season %s (%s failures)", year, len(failures))
    except Exception as exc:
        logger.exception("Sync pass failed at the top level")
        failures.append(f"top-level: {exc}")
    finally:
        db.close()
    return failures


def _sync_rounds(db, service, year: int, rounds: list[int] | None, failures: list[str]) -> None:
    """Body of one sync pass; appends to ``failures`` instead of raising."""
    from app.models import Race

    if rounds is None:
        try:
            stats = service.sync_season(year)
            logger.info("Season sync: %s", stats)
        except Exception as exc:
            db.rollback()
            logger.exception("Season sync failed — continuing with results")
            failures.append(f"season schedule: {exc}")

    query = db.query(Race).filter(Race.season == year, Race.date <= date.today())
    if rounds is not None:
        query = query.filter(Race.round.in_(rounds))
    completed = query.order_by(Race.round).all()
    for race in completed:
        rd, rname = race.round, race.name
        try:
            results = service.sync_race_results(year, rd)
            logger.info("Results R%s (%s): %s rows", rd, rname, len(results))
            # An empty classification for a race that is already over is
            # a failure, not a quiet success: upstream swallowed an error
            # (typically its rate limit). Today's race is allowed to be
            # empty — it may not have run yet.
            if not results and race.date < date.today():
                failures.append(f"results R{rd} ({rname}): no rows returned")
        except Exception as exc:
            db.rollback()
            logger.exception("Results R%s (%s) failed", rd, rname)
            failures.append(f"results R{rd} ({rname}): {exc}")
        try:
            quali = service.sync_qualifying_results(year, rd)
            logger.info("Qualifying R%s (%s): %s rows", rd, rname, len(quali))
        except Exception as exc:
            db.rollback()
            logger.exception("Qualifying R%s (%s) failed", rd, rname)
            failures.append(f"qualifying R{rd} ({rname}): {exc}")
        if (race.format or "").startswith("sprint"):
            try:
                sprint = service.sync_sprint_results(year, rd)
                logger.info("Sprint R%s (%s): %s rows", rd, rname, len(sprint))
            except Exception as exc:
                db.rollback()
                logger.exception("Sprint R%s (%s) failed", rd, rname)
                failures.append(f"sprint R{rd} ({rname}): {exc}")

    try:
        standings = service.sync_standings(year)
        logger.info("Standings sync: %s", standings)
    except Exception as exc:
        db.rollback()
        logger.exception("Standings sync failed")
        failures.append(f"standings: {exc}")


def run_sync_and_report(trigger: str) -> None:
    failures = run_sync()
    if failures:
        _send_alert(
            subject=f"[Sportsona] {trigger} sync had {len(failures)} failure(s)",
            body="The following sync steps failed:\n\n"
            + "\n".join(f"- {f}" for f in failures)
            + "\n\nSee the sportsona-scheduler container logs for tracebacks.",
        )


def catch_up_if_stale() -> None:
    """At boot: if completed races are missing results, sync immediately.

    This is what heals a multi-day outage — the missed nightly runs are
    detected from the data itself, not from any schedule bookkeeping.
    """
    for attempt in range(_BOOT_RETRIES):
        missing = _rounds_missing_results()
        if missing is not None:
            break
        time.sleep(_BOOT_RETRY_DELAY_S)
    else:
        _send_alert(
            subject="[Sportsona] scheduler cannot reach the database",
            body=f"Staleness check failed {_BOOT_RETRIES} times at boot. "
            "The nightly sync will keep trying on schedule.",
        )
        return

    if missing:
        logger.info("Catch-up: rounds %s have no results — syncing now", missing)
        run_sync_and_report("catch-up")
    else:
        logger.info("Data is current — no catch-up needed")


def recheck_stale() -> None:
    """Between nightly runs: sync any round whose results are still missing.

    Log-only on failure — an hourly alert for a race that simply has not been
    published yet would be noise; the nightly pass still alerts.
    """
    missing = _rounds_missing_results()
    if not missing:
        return
    logger.info("Re-check: rounds %s have no results — syncing them", missing)
    failures = run_sync(rounds=missing)
    if failures:
        logger.warning("Re-check finished with %s failure(s): %s", len(failures), "; ".join(failures))


def main() -> None:
    logger.info(
        "Scheduler up. Daily sync at %02d:00 UTC%s.",
        SYNC_HOUR_UTC,
        " (plus one run now)" if SYNC_ON_STARTUP else "",
    )
    if SYNC_ON_STARTUP:
        run_sync_and_report("startup")
    else:
        catch_up_if_stale()

    next_nightly = time.time() + _seconds_until_next_run()
    logger.info("Next nightly sync in %.1f hours", (next_nightly - time.time()) / 3600)
    while True:
        time.sleep(max(1.0, min(STALE_RECHECK_S, next_nightly - time.time())))
        if time.time() >= next_nightly:
            run_sync_and_report("nightly")
            next_nightly = time.time() + _seconds_until_next_run()
            logger.info("Next nightly sync in %.1f hours", (next_nightly - time.time()) / 3600)
        else:
            recheck_stale()


if __name__ == "__main__":
    main()
