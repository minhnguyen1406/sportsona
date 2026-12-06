from typing import Optional

from pydantic import BaseModel

from app.sports.f1.schemas.driver import DriverResponse
from app.sports.f1.schemas.constructor import ConstructorResponse


class DriverStandingResponse(BaseModel):
    id: int
    season: int
    round: int
    position: int
    points: float
    wins: int
    driver: DriverResponse
    # What the row's avatar tile draws (see services/identity.py). None for
    # seasons with no entry list or no known team colour.
    code: Optional[str] = None
    team_color: Optional[str] = None

    model_config = {"from_attributes": True}


class ConstructorStandingResponse(BaseModel):
    id: int
    season: int
    round: int
    position: int
    points: float
    wins: int
    constructor: ConstructorResponse
    color: Optional[str] = None

    model_config = {"from_attributes": True}
