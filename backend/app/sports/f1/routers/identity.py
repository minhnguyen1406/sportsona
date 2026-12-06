"""Season identity endpoints under /api/v1/f1 — the data behind the avatar
art (see services/identity.py)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.sports.f1.schemas.identity import ConstructorIdentityResponse, DriverIdentityResponse
from app.sports.f1.services import identity


router = APIRouter(tags=["F1 identity"])

_SEASON = Query(None, ge=1950, description="Season year; defaults to the latest season with results")


def _run(fn, *args):
    try:
        return fn(*args)
    except identity.IdentityError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get("/drivers/{driver_id}/identity", response_model=DriverIdentityResponse)
def driver_identity(driver_id: str, season: int | None = _SEASON, db: Session = Depends(get_db)):
    """Code, number, team colour and finishing record for one season."""
    return _run(identity.driver_identity, db, driver_id, season)


@router.get("/constructors/{constructor_id}/identity", response_model=ConstructorIdentityResponse)
def constructor_identity(constructor_id: str, season: int | None = _SEASON, db: Session = Depends(get_db)):
    """Team colour, drivers and points per round for one season."""
    return _run(identity.constructor_identity, db, constructor_id, season)
