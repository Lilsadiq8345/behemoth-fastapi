from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import MongoClient
from app.core.settings import get_settings

settings = get_settings()

# MongoDB connection
client: AsyncIOMotorClient = None
database: AsyncIOMotorDatabase = None


async def get_database() -> AsyncIOMotorDatabase:
    """Get MongoDB database instance"""
    global database
    if database is None:
        await connect_to_mongo()
    return database


async def connect_to_mongo():
    """Create database connection"""
    global client, database
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    database = client[settings.MONGODB_DATABASE]


async def close_mongo_connection():
    """Close database connection"""
    global client
    if client:
        client.close()
