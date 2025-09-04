from fastapi import APIRouter

from app.core.tags import RouteTags
from app.users.mongodb_routes import router as base_router


router = APIRouter()
tags = RouteTags()

router.include_router(base_router, prefix="/users", tags=[tags.USERS])
