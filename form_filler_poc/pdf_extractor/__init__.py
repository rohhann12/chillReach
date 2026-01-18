"""
PDF Extractor Module

A robust system for extracting structured data from PDFs:
- Supports text-based and scanned PDFs
- Automatic OCR detection
- Extracts tables, key-value pairs, headings, sections
- Outputs validated JSON matching a defined schema
"""

from pdf_extractor.extractor import PDFExtractor
from pdf_extractor.schema import ExtractionResult, DocumentSchema
from pdf_extractor.parser import PDFParser

__all__ = ["PDFExtractor", "ExtractionResult", "DocumentSchema", "PDFParser"]
__version__ = "0.1.0"

