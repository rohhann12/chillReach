"""
PDF Parser - Handles reading PDFs with automatic OCR detection.

Supports:
- Text-based PDFs (pdfplumber/PyMuPDF)
- Scanned PDFs (automatic OCR with Tesseract)
- Mixed documents
"""

import logging
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class PageContent:
    """Content extracted from a single page."""
    page_num: int
    text: str
    tables: List[List[List[str]]]  # List of tables, each table is rows of cells
    is_scanned: bool
    ocr_applied: bool


class PDFParser:
    """
    Parse PDFs with automatic OCR detection.
    
    Uses pdfplumber for text extraction and table detection.
    Falls back to OCR for scanned pages.
    """
    
    def __init__(
        self,
        ocr_enabled: bool = True,
        ocr_language: str = "eng",
        min_text_threshold: int = 50,  # Min chars to consider page as text-based
    ):
        self.ocr_enabled = ocr_enabled
        self.ocr_language = ocr_language
        self.min_text_threshold = min_text_threshold
        
    def parse(self, pdf_path: str) -> Tuple[List[PageContent], Dict[str, Any]]:
        """
        Parse a PDF file and extract content from all pages.
        
        Returns:
            Tuple of (list of PageContent, metadata dict)
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
        
        pages = []
        metadata = {
            "filename": pdf_path.name,
            "file_size_bytes": pdf_path.stat().st_size,
            "is_scanned": False,
            "ocr_applied": False,
        }
        
        try:
            import pdfplumber
            
            with pdfplumber.open(pdf_path) as pdf:
                metadata["page_count"] = len(pdf.pages)
                metadata["creation_date"] = pdf.metadata.get("CreationDate")
                metadata["author"] = pdf.metadata.get("Author")
                metadata["title"] = pdf.metadata.get("Title")
                
                for i, page in enumerate(pdf.pages):
                    page_content = self._extract_page(page, i + 1)
                    pages.append(page_content)
                    
                    if page_content.is_scanned:
                        metadata["is_scanned"] = True
                    if page_content.ocr_applied:
                        metadata["ocr_applied"] = True
                        
        except ImportError:
            logger.warning("pdfplumber not installed, trying PyMuPDF")
            pages, metadata = self._parse_with_pymupdf(pdf_path)
        
        return pages, metadata
    
    def _extract_page(self, page, page_num: int) -> PageContent:
        """Extract content from a single page."""
        # Try text extraction first
        text = page.extract_text() or ""
        
        # Extract tables
        tables = []
        try:
            raw_tables = page.extract_tables() or []
            for table in raw_tables:
                if table:
                    # Clean table cells
                    cleaned = [[str(cell or "") for cell in row] for row in table]
                    tables.append(cleaned)
        except Exception as e:
            logger.warning(f"Table extraction failed on page {page_num}: {e}")
        
        # Check if page is scanned (low text content)
        is_scanned = len(text.strip()) < self.min_text_threshold
        ocr_applied = False
        
        # Apply OCR if needed
        if is_scanned and self.ocr_enabled:
            ocr_text = self._apply_ocr(page)
            if ocr_text:
                text = ocr_text
                ocr_applied = True
        
        return PageContent(
            page_num=page_num,
            text=text,
            tables=tables,
            is_scanned=is_scanned,
            ocr_applied=ocr_applied,
        )
    
    def _apply_ocr(self, page) -> Optional[str]:
        """Apply OCR to a page image."""
        try:
            import pytesseract
            from PIL import Image
            import io
            
            # Convert page to image
            img = page.to_image(resolution=300)
            pil_image = img.original
            
            # Run OCR
            text = pytesseract.image_to_string(
                pil_image,
                lang=self.ocr_language
            )
            logger.info(f"OCR applied to page {page.page_number}")
            return text
            
        except ImportError:
            logger.warning("pytesseract not installed, skipping OCR")
            return None
        except Exception as e:
            logger.error(f"OCR failed: {e}")
            return None
    
    def _parse_with_pymupdf(self, pdf_path: Path) -> Tuple[List[PageContent], Dict]:
        """Fallback parser using PyMuPDF."""
        import fitz  # PyMuPDF
        
        pages = []
        doc = fitz.open(pdf_path)
        
        metadata = {
            "filename": pdf_path.name,
            "page_count": len(doc),
            "file_size_bytes": pdf_path.stat().st_size,
            "is_scanned": False,
            "ocr_applied": False,
        }
        
        for i, page in enumerate(doc):
            text = page.get_text()
            is_scanned = len(text.strip()) < self.min_text_threshold
            
            pages.append(PageContent(
                page_num=i + 1,
                text=text,
                tables=[],  # PyMuPDF doesn't have built-in table extraction
                is_scanned=is_scanned,
                ocr_applied=False,
            ))
        
        doc.close()
        return pages, metadata

