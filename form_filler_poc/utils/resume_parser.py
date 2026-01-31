"""
Resume Parser Module.

Parses PDF and image resumes using:
- PyPDF2 for text-based PDFs
- pytesseract + Pillow for OCR (scanned PDFs, images)
- Regex patterns for extracting structured data

Outputs a sectioned profile compatible with UserMemoryStore.
"""

import re
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)

# Try to import optional dependencies
try:
    import pytesseract
    from PIL import Image
    HAS_OCR = True
except ImportError:
    HAS_OCR = False
    logger.warning("pytesseract/Pillow not installed. OCR will be unavailable.")

try:
    from pypdf import PdfReader
    HAS_PDF = True
except ImportError:
    try:
        from PyPDF2 import PdfReader
        HAS_PDF = True
    except ImportError:
        HAS_PDF = False
        logger.warning("pypdf/PyPDF2 not installed. PDF parsing will be unavailable.")

try:
    from pdf2image import convert_from_path
    HAS_PDF2IMAGE = True
except ImportError:
    HAS_PDF2IMAGE = False


# Regex patterns for extracting resume fields
PATTERNS = {
    # Email: improved pattern that handles underscores, dots, plus signs, and hyphens
    # Matches: test_user@example.com, john.doe+tag@company.co.uk, user-name@domain.io
    "email": r"\b[a-zA-Z0-9][a-zA-Z0-9._%+-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*\.[a-zA-Z]{2,}\b",
    "phone": r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}",
    "linkedin": r"(?:linkedin\.com/in/|linkedin:?\s*)([a-zA-Z0-9_-]+)",
    "github": r"(?:github\.com/|github:?\s*)([a-zA-Z0-9_-]+)",
    "website": r"https?://[^\s<>\"]+",
}

# Section header patterns
SECTION_HEADERS = {
    "education": r"(?i)^(?:education|academic|qualifications?)\s*$",
    "work_experience": r"(?i)^(?:experience|work\s+experience|employment|professional\s+experience)\s*$",
    "skills": r"(?i)^(?:skills?|technical\s+skills?|competencies|technologies)\s*$",
    "projects": r"(?i)^(?:projects?|personal\s+projects?)\s*$",
    "certifications": r"(?i)^(?:certifications?|licenses?|credentials?)\s*$",
    "summary": r"(?i)^(?:summary|objective|about|profile)\s*$",
}


