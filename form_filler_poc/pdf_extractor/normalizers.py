"""
Data normalizers and cleaners.

Normalizes:
- Dates to ISO format
- Numbers and currency
- Phone numbers
- Cleans OCR artifacts
"""

import re
import logging
from typing import Optional
from datetime import datetime, date

logger = logging.getLogger(__name__)


class TextCleaner:
    """Clean text from OCR artifacts and noise."""
    
    # Common OCR mistakes
    OCR_FIXES = {
        "0": "O",  # Can't reliably fix these without context
        "l": "1",
        "|": "I",
    }
    
    def clean(self, text: str) -> str:
        """Clean text of common artifacts."""
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        
        # Remove control characters
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
        
        # Fix common line break issues
        text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # Hyphenated line breaks
        
        return text.strip()
    
    def clean_value(self, value: str) -> str:
        """Clean a single extracted value."""
        if not value:
            return ""
        
        value = value.strip()
        value = re.sub(r"\s+", " ", value)
        
        # Remove trailing punctuation (except valid ones)
        value = re.sub(r"[,;]+$", "", value)
        
        return value


class DateNormalizer:
    """Normalize dates to ISO format."""
    
    DATE_PATTERNS = [
        # MM/DD/YYYY or MM-DD-YYYY
        (r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", "%m/%d/%Y"),
        # DD/MM/YYYY (European)
        (r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", "%d/%m/%Y"),
        # YYYY-MM-DD (ISO)
        (r"(\d{4})-(\d{2})-(\d{2})", "%Y-%m-%d"),
        # Month DD, YYYY
        (r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})", "%B %d, %Y"),
        # DD Month YYYY
        (r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", "%d %B %Y"),
    ]
    
    def normalize(self, value: str) -> Optional[str]:
        """Normalize a date string to ISO format (YYYY-MM-DD)."""
        if not value:
            return None
        
        try:
            from dateutil import parser as date_parser
            parsed = date_parser.parse(value)
            return parsed.strftime("%Y-%m-%d")
        except (ValueError, ImportError):
            pass
        
        # Manual parsing fallback
        for pattern, fmt in self.DATE_PATTERNS:
            match = re.search(pattern, value)
            if match:
                try:
                    parsed = datetime.strptime(match.group(0), fmt)
                    return parsed.strftime("%Y-%m-%d")
                except ValueError:
                    continue
        
        return None


class NumberNormalizer:
    """Normalize numbers and currency values."""
    
    def normalize_number(self, value: str) -> Optional[float]:
        """Parse a number from text."""
        if not value:
            return None
        
        # Remove currency symbols and spaces
        cleaned = re.sub(r"[$€£¥₹\s,]", "", value)
        
        # Handle parentheses for negative
        if cleaned.startswith("(") and cleaned.endswith(")"):
            cleaned = "-" + cleaned[1:-1]
        
        try:
            return float(cleaned)
        except ValueError:
            return None
    
    def normalize_currency(self, value: str) -> Optional[dict]:
        """Parse currency with symbol."""
        if not value:
            return None
        
        # Detect currency
        currency = "USD"
        if "€" in value:
            currency = "EUR"
        elif "£" in value:
            currency = "GBP"
        elif "¥" in value:
            currency = "JPY"
        elif "₹" in value:
            currency = "INR"
        
        amount = self.normalize_number(value)
        if amount is not None:
            return {"amount": amount, "currency": currency}
        
        return None


class PhoneNormalizer:
    """Normalize phone numbers."""
    
    def normalize(self, value: str) -> Optional[str]:
        """Normalize phone number to E.164-ish format."""
        if not value:
            return None
        
        # Extract digits
        digits = re.sub(r"[^\d+]", "", value)
        
        if len(digits) < 7:
            return None
        
        # If starts with +, keep it
        if value.strip().startswith("+"):
            return "+" + digits.lstrip("+")
        
        # US numbers
        if len(digits) == 10:
            return f"+1{digits}"
        elif len(digits) == 11 and digits.startswith("1"):
            return f"+{digits}"
        
        return digits


class ValueNormalizer:
    """Main normalizer that applies appropriate transformations."""
    
    def __init__(self):
        self.text = TextCleaner()
        self.date = DateNormalizer()
        self.number = NumberNormalizer()
        self.phone = PhoneNormalizer()
    
    def normalize(self, key: str, value: str) -> str:
        """Normalize a value based on its key/field name."""
        key_lower = key.lower()
        cleaned = self.text.clean_value(value)
        
        # Date fields
        if any(d in key_lower for d in ["date", "dob", "birth", "expir"]):
            normalized = self.date.normalize(cleaned)
            if normalized:
                return normalized
        
        # Phone fields
        if any(p in key_lower for p in ["phone", "tel", "mobile", "fax"]):
            normalized = self.phone.normalize(cleaned)
            if normalized:
                return normalized
        
        return cleaned

