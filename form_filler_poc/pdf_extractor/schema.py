"""
JSON Schema definitions for extracted PDF data.

Defines the structure for:
- Document metadata
- Extracted content (headings, tables, key-values, sections)
- Validation and confidence scores
"""

from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ExtractionWarning(BaseModel):
    """Warning about potential extraction issues."""
    field: str
    message: str
    severity: str = "warning"  # warning, error, info


class KeyValuePair(BaseModel):
    """A key-value pair extracted from the document."""
    key: str
    value: str
    raw_value: Optional[str] = None  # Original before normalization
    confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM
    page: Optional[int] = None
    

class TableCell(BaseModel):
    """A single cell in a table."""
    value: str
    row: int
    col: int
    rowspan: int = 1
    colspan: int = 1


class ExtractedTable(BaseModel):
    """A table extracted from the document."""
    headers: List[str] = Field(default_factory=list)
    rows: List[List[str]] = Field(default_factory=list)
    page: int
    confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM
    raw_data: Optional[List[List[str]]] = None


class Section(BaseModel):
    """A section/heading in the document."""
    title: str
    level: int = 1  # 1=main heading, 2=subheading, etc.
    content: str = ""
    page: int
    subsections: List["Section"] = Field(default_factory=list)


class DocumentMetadata(BaseModel):
    """Metadata about the source document."""
    filename: str
    page_count: int
    file_size_bytes: Optional[int] = None
    creation_date: Optional[datetime] = None
    author: Optional[str] = None
    title: Optional[str] = None
    is_scanned: bool = False
    ocr_applied: bool = False
    extraction_timestamp: datetime = Field(default_factory=datetime.utcnow)


class ExtractionResult(BaseModel):
    """
    Complete extraction result from a PDF document.
    
    This is the main output schema containing all extracted data.
    """
    # Metadata
    metadata: DocumentMetadata
    
    # Extracted content
    key_values: List[KeyValuePair] = Field(default_factory=list)
    tables: List[ExtractedTable] = Field(default_factory=list)
    sections: List[Section] = Field(default_factory=list)
    
    # Full text by page
    text_by_page: Dict[int, str] = Field(default_factory=dict)
    
    # Quality metrics
    overall_confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM
    warnings: List[ExtractionWarning] = Field(default_factory=list)
    
    # Raw extraction (for debugging)
    raw_text: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return self.model_dump(mode="json")
    
    def get_value(self, key: str) -> Optional[str]:
        """Get a specific key-value by key name."""
        for kv in self.key_values:
            if kv.key.lower() == key.lower():
                return kv.value
        return None


class DocumentSchema(BaseModel):
    """
    Schema definition for expected document structure.
    
    Use this to define what fields you expect to extract.
    """
    name: str
    description: str = ""
    required_fields: List[str] = Field(default_factory=list)
    optional_fields: List[str] = Field(default_factory=list)
    field_types: Dict[str, str] = Field(default_factory=dict)  # field -> type
    field_patterns: Dict[str, str] = Field(default_factory=dict)  # field -> regex
    
    def validate_result(self, result: ExtractionResult) -> List[ExtractionWarning]:
        """Validate an extraction result against this schema."""
        warnings = []
        extracted_keys = {kv.key.lower() for kv in result.key_values}
        
        for field in self.required_fields:
            if field.lower() not in extracted_keys:
                warnings.append(ExtractionWarning(
                    field=field,
                    message=f"Required field '{field}' not found",
                    severity="error"
                ))
        
        return warnings

