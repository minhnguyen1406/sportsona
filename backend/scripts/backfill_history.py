#!/usr/bin/env python3
"""Backfill F1 history without tripping the upstream rate limit.

    python -m scripts.backfill_history                  # everything, 1950 → now
    python -m scripts.backfill_history --from-year 2010 --to-year 2015

Looping ``sync_f1_data`` over the years does not work for a full backfill:
upstream allows 500 requests an hour, each year starts a fresh process (so
FastF1's own limiter forgets what it spent), and once the budget is gone the
remaining rounds come back empty and the loop carries on. This script is the
patient version:

* **Resumable.** Every unit of work (a season's entry list, one round's
  results, one round's qualifying, a season's standings) is skipped when the
  database already has it, so a restart picks up where it stopped and a second
  run only spends requests on the gaps.
* **Paced.** It pauses between units so a long run stays under the hourly
  budget instead of sprinting into it.
* **Backs off.** A throttled or empty response sleeps and retries the same
  unit; only after ``--max-retries`` does it record a gap and move on.

Seasons from ``--results-from`` (default 2010) get results, qualifying,
sprints and standings; earlier seasons get the schedule and entry list only,
matching what the app shows for them.
"""
from __future__ import annotations

import argparse
import logging
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("backfill")

# Substrings that mean "you are going too fast", from FastF1's own limiter,
# from the HTTP layer, and from Ergast's wrapper (which reports a 429 as an
# invalid request).
_THROTTLE_MARKERS = ("calls/h", "calls/s", "429", "too many requests", "rate limit", "invalid request to ergast")


_EMPTY_RETRIES = 2


class EmptyResponse(Exception):
    """Upstream answered with no rows for something that must have some."""


def is_throttled(exc: BaseException) -> bool:
    """True when the failure looks like rate limiting rather than bad data.

    An empty classification counts: FastF1 swallows the limiter's error and
    hands back an empty table, so "no rows for a race that was run" is the
    usual way throttling shows up.
    """
    if isinstance(exc, EmptyResponse):
        return True
    text = str(exc).lower()
    return type(exc).__name__ == "RateLimitExceededError" or any(m in text for m in _THROTTLE_MARKERS)


def run_unit(label: str, work, *, db, pause: float, backoff: float, max_retries: int, gaps: list[str]) -> None:
    """Run one unit of work with retry-on-throttle, then pause.

    ``work`` returns the number of rows it wrote. Never raises: a unit that
    still fails after its retries is appended to ``gaps`` so the run finishes
    and reports what is missing instead of stopping at the first bad round.
    """
    for attempt in range(1, max_retries + 2):
        try:
            rows = work()
            logger.info("%s: %s rows", label, rows)
            break
        except Exception as exc:  # noqa: BLE001 — every failure is reported, none is fatal
            db.rollback()
            # An empty answer is only probably throttling — it can also be a
            # session that never ran — so it earns fewer waits than a clear 429.
            allowed = min(max_retries, _EMPTY_RETRIES) if isinstance(exc, EmptyResponse) else max_retries
            if is_throttled(exc) and attempt <= allowed:
                logger.warning("%s: throttled (%s) — waiting %.0f min, retry %s/%s",
                               label, str(exc)[:80], backoff / 60, attempt, allowed)
                time.sleep(backoff)
                continue
            logger.error("%s: gave up — %s", label, str(exc)[:200])
            gaps.append(f"{label}: {str(exc)[:120]}")
            break
    time.sleep(pause)


def _nonempty(rows, what: str) -> int:
    if not rows:
        raise EmptyResponse(f"no {what} returned")
    return len(rows)


