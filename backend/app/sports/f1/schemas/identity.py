from typing import Optional

from pydantic import BaseModel


class IdentityConstructor(BaseModel):
    constructor_id: str
    name: str
    # "#RRGGBB" for 2018+ seasons; None before that (no upstream colour).
    color: Optional[str] = None


class DriverRound(BaseModel):
    round: int
    position: Optional[int] = None
    classified: bool
    points: float


class DriverIdentityResponse(BaseModel):
    driver_id: str
    name: str
    family_name: str
    season: int
    code: Optional[str] = None
    number: Optional[int] = None
    constructor: IdentityConstructor
    rounds: list[DriverRound]


class IdentityDriver(BaseModel):
    driver_id: str
    name: str
    code: Optional[str] = None
    number: Optional[int] = None


class ConstructorRound(BaseModel):
    round: int
    points: float


class ConstructorIdentityResponse(BaseModel):
    constructor_id: str
    name: str
    season: int
    color: Optional[str] = None
    drivers: list[IdentityDriver]
    rounds: list[ConstructorRound]
