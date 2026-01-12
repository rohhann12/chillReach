"""
Main PDF Extractor - Orchestrates the extraction pipeline.

Usage:
    from pdf_extractor import PDFExtractor
    
    extractor = PDFExtractor()
    result = extractor.extract("document.pdf")
    print(result.to_dict())
"""

import logging
from pathlib import Path
from typing import Optional
from datetime import datetime

from pdf_extractor.parser import PDFParser
from pdf_extractor.extractors import KeyValueExtractor, TableExtractor, SectionExtractor
from pdf_extractor.normalizers import ValueNormalizer, TextCleaner
from pdf_extractor.schema import (
    ExtractionResult,
    DocumentMetadata,
    DocumentSchema,
    ExtractionWarning,
    ConfidenceLevel,
)

logger = logging.getLogger(__name__)


class PDFExtractor:
    """
    Main PDF extraction pipeline.
    
    Extracts structured data from PDFs:
    - Key-value pairs
    - Tables
    - Sections/headings
    - Full text
    
    Supports:
    - Text-based PDFs
    - Scanned PDFs (with OCR)
    - Schema validation
    """
    
    def __init__(
        self,
        ocr_enabled: bool = True,
        ocr_language: str = "eng",
        normalize_values: bool = True,
        schema: Optional[DocumentSchema] = None,
    ):
        """
        Initialize the extractor.
        
        Args:
            ocr_enabled: Enable OCR for scanned pages
            ocr_language: Tesseract language code
            normalize_values: Normalize extracted values (dates, phones, etc.)
            schema: Optional schema to validate against
        """
        self.parser = PDFParser(ocr_enabled=ocr_enabled, ocr_language=ocr_language)
        self.kv_extractor = KeyValueExtractor()
        self.table_extractor = TableExtractor()
        self.section_extractor = SectionExtractor()
        self.normalizer = ValueNormalizer()
        self.text_cleaner = TextCleaner()
        self.normalize_values = normalize_values
        self.schema = schema
    
    def extract(self, pdf_path: str) -> ExtractionResult:
        """
        Extract structured data from a PDF.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            ExtractionResult with all extracted data
        """
        pdf_path = Path(pdf_path)
        logger.info(f"Extracting from: {pdf_path}")
        
        # Parse the PDF
        pages, metadata = self.parser.parse(str(pdf_path))
        
        # Initialize result
        doc_metadata = DocumentMetadata(
            filename=metadata["filename"],
            page_count=metadata["page_count"],
            file_size_bytes=metadata.get("file_size_bytes"),
            is_scanned=metadata.get("is_scanned", False),
            ocr_applied=metadata.get("ocr_applied", False),
        )
        
        all_key_values = []
        all_tables = []
        all_sections = []
        text_by_page = {}
        full_text_parts = []
        warnings = []
        
        # Process each page
        for page in pages:
            page_num = page.page_num
            text = self.text_cleaner.clean(page.text)
            text_by_page[page_num] = text
            full_text_parts.append(text)
            
            # Extract key-value pairs
            kvs = self.kv_extractor.extract(text, page=page_num)
            if self.normalize_values:
                for kv in kvs:
                    kv.value = self.normalizer.normalize(kv.key, kv.value)
            all_key_values.extend(kvs)
            
            # Extract tables
            if page.tables:
                tables = self.table_extractor.process_tables(page.tables, page=page_num)
                all_tables.extend(tables)
            
            # Extract sections
            sections = self.section_extractor.extract(text, page=page_num)
            all_sections.extend(sections)
            
            # Add warnings for scanned pages
            if page.is_scanned and not page.ocr_applied:
                warnings.append(ExtractionWarning(
                    field="page",
                    message=f"Page {page_num} appears scanned but OCR was not applied",
                    severity="warning",
                ))
        
        # Calculate overall confidence
        overall_confidence = self._calculate_confidence(
            all_key_values, all_tables, metadata
        )
        
        # Build result
        result = ExtractionResult(
            metadata=doc_metadata,
            key_values=all_key_values,
            tables=all_tables,
            sections=all_sections,
            text_by_page=text_by_page,
            overall_confidence=overall_confidence,
            warnings=warnings,
            raw_text="\n\n".join(full_text_parts),
        )
        
        # Validate against schema if provided
        if self.schema:
            schema_warnings = self.schema.validate_result(result)
            result.warnings.extend(schema_warnings)
        
        logger.info(
            f"Extracted: {len(all_key_values)} key-values, "
            f"{len(all_tables)} tables, {len(all_sections)} sections"
        )
        
        return result
    
    def _calculate_confidence(self, kvs, tables, metadata) -> ConfidenceLevel:
        """Calculate overall extraction confidence."""
        if metadata.get("is_scanned") and not metadata.get("ocr_applied"):
            return ConfidenceLevel.LOW
        
        high_conf = sum(1 for kv in kvs if kv.confidence == ConfidenceLevel.HIGH)
        total = len(kvs) + len(tables)
        
        if total == 0:
            return ConfidenceLevel.LOW
        
        if high_conf >= total * 0.7:
            return ConfidenceLevel.HIGH
        elif high_conf >= total * 0.3:
            return ConfidenceLevel.MEDIUM
        
        return ConfidenceLevel.LOW

