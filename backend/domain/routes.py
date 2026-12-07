"""Mount toolbox stock and drier evidence workflows."""
from fastapi import APIRouter

from domain import drying_routes, furnace_routes, inventory_routes

router = APIRouter()
router.include_router(inventory_routes.router)
router.include_router(drying_routes.router)
router.include_router(furnace_routes.router)
