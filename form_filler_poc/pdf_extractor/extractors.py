"""
Data extractors for different content types.

Extracts:
- Key-value pairs
- Tables
- Headings/sections
- Repeating patterns
"""

import re
import logging
from typing import List, Dict, Optional, Tuple
from pdf_extractor.schema import KeyValuePair, ExtractedTable, Section, ConfidenceLevel

logger = logging.getLogger(__name__)


class KeyValueExtractor:
    """Extract key-value pairs from text."""
    
    # Common patterns for key-value pairs
    PATTERNS = [
        # "Key: Value" or "Key : Value"
        r"^([A-Za-z][A-Za-z0-9\s\-_]+?)\s*:\s*(.+?)$",
        # "Key - Value"
        r"^([A-Za-z][A-Za-z0-9\s]+?)\s*[-–—]\s*(.+?)$",
        # "Key = Value"
        r"^([A-Za-z][A-Za-z0-9\s_]+?)\s*=\s*(.+?)$",
    ]
    
    # Fields that typically have specific formats
    FIELD_HINTS = {
        "email": r"[\w\.-]+@[\w\.-]+\.\w+",
        "phone": r"[\+]?[\d\s\-\(\)]{7,}",
        "date": r"\d{1,2}[-/]\d{1,2}[-/]\d{2,4}",
        "amount": r"[\$€£]?\s*[\d,]+\.?\d*",
        "url": r"https?://[\w\.-]+",
    }
    
    def extract(self, text: str, page: int = 1) -> List[KeyValuePair]:
        """Extract key-value pairs from text."""
        results = []
        lines = text.split("\n")
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            for pattern in self.PATTERNS:
                match = re.match(pattern, line, re.IGNORECASE)
                if match:
                    key = match.group(1).strip()
                    value = match.group(2).strip()
                    
                    # Skip if key is too long (probably not a key-value)
                    if len(key) > 50:
                        continue
                    
                    # Determine confidence
                    confidence = self._assess_confidence(key, value)
                    
                    results.append(KeyValuePair(
                        key=key,
                        value=value,
                        raw_value=value,
                        confidence=confidence,
                        page=page,
                    ))
                    break
        
        return results
    
    def _assess_confidence(self, key: str, value: str) -> ConfidenceLevel:
        """Assess extraction confidence based on patterns."""
        # Check if value matches expected format for known field types
        key_lower = key.lower()
        
        for field_type, pattern in self.FIELD_HINTS.items():
            if field_type in key_lower:
                if re.search(pattern, value):
                    return ConfidenceLevel.HIGH
        
        # Short, clean values are usually reliable
        if len(value) < 100 and not re.search(r"[\n\r]", value):
            return ConfidenceLevel.MEDIUM
            
        return ConfidenceLevel.LOW


class TableExtractor:
    """Process and clean extracted tables."""
    
    def process_tables(
        self, 
        raw_tables: List[List[List[str]]], 
        page: int
    ) -> List[ExtractedTable]:
        """Process raw table data into structured tables."""
        results = []
        
        for table_data in raw_tables:
            if not table_data or len(table_data) < 2:
                continue
            
            # Assume first row is header
            headers = [str(cell).strip() for cell in table_data[0]]
            rows = []
            
            for row in table_data[1:]:
                cleaned_row = [str(cell).strip() for cell in row]
                rows.append(cleaned_row)
            
            # Assess confidence
            confidence = self._assess_table_confidence(headers, rows)
            
            results.append(ExtractedTable(
                headers=headers,
                rows=rows,
                page=page,
                confidence=confidence,
                raw_data=table_data,
            ))
        
        return results
    
    def _assess_table_confidence(
        self, 
        headers: List[str], 
        rows: List[List[str]]
    ) -> ConfidenceLevel:
        """Assess table extraction confidence."""
        # Check header quality
        non_empty_headers = [h for h in headers if h]
        if len(non_empty_headers) < len(headers) * 0.5:
            return ConfidenceLevel.LOW
        
        # Check row consistency
        header_count = len(headers)
        consistent_rows = sum(1 for r in rows if len(r) == header_count)
        
        if consistent_rows >= len(rows) * 0.8:
            return ConfidenceLevel.HIGH
        elif consistent_rows >= len(rows) * 0.5:
            return ConfidenceLevel.MEDIUM
        
        return ConfidenceLevel.LOW


class SectionExtractor:
    """Extract document sections and headings."""
    
    # Patterns for headings
    HEADING_PATTERNS = [
        (r"^#+\s+(.+)$", 1),  # Markdown style
        (r"^([A-Z][A-Z\s]+)$", 2),  # ALL CAPS
        (r"^(\d+\.?\s+[A-Z].+)$", 1),  # Numbered sections
        (r"^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*):?\s*$", 2),  # Title Case alone
    ]
    
    def extract(self, text: str, page: int = 1) -> List[Section]:
        """Extract sections from text."""
        sections = []
        lines = text.split("\n")
        current_section = None
        current_content = []
        
        for line in lines:
            line = line.strip()
            heading_match = self._detect_heading(line)
            
            if heading_match:
                # Save previous section
                if current_section:
                    current_section.content = "\n".join(current_content).strip()
                    sections.append(current_section)
                
                title, level = heading_match
                current_section = Section(title=title, level=level, page=page)
                current_content = []
            elif current_section:
                current_content.append(line)
        
        # Save last section
        if current_section:
            current_section.content = "\n".join(current_content).strip()
            sections.append(current_section)
        
        return sections
    
    def _detect_heading(self, line: str) -> Optional[Tuple[str, int]]:
        """Detect if a line is a heading."""
        if not line or len(line) > 100:
            return None
            
        for pattern, level in self.HEADING_PATTERNS:
            match = re.match(pattern, line)
            if match:
                return (match.group(1).strip(), level)
        
        return None

