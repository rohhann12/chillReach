# Form Filler - Dockerfile with Playwright for EC2 Production
FROM mcr.microsoft.com/playwright/python:v1.40.0-jammy

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install additional production dependencies
RUN pip install --no-cache-dir \
    fastapi \
    uvicorn[standard] \
    python-multipart \
    python-dotenv \
    chromadb

# Copy application code
COPY . .

# Create data directories
RUN mkdir -p /app/data/chromadb /app/data/logs /app/data

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose API port
EXPOSE 8001

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8001/health || exit 1

# Default: Run API server (can override with 'worker' or 'cli')
# Use PORT env var if set (Railway provides this), otherwise default to 8001
CMD ["sh", "-c", "uvicorn form_filler_poc.api:app --host 0.0.0.0 --port ${PORT:-8001}"]

