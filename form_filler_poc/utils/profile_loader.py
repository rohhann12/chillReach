"""
Profile Loader Utility.

Loads user profiles from various sources (resume, JSON) into UserMemoryStore.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional

from form_filler_poc.utils.resume_parser import ResumeParser
from form_filler_poc.services.user_memory import UserMemoryStore

logger = logging.getLogger(__name__)


class ProfileLoader:
    """
    Load user profiles from resume files or JSON into the memory store.
    
    Supports:
    - Resume files (PDF, images) via ResumeParser with OCR
    - JSON profile files
    - Direct dict profiles
    """
    
    def __init__(self, memory_store: Optional[UserMemoryStore] = None):
        """
        Initialize the profile loader.
        
        Args:
            memory_store: Optional existing UserMemoryStore instance
        """
        self.memory_store = memory_store or UserMemoryStore()
        self.parser = ResumeParser()
    
    def load_from_resume(
        self,
        user_id: str,
        resume_path: str,
        merge_with_existing: bool = False
    ) -> Dict[str, Any]:
        """
        Parse a resume and load it into the memory store.
        
        Args:
            user_id: User identifier
            resume_path: Path to resume file (PDF, image, etc.)
            merge_with_existing: If True, merge with existing profile data
            
        Returns:
            The parsed profile data
        """
        logger.info(f"Loading profile for user {user_id} from resume: {resume_path}")
        
        # Parse the resume
        profile = self.parser.parse(resume_path)
        
        if merge_with_existing:
            # Get existing data and merge
            existing = self.memory_store.get_all_user_data(user_id)
            profile = self._merge_profiles(existing, profile)
        
        # Store in memory
        self.memory_store.add_sectioned_profile(user_id, profile)
        
        logger.info(f"Loaded {sum(len(v) for v in profile.values())} fields for user {user_id}")
        return profile
    
    def load_from_json(
        self,
        user_id: str,
        json_path: str,
        merge_with_existing: bool = False
    ) -> Dict[str, Any]:
        """
        Load profile from a JSON file.
        
        Args:
            user_id: User identifier
            json_path: Path to JSON profile file
            merge_with_existing: If True, merge with existing profile data
            
        Returns:
            The loaded profile data
        """
        logger.info(f"Loading profile for user {user_id} from JSON: {json_path}")
        
        with open(json_path, 'r') as f:
            profile = json.load(f)
        
        if merge_with_existing:
            existing = self.memory_store.get_all_user_data(user_id)
            profile = self._merge_profiles(existing, profile)
        
        self.memory_store.add_sectioned_profile(user_id, profile)
        
        logger.info(f"Loaded {sum(len(v) for v in profile.values())} fields for user {user_id}")
        return profile
    
    def load_from_dict(
        self,
        user_id: str,
        profile: Dict[str, Any],
        merge_with_existing: bool = False
    ) -> Dict[str, Any]:
        """
        Load profile from a dictionary.
        
        Args:
            user_id: User identifier
            profile: Profile data dictionary
            merge_with_existing: If True, merge with existing profile data
            
        Returns:
            The stored profile data
        """
        if merge_with_existing:
            existing = self.memory_store.get_all_user_data(user_id)
            profile = self._merge_profiles(existing, profile)
        
        self.memory_store.add_sectioned_profile(user_id, profile)
        return profile
    
    def _merge_profiles(
        self, existing: Dict[str, Any], new: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Merge two profiles, with new data taking precedence."""
        merged = {}
        
        all_sections = set(existing.keys()) | set(new.keys())
        
        for section in all_sections:
            merged[section] = {}
            if section in existing:
                merged[section].update(existing[section])
            if section in new:
                merged[section].update(new[section])
        
        return merged
    
    def get_user_profile(self, user_id: str) -> Dict[str, Any]:
        """Get all profile data for a user."""
        return self.memory_store.get_all_user_data(user_id)


def load_profile_from_resume(
    user_id: str,
    resume_path: str,
    memory_store: Optional[UserMemoryStore] = None
) -> Dict[str, Any]:
    """
    Convenience function to parse a resume and store in memory.
    
    Args:
        user_id: User identifier
        resume_path: Path to resume file
        memory_store: Optional existing memory store
        
    Returns:
        Parsed profile data
    """
    loader = ProfileLoader(memory_store)
    return loader.load_from_resume(user_id, resume_path)

