from fastapi import APIRouter

from app.core.tags import RouteTags
from app.events.mongodb_routes import router as base_router


router = APIRouter()
tags = RouteTags()

router.include_router(base_router, prefix="/events", tags=[tags.EVENTS])