def backfill_season(db, service, year: int, *, with_results: bool, unit) -> None:
    """Fill in whatever one season is missing. ``unit(label, work)`` runs a unit."""
    from sqlalchemy import func

    from app.models import DriverEntry, DriverStanding, QualifyingResult, Race, RaceResult, SprintResult

    have_races = db.query(func.count(Race.id)).filter(Race.season == year).scalar()
    have_entries = db.query(func.count(DriverEntry.id)).filter(DriverEntry.season == year).scalar()
    # The current season's schedule and entry list can still change; past
    # seasons are fixed once both exist.
    if not have_races or not have_entries or year >= datetime.now(timezone.utc).year:
        unit(f"{year} schedule + entries", lambda: service.sync_season(year)["races"])
    if not with_results:
        return

    races = (
        db.query(Race)
        .filter(Race.season == year, Race.date < date.today())
        .order_by(Race.round)
        .all()
    )
    race_ids = [r.id for r in races]

    def done(model) -> set[int]:
        if not race_ids:
            return set()
        # Rows without a single position are placeholders from a fetch that
        # failed upstream, so that session still counts as missing.
        return {
            row[0]
            for row in db.query(model.race_id)
            .filter(model.race_id.in_(race_ids), model.position.isnot(None))
            .distinct()
        }

    with_res, with_quali, with_sprint = done(RaceResult), done(QualifyingResult), done(SprintResult)
    for race in races:
        # Bind the round now: these lambdas run later, inside run_unit.
        rd, rid = race.round, race.id
        if rid not in with_res:
            unit(f"{year} R{rd} results", lambda rd=rd: _nonempty(service.sync_race_results(year, rd), "results"))
        if rid not in with_quali:
            unit(f"{year} R{rd} qualifying",
                 lambda rd=rd: _nonempty(service.sync_qualifying_results(year, rd), "qualifying rows"))
        if (race.format or "").startswith("sprint") and rid not in with_sprint:
            unit(f"{year} R{rd} sprint", lambda rd=rd: _nonempty(service.sync_sprint_results(year, rd), "sprint rows"))

    if races and not db.query(func.count(DriverStanding.id)).filter(DriverStanding.season == year).scalar():
        unit(f"{year} standings",
             lambda: _nonempty(range(service.sync_standings(year)["driver_standings"]), "standings"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Paced, resumable F1 history backfill")
    this_year = datetime.now(timezone.utc).year
    parser.add_argument("--from-year", type=int, default=1950)
    parser.add_argument("--to-year", type=int, default=this_year)
    parser.add_argument("--results-from", type=int, default=2010,
                        help="First season to sync results/qualifying/standings for (earlier = entry lists only)")
    parser.add_argument("--pause", type=float, default=6.0, help="Seconds to wait after each unit of work")
    parser.add_argument("--backoff", type=float, default=900.0, help="Seconds to wait when throttled")
    parser.add_argument("--max-retries", type=int, default=5, help="Throttle retries per unit before recording a gap")
    args = parser.parse_args()

    import fastf1

    from app.core.database import SessionLocal
    from app.sports.f1.services import F1DataService

    # FastF1 narrates every request and logs a traceback for each optional
    # feed it can't reach; at backfill volume that buries the progress lines
    # this script exists to show. Its loggers manage their own levels, so the
    # reliable place to drop them is at the handler.
    fastf1.set_log_level("ERROR")
    for handler in logging.getLogger().handlers:
        handler.addFilter(lambda record: not record.name.startswith("fastf1"))

    gaps: list[str] = []
    db = SessionLocal()
    try:
        service = F1DataService(db)

        def unit(label, work):
            run_unit(label, work, db=db, pause=args.pause, backoff=args.backoff,
                     max_retries=args.max_retries, gaps=gaps)

        # Newest first: recent seasons are what people open.
        # Uncached, because a retry served from cache would repeat the same
        # failed answer; finished work is skipped by the database check.
        with fastf1.Cache.disabled():
            for year in range(args.to_year, args.from_year - 1, -1):
                backfill_season(db, service, year, with_results=year >= args.results_from, unit=unit)
    finally:
        db.close()

    if gaps:
        logger.warning("BACKFILL_DONE with %s gap(s) — re-run to retry them:\n%s", len(gaps), "\n".join(gaps))
    else:
        logger.info("BACKFILL_DONE clean")


if __name__ == "__main__":
    main()
