from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import settings

class MongoConnector:
    _client: AsyncIOMotorClient | None = None

    @classmethod
    def client(cls) -> AsyncIOMotorClient:
        if cls._client is None:
            cls._client = AsyncIOMotorClient(settings.MONGODB_URI)
        return cls._client

    @classmethod
    def master_db(cls) -> AsyncIOMotorDatabase:
        return cls.client()[settings.MASTER_DB_NAME]

mongo = MongoConnector
