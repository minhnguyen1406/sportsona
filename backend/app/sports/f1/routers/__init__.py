from fastapi import APIRouter

from app.sports.f1.routers.seasons import router as seasons_router
from app.sports.f1.routers.drivers import router as drivers_router
from app.sports.f1.routers.constructors import router as constructors_router
from app.sports.f1.routers.races import router as races_router
from app.sports.f1.routers.circuits import router as circuits_router
from app.sports.f1.routers.admin import router as admin_router
from app.sports.f1.routers.stats import router as stats_router
from app.sports.f1.routers.identity import router as identity_router

f1_router = APIRouter(prefix="/api/v1/f1", tags=["F1"])

f1_router.include_router(stats_router)
f1_router.include_router(identity_router)
f1_router.include_router(seasons_router)
f1_router.include_router(drivers_router)
f1_router.include_router(constructors_router)
f1_router.include_router(races_router)
f1_router.include_router(circuits_router)
f1_router.include_router(admin_router)