class ResumeParser:
    """
    Parse resumes from PDF or image files into structured profile data.

    Supports:
    - Text-based PDFs (PyPDF2/pypdf)
    - Scanned PDFs (pdf2image + pytesseract OCR)
    - Image files (pytesseract OCR)

    Output format matches UserMemoryStore sectioned profile:
    {
        "personal_details": {"full_name": ..., "email": ..., "phone": ...},
        "education": {...},
        "work_experience": {...},
        "skills": {...},
        ...
    }
    """

    def __init__(self, tesseract_cmd: Optional[str] = None):
        """
        Initialize the resume parser.

        Args:
            tesseract_cmd: Path to tesseract executable (if not in PATH)
        """
        if tesseract_cmd and HAS_OCR:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    def parse(self, file_path: str) -> Dict[str, Any]:
        """
        Parse a resume file and extract structured data.

        Args:
            file_path: Path to resume file (PDF, PNG, JPG, etc.)

        Returns:
            Dict with sectioned profile data
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Resume file not found: {file_path}")

        ext = path.suffix.lower()

        # Extract raw text based on file type
        if ext == ".pdf":
            raw_text = self._extract_from_pdf(path)
        elif ext in [".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".gif"]:
            raw_text = self._extract_from_image(path)
        elif ext in [".txt", ".text"]:
            raw_text = path.read_text(encoding="utf-8")
        else:
            raise ValueError(f"Unsupported file type: {ext}")

        logger.info(f"Extracted {len(raw_text)} characters from {path.name}")

        # Parse the raw text into structured sections
        return self._parse_text(raw_text)

    def _extract_from_pdf(self, path: Path) -> str:
        """Extract text from PDF file."""
        if not HAS_PDF:
            raise ImportError("pypdf or PyPDF2 required for PDF parsing")

        text_parts = []
        reader = PdfReader(str(path))

        for page in reader.pages:
            page_text = page.extract_text() or ""
            text_parts.append(page_text)

        combined = "\n".join(text_parts).strip()

        # If PDF has little text, it might be scanned - try OCR
        if len(combined) < 100 and HAS_PDF2IMAGE and HAS_OCR:
            logger.info("PDF appears to be scanned, attempting OCR...")
            combined = self._ocr_pdf(path)

        return combined

    def _ocr_pdf(self, path: Path) -> str:
        """OCR a scanned PDF using pdf2image and pytesseract."""
        images = convert_from_path(str(path))
        text_parts = []

        for i, img in enumerate(images):
            logger.debug(f"OCR processing page {i+1}/{len(images)}")
            text = pytesseract.image_to_string(img)
            text_parts.append(text)

        return "\n".join(text_parts)

    def _extract_from_image(self, path: Path) -> str:
        """Extract text from image using OCR."""
        if not HAS_OCR:
            raise ImportError("pytesseract and Pillow required for image OCR")

        img = Image.open(str(path))

        # Convert to RGB if needed (for RGBA images)
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        text = pytesseract.image_to_string(img)
        return text

    def _parse_text(self, text: str) -> Dict[str, Any]:
        """Parse raw resume text into structured sections."""
        profile = {
            "personal_details": {},
            "contact": {},
            "education": {},
            "work_experience": {},
            "skills": {},
            "documents": {},
            "disclosures": {},
        }

        # Clean text: Remove LaTeX escape characters that break email parsing
        # Common in LaTeX-generated PDFs where _ is escaped as \_
        text = self._clean_text(text)

        # Extract contact info using regex
        self._extract_contact_info(text, profile)

        # Try to extract name from first lines
        self._extract_name(text, profile)

        # Split into sections and parse each
        sections = self._split_into_sections(text)

        for section_name, section_text in sections.items():
            self._parse_section(section_name, section_text, profile)

        # Extract skills if not found in sections
        if not profile["skills"]:
            self._extract_skills(text, profile)

        return profile

    def _clean_text(self, text: str) -> str:
        """
        Clean extracted text to fix common parsing issues.

        Removes:
        - LaTeX escape characters (\_,  \-, etc.) common in LaTeX-generated PDFs
        - Other escape sequences that break regex patterns
        """
        # Remove backslash before common escaped characters
        # This fixes emails like test\_user@example.com → test_user@example.com
        cleaned = re.sub(r'\\([_\-\.@#%&])', r'\1', text)

        # Remove other common escape patterns
        cleaned = re.sub(r'\\\s+', ' ', cleaned)  # Backslash followed by space

        return cleaned

    def _extract_contact_info(self, text: str, profile: Dict[str, Any]) -> None:
        """Extract email, phone, LinkedIn, GitHub from text."""
        # Email
        email_match = re.search(PATTERNS["email"], text)
        if email_match:
            profile["personal_details"]["email"] = email_match.group()
            profile["contact"]["email"] = email_match.group()

        # Phone
        phone_match = re.search(PATTERNS["phone"], text)
        if phone_match:
            phone = re.sub(r"[^\d+]", "", phone_match.group())
            profile["personal_details"]["phone"] = phone
            profile["contact"]["phone"] = phone

        # LinkedIn
        linkedin_match = re.search(PATTERNS["linkedin"], text)
        if linkedin_match:
            profile["documents"]["linkedin_url"] = f"https://linkedin.com/in/{linkedin_match.group(1)}"

        # GitHub
        github_match = re.search(PATTERNS["github"], text)
        if github_match:
            profile["documents"]["github_url"] = f"https://github.com/{github_match.group(1)}"

        # Website
        website_matches = re.findall(PATTERNS["website"], text)
        for url in website_matches:
            if "linkedin" not in url and "github" not in url:
                profile["documents"]["personal_website"] = url
                break

    def _extract_name(self, text: str, profile: Dict[str, Any]) -> None:
        """Try to extract name from the first few lines."""
        lines = text.strip().split("\n")[:5]

        for line in lines:
            line = line.strip()
            # Skip if line contains common non-name patterns
            if "@" in line or "http" in line or re.search(r"\d{3}", line):
                continue

            # Check if line looks like a name (2-4 capitalized words)
            words = line.split()
            if 2 <= len(words) <= 4:
                if all(w[0].isupper() for w in words if w):
                    profile["personal_details"]["full_name"] = line
                    # Split into first/last
                    profile["personal_details"]["first_name"] = words[0]
                    profile["personal_details"]["last_name"] = words[-1]
                    break

    def _split_into_sections(self, text: str) -> Dict[str, str]:
        """Split resume text into sections based on headers."""
        sections = {}
        current_section = "summary"
        current_text = []

        for line in text.split("\n"):
            line_stripped = line.strip()

            # Check if line is a section header
            found_section = None
            for section_name, pattern in SECTION_HEADERS.items():
                if re.match(pattern, line_stripped):
                    found_section = section_name
                    break

            if found_section:
                # Save previous section
                if current_text:
                    sections[current_section] = "\n".join(current_text)
                current_section = found_section
                current_text = []
            else:
                current_text.append(line)

        # Save last section
        if current_text:
            sections[current_section] = "\n".join(current_text)

        return sections

    def _parse_section(
        self, section_name: str, section_text: str, profile: Dict[str, Any]
    ) -> None:
        """Parse a specific resume section."""
        if section_name == "education":
            self._parse_education(section_text, profile)
        elif section_name == "work_experience":
            self._parse_work_experience(section_text, profile)
        elif section_name == "skills":
            self._extract_skills(section_text, profile)
        elif section_name == "summary":
            profile["personal_details"]["summary"] = section_text.strip()

    def _parse_education(self, text: str, profile: Dict[str, Any]) -> None:
        """Parse education section."""
        # Look for degree patterns
        degree_patterns = [
            r"(?i)(bachelor|master|phd|ph\.d|associate|b\.s\.|m\.s\.|b\.a\.|m\.a\.|mba)['\s]+(?:of\s+)?([^,\n]+)",
            r"(?i)(b\.tech|m\.tech|b\.e\.|m\.e\.)[.\s]+(?:in\s+)?([^,\n]+)",
        ]

        for pattern in degree_patterns:
            match = re.search(pattern, text)
            if match:
                profile["education"]["degree"] = match.group(0).strip()
                break

        # Look for university names (lines with "University" or "College")
        for line in text.split("\n"):
            if re.search(r"(?i)university|college|institute|school", line):
                profile["education"]["institution"] = line.strip()
                break

        # Look for graduation year
        year_match = re.search(r"(?:20|19)\d{2}", text)
        if year_match:
            profile["education"]["graduation_year"] = year_match.group()

    def _parse_work_experience(self, text: str, profile: Dict[str, Any]) -> None:
        """Parse work experience section."""
        lines = [l.strip() for l in text.split("\n") if l.strip()]

        # First non-empty line often has company/title
        if lines:
            profile["work_experience"]["current_position"] = lines[0]

        # Look for company names and job titles
        job_title_patterns = [
            r"(?i)(software|senior|junior|lead|principal|staff)?\s*(engineer|developer|manager|analyst|designer|architect)",
            r"(?i)(intern|associate|consultant|director|vp|cto|ceo)",
        ]

        for line in lines[:5]:  # Check first few lines
            for pattern in job_title_patterns:
                if re.search(pattern, line):
                    profile["work_experience"]["job_title"] = line
                    break

        # Extract years of experience
        exp_match = re.search(r"(\d+)\+?\s*(?:years?|yrs?)", text, re.IGNORECASE)
        if exp_match:
            profile["work_experience"]["years_of_experience"] = exp_match.group(1)

    def _extract_skills(self, text: str, profile: Dict[str, Any]) -> None:
        """Extract skills from text."""
        # Common technical skills to look for
        skill_keywords = [
            "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust",
            "react", "angular", "vue", "node.js", "django", "flask", "fastapi",
            "aws", "azure", "gcp", "docker", "kubernetes", "terraform",
            "sql", "postgresql", "mysql", "mongodb", "redis",
            "machine learning", "deep learning", "nlp", "computer vision",
            "git", "ci/cd", "jenkins", "github actions",
            "agile", "scrum", "jira", "confluence",
        ]

        found_skills = []
        text_lower = text.lower()

        for skill in skill_keywords:
            if skill in text_lower:
                found_skills.append(skill)

        if found_skills:
            profile["skills"]["technical_skills"] = ", ".join(found_skills)

        # Also store raw skills section if available
        profile["skills"]["skills_raw"] = text.strip()[:500]  # Limit length


def parse_resume(file_path: str, tesseract_cmd: Optional[str] = None) -> Dict[str, Any]:
    """
    Convenience function to parse a resume file.

    Args:
        file_path: Path to resume file (PDF, PNG, JPG, etc.)
        tesseract_cmd: Optional path to tesseract executable

    Returns:
        Dict with sectioned profile data compatible with UserMemoryStore
    """
    parser = ResumeParser(tesseract_cmd=tesseract_cmd)
    return parser.parse(file_path)
