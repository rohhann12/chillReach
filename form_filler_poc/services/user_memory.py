"""
User Memory Store - Per-user vector database for form filling.

Supports:
- ChromaDB Cloud for production
- Sectioned data storage (personal, education, work, etc.)
- Hierarchical search: section -> field
- Per-user data isolation
"""

import chromadb
from chromadb.config import Settings
from typing import Dict, List, Optional, Any
import logging
import hashlib
import os

logger = logging.getLogger(__name__)

# Predefined sections for organizing user data
SECTIONS = [
    "personal_details",
    "contact",
    "education",
    "work_experience",
    "skills",
    "certifications",
    "projects",
    "preferences",
    "documents",
    "other"
]


class UserMemoryStore:
    """
    Per-user vector memory store using ChromaDB Cloud.

    Features:
    - Sectioned storage: data organized by sections (personal, education, etc.)
    - Hierarchical search: first match section, then field within section
    - ChromaDB Cloud integration for production use
    """

    def __init__(
        self,
        persist_directory: Optional[str] = None,
        use_cloud: bool = True
    ):
        """
        Initialize the user memory store.

        Args:
            persist_directory: Optional directory for local persistence (ignored if use_cloud=True)
            use_cloud: Whether to use ChromaDB Cloud (default: True)
        """
        self.use_cloud = use_cloud

        if use_cloud:
            api_key = os.getenv("CHROMA_API_KEY")
            tenant = os.getenv("CHROMA_TENANT")
            database = os.getenv("CHROMA_DATABASE")

            if api_key and tenant and database:
                self.client = chromadb.CloudClient(
                    api_key=api_key,
                    tenant=tenant,
                    database=database
                )
                logger.info(f"UserMemoryStore initialized with ChromaDB Cloud (tenant: {tenant[:8]}...)")
            else:
                logger.warning("ChromaDB Cloud credentials not found, falling back to local")
                self.client = chromadb.Client(Settings(anonymized_telemetry=False))
                self.use_cloud = False
        elif persist_directory:
            self.client = chromadb.PersistentClient(path=persist_directory)
            logger.info(f"UserMemoryStore initialized with local persistence: {persist_directory}")
        else:
            self.client = chromadb.Client(Settings(anonymized_telemetry=False))
            logger.info("UserMemoryStore initialized with in-memory storage")

        self._user_collections: Dict[str, Dict[str, Any]] = {}  # user_id -> {section: collection}
        self._user_data_cache: Dict[str, Dict[str, Dict[str, str]]] = {}  # user_id -> {section: {field: value}}

    def _get_collection_name(self, user_id: str, section: str) -> str:
        """Generate a valid collection name for a user's section."""
        # ChromaDB collection names must be 3-63 chars, alphanumeric with underscores
        safe_id = hashlib.md5(user_id.encode()).hexdigest()[:12]
        safe_section = section[:20].replace("-", "_")
        return f"u_{safe_id}_{safe_section}"

    def _get_or_create_collection(self, user_id: str, section: str):
        """Get or create a collection for a user's section."""
        if user_id not in self._user_collections:
            self._user_collections[user_id] = {}
            self._user_data_cache[user_id] = {}

        if section not in self._user_collections[user_id]:
            collection_name = self._get_collection_name(user_id, section)
            self._user_collections[user_id][section] = self.client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            self._user_data_cache[user_id][section] = {}
            logger.info(f"Created/loaded collection for user: {user_id}, section: {section}")

        return self._user_collections[user_id][section]

    def add_user_profile(self, user_id: str, profile_data: Dict[str, Any], section: str = "personal_details") -> None:
        """
        Add or update a user's profile data for a specific section.

        Args:
            user_id: Unique identifier for the user
            profile_data: Dictionary of field_name -> value pairs
            section: Section name (personal_details, education, work_experience, etc.)
        """
        collection = self._get_or_create_collection(user_id, section)

        # Flatten nested data if needed
        flat_data = self._flatten_dict(profile_data)
        self._user_data_cache[user_id][section].update(flat_data)

        documents = []
        metadatas = []
        ids = []

        for key, value in flat_data.items():
            if value is None or value == "":
                continue
            value_str = str(value)
            # Create searchable document with context
            doc = f"Section: {section}. Field: {key.replace('_', ' ')}. Value: {value_str}. {key}: {value_str}"
            documents.append(doc)
            metadatas.append({
                "field_name": key,
                "value": value_str,
                "section": section,
                "user_id": user_id
            })
            ids.append(f"{user_id}_{section}_{key}")

        if documents:
            collection.upsert(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Added {len(documents)} fields for user {user_id} in section {section}")

    def _flatten_dict(self, d: Dict[str, Any], parent_key: str = "") -> Dict[str, str]:
        """Flatten a nested dictionary."""
        items = {}
        for k, v in d.items():
            new_key = f"{parent_key}_{k}" if parent_key else k
            if isinstance(v, dict):
                items.update(self._flatten_dict(v, new_key))
            elif isinstance(v, list):
                # Join list items
                items[new_key] = ", ".join(str(x) for x in v)
            else:
                items[new_key] = str(v) if v is not None else ""
        return items

    def add_sectioned_profile(self, user_id: str, profile_json: Dict[str, Any]) -> None:
        """
        Add a complete user profile with sections.

        Args:
            user_id: Unique identifier for the user
            profile_json: JSON with sections as top-level keys
                         e.g., {"personal_details": {...}, "education": {...}}
        """
        for section, data in profile_json.items():
            if isinstance(data, dict):
                self.add_user_profile(user_id, data, section=section)
            elif isinstance(data, list):
                # Handle list of items (e.g., multiple work experiences)
                for i, item in enumerate(data):
                    if isinstance(item, dict):
                        self.add_user_profile(user_id, item, section=f"{section}_{i}")
        logger.info(f"Added complete sectioned profile for user {user_id}")

    def query_user_data(
        self,
        user_id: str,
        field_description: str,
        section: Optional[str] = None,
        n_results: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Query a user's data for relevant fields.

        Args:
            user_id: The user whose data to search
            field_description: Description of what we're looking for
            section: Optional section to search in (None = search all sections)
            n_results: Number of results to return

        Returns:
            List of matches with field_name, value, section, and distance score
        """
        matches = []

        if user_id not in self._user_collections:
            logger.warning(f"No data for user {user_id}")
            return []

        # Determine which sections to search
        if section:
            sections_to_search = [section] if section in self._user_collections[user_id] else []
        else:
            sections_to_search = list(self._user_collections[user_id].keys())

        for sec in sections_to_search:
            collection = self._user_collections[user_id][sec]

            if collection.count() == 0:
                continue

            results = collection.query(
                query_texts=[field_description],
                n_results=min(n_results, collection.count())
            )

            if results and results["metadatas"] and results["distances"]:
                for metadata, distance in zip(results["metadatas"][0], results["distances"][0]):
                    matches.append({
                        "field_name": metadata.get("field_name", ""),
                        "value": metadata.get("value", ""),
                        "section": metadata.get("section", sec),
                        "distance": distance,
                        "confidence": "high" if distance < 0.3 else "medium" if distance < 0.6 else "low"
                    })

        # Sort by distance (best matches first)
        matches.sort(key=lambda x: x["distance"])

        logger.debug(f"Query '{field_description}' for user {user_id}: {len(matches)} matches")
        return matches[:n_results]

    def query_by_section(
        self,
        user_id: str,
        section: str,
        field_description: str,
        n_results: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Query within a specific section (hierarchical search).

        This is the preferred method for form filling:
        1. First identify the section from form context
        2. Then search within that section
        """
        return self.query_user_data(user_id, field_description, section=section, n_results=n_results)

    def get_user_value(self, user_id: str, field_name: str, section: Optional[str] = None) -> Optional[str]:
        """Get exact field value for a user."""
        if user_id not in self._user_data_cache:
            return None

        if section:
            return self._user_data_cache[user_id].get(section, {}).get(field_name)

        # Search all sections
        for sec_data in self._user_data_cache[user_id].values():
            if field_name in sec_data:
                return sec_data[field_name]
        return None

    def get_all_user_data(self, user_id: str) -> Dict[str, Dict[str, str]]:
        """Get all stored data for a user (organized by section)."""
        return self._user_data_cache.get(user_id, {}).copy()

    def get_section_data(self, user_id: str, section: str) -> Dict[str, str]:
        """Get all data for a specific section."""
        if user_id in self._user_data_cache:
            return self._user_data_cache[user_id].get(section, {}).copy()
        return {}

    def list_users(self) -> List[str]:
        """List all user IDs with stored data."""
        return list(self._user_data_cache.keys())

    def list_sections(self, user_id: str) -> List[str]:
        """List all sections for a user."""
        if user_id in self._user_data_cache:
            return list(self._user_data_cache[user_id].keys())
        return []

    def delete_user(self, user_id: str) -> None:
        """Delete all data for a user."""
        if user_id in self._user_collections:
            for section in list(self._user_collections[user_id].keys()):
                collection_name = self._get_collection_name(user_id, section)
                try:
                    self.client.delete_collection(collection_name)
                except Exception as e:
                    logger.warning(f"Failed to delete collection {collection_name}: {e}")
            del self._user_collections[user_id]
            del self._user_data_cache[user_id]
            logger.info(f"Deleted all data for user {user_id}")

