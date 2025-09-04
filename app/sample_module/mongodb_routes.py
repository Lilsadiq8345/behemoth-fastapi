from fastapi import APIRouter, Depends

from app.common.mongodb_dependencies import get_db
from app.common.schemas import ResponseSchema

router = APIRouter()


@router.get("", response_model=ResponseSchema)
async def sample_endpoint(db=Depends(get_db)):
    """Sample endpoint to test the API"""
    return {
        "msg": "Custom Logo API is running",
        "data": {
            "website": "/static/logo.svg",
            "email": "admin@customlogo.com",
            "logo_url": "/static/logo.svg",
            "api_version": "1.0.0",
        },
        "logo_url": "/static/logo.svg",
    }
