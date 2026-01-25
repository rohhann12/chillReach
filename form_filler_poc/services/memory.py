"""
Memory Store for the Form Filler POC.

Uses ChromaDB for semantic search over user data to find relevant
information for filling form fields.
"""

import chromadb
from chromadb.config import Settings
from typing import Dict, List, Optional, Any
import json
import logging

logger = logging.getLogger(__name__)


class MemoryStore:
    """
    Vector-based memory store for user data.
    
    Stores user information (name, email, address, etc.) and allows
    semantic search to find relevant data for form fields.
    """

    def __init__(self, collection_name: str = "user_data", persist_directory: Optional[str] = None):
        """
        Initialize the memory store.
        
        Args:
            collection_name: Name of the ChromaDB collection
            persist_directory: Optional directory to persist the database
        """
        if persist_directory:
            self.client = chromadb.PersistentClient(path=persist_directory)
        else:
            self.client = chromadb.Client(Settings(anonymized_telemetry=False))
        
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        self._user_data: Dict[str, str] = {}
        logger.info(f"MemoryStore initialized with collection: {collection_name}")

    def add_user_data(self, data: Dict[str, str]) -> None:
        """
        Add user data to the memory store.
        
        Args:
            data: Dictionary of field_name -> value pairs
                  e.g., {"first_name": "John", "email": "john@example.com"}
        """
        self._user_data.update(data)
        
        # Add each field to ChromaDB for semantic search
        documents = []
        metadatas = []
        ids = []
        
        for key, value in data.items():
            # Create a searchable document combining key and value
            doc = f"{key}: {value}"
            documents.append(doc)
            metadatas.append({"field_name": key, "value": value})
            ids.append(f"user_data_{key}")
        
        if documents:
            # Upsert to handle updates
            self.collection.upsert(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Added {len(documents)} user data fields to memory")

    def query(self, field_description: str, n_results: int = 3) -> List[Dict[str, Any]]:
        """
        Query the memory store for relevant user data.
        
        Args:
            field_description: Description of the form field (e.g., "email address", "first name")
            n_results: Number of results to return
            
        Returns:
            List of matching data with field names and values
        """
        if self.collection.count() == 0:
            logger.warning("Memory store is empty")
            return []
        
        results = self.collection.query(
            query_texts=[field_description],
            n_results=min(n_results, self.collection.count())
        )
        
        matches = []
        if results and results["metadatas"]:
            for metadata in results["metadatas"][0]:
                matches.append({
                    "field_name": metadata.get("field_name", ""),
                    "value": metadata.get("value", "")
                })
        
        logger.debug(f"Query '{field_description}' returned {len(matches)} matches")
        return matches

    def get_value(self, field_name: str) -> Optional[str]:
        """Get a specific value by exact field name."""
        return self._user_data.get(field_name)

    def get_all_data(self) -> Dict[str, str]:
        """Get all stored user data."""
        return self._user_data.copy()

    def get_best_match(self, field_description: str) -> Optional[str]:
        """
        Get the best matching value for a field description.
        
        Args:
            field_description: Description of the form field
            
        Returns:
            The best matching value, or None if no match found
        """
        matches = self.query(field_description, n_results=1)
        if matches:
            return matches[0].get("value")
        return None

    def clear(self) -> None:
        """Clear all data from the memory store."""
        self._user_data.clear()
        # Delete and recreate collection
        self.client.delete_collection(self.collection.name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection.name,
            metadata={"hnsw:space": "cosine"}
        )
        logger.info("Memory store cleared")

