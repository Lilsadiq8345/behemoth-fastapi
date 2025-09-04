from app.core.mongodb_mock import get_database


async def get_db():
    """Get MongoDB database instance"""
    return await get_database()
