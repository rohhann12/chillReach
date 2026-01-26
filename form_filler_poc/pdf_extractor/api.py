"""
FastAPI REST API for PDF Extraction Service.

Deployment:
    uvicorn pdf_extractor.api:app --host 0.0.0.0 --port 8000
"""

import os
import tempfile
import logging
from typing import Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from pdf_extractor import PDFExtractor, DocumentSchema

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="PDF Extractor API",
    description="Extract structured data from PDFs with automatic OCR",
    version="0.1.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ExtractionConfig(BaseModel):
    """Configuration for extraction."""
    ocr_enabled: bool = True
    normalize_values: bool = True
    required_fields: Optional[list[str]] = None


class ExtractionResponse(BaseModel):
    """API response wrapper."""
    success: bool
    data: Optional[dict] = None
    error: Optional[str] = None


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "pdf-extractor"}


@app.post("/extract", response_model=ExtractionResponse)
async def extract_pdf(
    file: UploadFile = File(...),
    ocr_enabled: bool = True,
    normalize_values: bool = True,
):
    """
    Extract structured data from a PDF file.
    
    Args:
        file: PDF file to process
        ocr_enabled: Enable OCR for scanned documents
        normalize_values: Normalize dates, phones, etc.
    
    Returns:
        Extracted data as JSON
    """
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="File must be a PDF")
    
    # Save uploaded file temporarily
    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    
    try:
        # Extract
        extractor = PDFExtractor(
            ocr_enabled=ocr_enabled,
            normalize_values=normalize_values,
        )
        result = extractor.extract(tmp_path)
        
        return ExtractionResponse(
            success=True,
            data=result.to_dict(),
        )
        
    except Exception as e:
        logger.exception(f"Extraction failed: {e}")
        return ExtractionResponse(
            success=False,
            error=str(e),
        )
    finally:
        # Cleanup
        os.unlink(tmp_path)


@app.post("/extract/async")
async def extract_pdf_async(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """
    Submit PDF for async extraction (for large files).
    
    Returns a job_id to poll for results.
    """
    import uuid
    job_id = str(uuid.uuid4())
    
    # In production: save to S3, queue to Celery/Redis
    # For demo: just return the job_id
    
    return {
        "job_id": job_id,
        "status": "queued",
        "message": "In production, poll /extract/status/{job_id} for results"
    }


@app.get("/extract/status/{job_id}")
async def get_extraction_status(job_id: str):
    """Check status of async extraction job."""
    # In production: check Redis/database for job status
    return {
        "job_id": job_id,
        "status": "pending",
        "message": "Implement with Celery + Redis for production"
    }


# CLI for quick testing
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

