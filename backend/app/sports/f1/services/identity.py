"""Season identity for a driver or a constructor — what the avatar art draws.

The art is data, not illustration: a driver's tile is their code, number and
team colour for one season plus that season's finishing record; a team's is
its colour plus its points per round. Everything comes from rows the sync
already stores, so the picture is right for any season and never needs
redrawing when a driver changes team or a team repaints.

Kept apart from ``stats.py`` on purpose: that module is the algorithm
showcase, this one is plain presentation loading.
"""

from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Constructor, Driver, DriverEntry, Race, RaceResult
from app.sports.f1.team_colors import default_team_color


class IdentityError(Exception):
    """Unknown driver/constructor, or no results to build an identity from."""


def is_classified(status: str | None) -> bool:
    """True when the driver was classified at the flag.

    ``position`` alone can't tell: FastF1 fills it for retirements too (the
    classified order), so a DNF would otherwise look like a P19 finish.
    Classified statuses are "Finished", "Lapped" and the "+1 Lap" family.
    """
    if not status:
        return False
    return status in ("Finished", "Lapped") or status.startswith("+")


def _latest_season(db: Session, column, entity_id: str) -> int | None:
    """Most recent season in which the driver/constructor has a result."""
    return (
        db.query(func.max(Race.season))
        .join(RaceResult, RaceResult.race_id == Race.id)
        .filter(column == entity_id)
        .scalar()
    )


def _results(db: Session, column, entity_id: str, season: int) -> list[tuple[RaceResult, int]]:
    """(result, round) pairs for one season, in round order."""
    return (
        db.query(RaceResult, Race.round)
        .join(Race, Race.id == RaceResult.race_id)
        .filter(column == entity_id, Race.season == season)
        .order_by(Race.round.asc())
        .all()
    )


def season_marks(db: Session, season: int) -> tuple[dict[str, dict], dict[str, str | None]]:
    """Avatar data for every driver and team in a season, for list views.

    Returns ``(by_driver, colour_by_constructor)`` from one query over the
    season's entries, so a standings table doesn't issue a lookup per row.
    A driver who changed team mid-season keeps the mark of their latest entry.
    """
    entries = db.query(DriverEntry).filter(DriverEntry.season == season).order_by(DriverEntry.id.asc()).all()
    by_driver: dict[str, dict] = {}
    by_constructor: dict[str, str | None] = {}
    for e in entries:
        color = e.team_color or default_team_color(e.constructor_id)
        by_driver[e.driver_id] = {"code": e.driver_code, "team_color": color}
        by_constructor[e.constructor_id] = by_constructor.get(e.constructor_id) or color
    return by_driver, by_constructor


def driver_identity(db: Session, driver_id: str, season: int | None = None) -> dict:
    driver = db.query(Driver).filter(Driver.driver_id == driver_id).first()
    if driver is None:
        raise IdentityError(f"Unknown driver: {driver_id}")
    if season is None:
        season = _latest_season(db, RaceResult.driver_id, driver_id)
    rows = _results(db, RaceResult.driver_id, driver_id, season) if season is not None else []
    if not rows:
        raise IdentityError(f"No results for {driver_id}" + (f" in {season}" if season else ""))

    # A driver can change team mid-season; the identity follows the seat they
    # ended the season in, which is the team of their latest result.
    constructor_id = rows[-1][0].constructor_id
    constructor = db.query(Constructor).filter(Constructor.constructor_id == constructor_id).first()
    entry = (
        db.query(DriverEntry)
        .filter(
            DriverEntry.season == season,
            DriverEntry.driver_id == driver_id,
            DriverEntry.constructor_id == constructor_id,
        )
        .first()
    )
    return {
        "driver_id": driver.driver_id,
        "name": f"{driver.given_name} {driver.family_name}".strip(),
        "family_name": driver.family_name,
        "season": season,
        "code": entry.driver_code if entry else None,
        "number": entry.driver_number if entry else None,
        "constructor": {
            "constructor_id": constructor_id,
            "name": constructor.name if constructor else constructor_id,
            "color": (entry.team_color if entry else None) or default_team_color(constructor_id),
        },
        "rounds": [
            {
                "round": round_number,
                "position": result.position,
                "classified": is_classified(result.status),
                "points": result.points or 0.0,
            }
            for result, round_number in rows
        ],
    }


def constructor_identity(db: Session, constructor_id: str, season: int | None = None) -> dict:
    constructor = db.query(Constructor).filter(Constructor.constructor_id == constructor_id).first()
    if constructor is None:
        raise IdentityError(f"Unknown constructor: {constructor_id}")
    if season is None:
        season = _latest_season(db, RaceResult.constructor_id, constructor_id)
    rows = _results(db, RaceResult.constructor_id, constructor_id, season) if season is not None else []
    if not rows:
        raise IdentityError(f"No results for {constructor_id}" + (f" in {season}" if season else ""))

    # Team points per round = the sum over its cars. Rounds arrive sorted, so
    # one pass with a running bucket is enough.
    points_by_round: dict[int, float] = {}
    for result, round_number in rows:
        points_by_round[round_number] = points_by_round.get(round_number, 0.0) + (result.points or 0.0)

    entries = (
        db.query(DriverEntry)
        .join(Driver, Driver.driver_id == DriverEntry.driver_id)
        .filter(DriverEntry.season == season, DriverEntry.constructor_id == constructor_id)
        .order_by(DriverEntry.driver_number.asc())
        .all()
    )
    color = next((e.team_color for e in entries if e.team_color), None) or default_team_color(constructor_id)
    return {
        "constructor_id": constructor.constructor_id,
        "name": constructor.name,
        "season": season,
        "color": color,
        "drivers": [
            {
                "driver_id": e.driver_id,
                "name": f"{e.driver.given_name} {e.driver.family_name}".strip(),
                "code": e.driver_code,
                "number": e.driver_number,
            }
            for e in entries
        ],
        "rounds": [{"round": r, "points": p} for r, p in points_by_round.items()],
    }
