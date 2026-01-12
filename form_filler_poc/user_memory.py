"""
User Memory Store - Per-user vector database for form filling.

Each user has their own collection in the vector store, allowing:
- Personalized form filling
- Data isolation between users
- Semantic search over user's data
"""

import chromadb
from chromadb.config import Settings
from typing import Dict, List, Optional, Any
import logging
import hashlib

logger = logging.getLogger(__name__)


class UserMemoryStore:
    """
    Per-user vector memory store using ChromaDB.
    
    Each user gets their own collection, identified by user_id.
    Supports semantic search to find relevant data for form fields.
    """

    def __init__(self, persist_directory: Optional[str] = None):
        """
        Initialize the user memory store.
        
        Args:
            persist_directory: Optional directory to persist the database.
                              If None, uses in-memory storage.
        """
        if persist_directory:
            self.client = chromadb.PersistentClient(path=persist_directory)
        else:
            self.client = chromadb.Client(Settings(anonymized_telemetry=False))
        
        self._user_collections: Dict[str, Any] = {}
        self._user_data_cache: Dict[str, Dict[str, str]] = {}
        logger.info("UserMemoryStore initialized")

    def _get_collection_name(self, user_id: str) -> str:
        """Generate a valid collection name for a user."""
        # ChromaDB collection names must be 3-63 chars, alphanumeric with underscores
        safe_id = hashlib.md5(user_id.encode()).hexdigest()[:16]
        return f"user_{safe_id}"

    def _get_or_create_collection(self, user_id: str):
        """Get or create a collection for a user."""
        if user_id not in self._user_collections:
            collection_name = self._get_collection_name(user_id)
            self._user_collections[user_id] = self.client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            self._user_data_cache[user_id] = {}
            logger.info(f"Created/loaded collection for user: {user_id}")
        return self._user_collections[user_id]

    def add_user_profile(self, user_id: str, profile_data: Dict[str, str]) -> None:
        """
        Add or update a user's profile data.
        
        Args:
            user_id: Unique identifier for the user
            profile_data: Dictionary of field_name -> value pairs
                         e.g., {"first_name": "John", "email": "john@example.com"}
        """
        collection = self._get_or_create_collection(user_id)
        self._user_data_cache[user_id].update(profile_data)
        
        documents = []
        metadatas = []
        ids = []
        
        for key, value in profile_data.items():
            # Create searchable document with multiple variations
            doc = f"{key.replace('_', ' ')}: {value}. Field name: {key}. Value: {value}"
            documents.append(doc)
            metadatas.append({
                "field_name": key,
                "value": value,
                "user_id": user_id
            })
            ids.append(f"{user_id}_{key}")
        
        if documents:
            collection.upsert(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Added {len(documents)} fields for user {user_id}")

    def query_user_data(
        self, 
        user_id: str, 
        field_description: str, 
        n_results: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Query a user's data for relevant fields.
        
        Args:
            user_id: The user whose data to search
            field_description: Description of what we're looking for
                              e.g., "email address", "phone number"
            n_results: Number of results to return
            
        Returns:
            List of matches with field_name, value, and distance score
        """
        collection = self._get_or_create_collection(user_id)
        
        if collection.count() == 0:
            logger.warning(f"No data for user {user_id}")
            return []
        
        results = collection.query(
            query_texts=[field_description],
            n_results=min(n_results, collection.count())
        )
        
        matches = []
        if results and results["metadatas"] and results["distances"]:
            for metadata, distance in zip(results["metadatas"][0], results["distances"][0]):
                matches.append({
                    "field_name": metadata.get("field_name", ""),
                    "value": metadata.get("value", ""),
                    "distance": distance,  # Lower = more similar
                    "confidence": "high" if distance < 0.3 else "medium" if distance < 0.6 else "low"
                })
        
        logger.debug(f"Query '{field_description}' for user {user_id}: {len(matches)} matches")
        return matches

    def get_user_value(self, user_id: str, field_name: str) -> Optional[str]:
        """Get exact field value for a user."""
        if user_id in self._user_data_cache:
            return self._user_data_cache[user_id].get(field_name)
        return None

    def get_all_user_data(self, user_id: str) -> Dict[str, str]:
        """Get all stored data for a user."""
        return self._user_data_cache.get(user_id, {}).copy()

    def list_users(self) -> List[str]:
        """List all user IDs with stored data."""
        return list(self._user_data_cache.keys())

    def delete_user(self, user_id: str) -> None:
        """Delete all data for a user."""
        if user_id in self._user_collections:
            collection_name = self._get_collection_name(user_id)
            self.client.delete_collection(collection_name)
            del self._user_collections[user_id]
            del self._user_data_cache[user_id]
            logger.info(f"Deleted data for user {user_id}")

