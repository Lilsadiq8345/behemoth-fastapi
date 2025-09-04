"""
Mock MongoDB implementation for testing without a real MongoDB instance
"""

from typing import Dict, List, Any, Optional
import uuid


class MockCollection:
    def __init__(self, name: str):
        self.name = name
        self._documents: Dict[str, Dict] = {}
        self._counter = 0

    def _generate_id(self) -> str:
        return str(uuid.uuid4())

    async def insert_one(self, document: Dict[str, Any]) -> Dict[str, Any]:
        doc_id = self._generate_id()
        document["_id"] = doc_id
        self._documents[doc_id] = document.copy()
        return {"inserted_id": doc_id}

    async def find_one(self, filter_dict: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if "_id" in filter_dict:
            doc_id = str(filter_dict["_id"])
            return self._documents.get(doc_id)

        # Simple field matching
        for doc in self._documents.values():
            match = True
            for key, value in filter_dict.items():
                if doc.get(key) != value:
                    match = False
                    break
            if match:
                return doc
        return None

    async def find(self, filter_dict: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        if not filter_dict:
            return list(self._documents.values())

        results = []
        for doc in self._documents.values():
            match = True
            for key, value in filter_dict.items():
                if doc.get(key) != value:
                    match = False
                    break
            if match:
                results.append(doc)
        return results

    async def update_one(
        self, filter_dict: Dict[str, Any], update_dict: Dict[str, Any]
    ) -> Dict[str, Any]:
        doc = await self.find_one(filter_dict)
        if doc:
            doc_id = str(doc["_id"])
            if "$set" in update_dict:
                self._documents[doc_id].update(update_dict["$set"])
            elif "$push" in update_dict:
                # Handle $push operation for arrays
                for field, value in update_dict["$push"].items():
                    if field not in self._documents[doc_id]:
                        self._documents[doc_id][field] = []
                    self._documents[doc_id][field].append(value)
            else:
                self._documents[doc_id].update(update_dict)
            return {"matched_count": 1, "modified_count": 1}
        return {"matched_count": 0, "modified_count": 0}

    async def delete_one(self, filter_dict: Dict[str, Any]) -> Dict[str, Any]:
        doc = await self.find_one(filter_dict)
        if doc:
            doc_id = str(doc["_id"])
            del self._documents[doc_id]
            return {"deleted_count": 1}
        return {"deleted_count": 0}

    async def count_documents(self, filter_dict: Dict[str, Any] = None) -> int:
        docs = await self.find(filter_dict)
        return len(docs)


class MockDatabase:
    def __init__(self, name: str):
        self.name = name
        self._collections: Dict[str, MockCollection] = {}

    def __getitem__(self, collection_name: str) -> MockCollection:
        if collection_name not in self._collections:
            self._collections[collection_name] = MockCollection(collection_name)
        return self._collections[collection_name]

    def __getattr__(self, collection_name: str) -> MockCollection:
        return self[collection_name]


class MockMongoClient:
    def __init__(self, url: str):
        self.url = url
        self._databases: Dict[str, MockDatabase] = {}

    def __getitem__(self, database_name: str) -> MockDatabase:
        if database_name not in self._databases:
            self._databases[database_name] = MockDatabase(database_name)
        return self._databases[database_name]

    def close(self):
        pass


# Global mock instances
mock_client: MockMongoClient = None
mock_database: MockDatabase = None


async def get_database() -> MockDatabase:
    """Get mock MongoDB database instance"""
    global mock_database
    if mock_database is None:
        await connect_to_mongo()
    return mock_database


async def connect_to_mongo():
    """Create mock database connection"""
    global mock_client, mock_database
    from app.core.settings import get_settings

    settings = get_settings()

    mock_client = MockMongoClient(settings.MONGODB_URL)
    mock_database = mock_client[settings.MONGODB_DATABASE]
    print(f"Connected to Mock MongoDB database: {settings.MONGODB_DATABASE}")


async def close_mongo_connection():
    """Close mock database connection"""
    global mock_client
    if mock_client:
        mock_client.close()
