"""
Example usage of the PDF Extractor module.

Demonstrates:
1. Basic extraction
2. Schema validation
3. Working with results
"""

import json
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def example_basic_extraction():
    """Basic PDF extraction example."""
    from pdf_extractor import PDFExtractor
    
    # Create extractor
    extractor = PDFExtractor(
        ocr_enabled=True,      # Enable OCR for scanned documents
        normalize_values=True,  # Normalize dates, phones, etc.
    )
    
    # Extract from PDF (replace with your PDF path)
    # result = extractor.extract("path/to/document.pdf")
    
    # For demo, let's show what the output looks like
    print("=" * 60)
    print("PDF Extractor - Example Output Structure")
    print("=" * 60)
    
    example_output = {
        "metadata": {
            "filename": "invoice_001.pdf",
            "page_count": 2,
            "file_size_bytes": 125000,
            "is_scanned": False,
            "ocr_applied": False,
            "extraction_timestamp": "2024-01-15T10:30:00Z"
        },
        "key_values": [
            {"key": "Invoice Number", "value": "INV-2024-001", "confidence": "high", "page": 1},
            {"key": "Date", "value": "2024-01-15", "confidence": "high", "page": 1},
            {"key": "Customer Name", "value": "Acme Corporation", "confidence": "medium", "page": 1},
            {"key": "Email", "value": "billing@acme.com", "confidence": "high", "page": 1},
            {"key": "Phone", "value": "+14155551234", "confidence": "high", "page": 1},
            {"key": "Total Amount", "value": "$1,250.00", "confidence": "high", "page": 2},
        ],
        "tables": [
            {
                "headers": ["Item", "Quantity", "Unit Price", "Total"],
                "rows": [
                    ["Widget A", "10", "$50.00", "$500.00"],
                    ["Widget B", "5", "$150.00", "$750.00"],
                ],
                "page": 1,
                "confidence": "high"
            }
        ],
        "sections": [
            {"title": "INVOICE", "level": 1, "page": 1},
            {"title": "Items", "level": 2, "page": 1},
            {"title": "Payment Terms", "level": 2, "page": 2},
        ],
        "overall_confidence": "high",
        "warnings": []
    }
    
    print(json.dumps(example_output, indent=2))
    return example_output


def example_with_schema():
    """Example with schema validation."""
    from pdf_extractor import PDFExtractor, DocumentSchema
    
    # Define expected schema for invoices
    invoice_schema = DocumentSchema(
        name="Invoice",
        description="Standard invoice document",
        required_fields=["Invoice Number", "Date", "Total Amount"],
        optional_fields=["Customer Name", "Email", "Phone", "Due Date"],
        field_types={
            "Date": "date",
            "Due Date": "date",
            "Total Amount": "currency",
            "Phone": "phone",
            "Email": "email",
        }
    )
    
    # Create extractor with schema
    extractor = PDFExtractor(schema=invoice_schema)
    
    print("\n" + "=" * 60)
    print("Schema Definition")
    print("=" * 60)
    print(f"Name: {invoice_schema.name}")
    print(f"Required fields: {invoice_schema.required_fields}")
    print(f"Optional fields: {invoice_schema.optional_fields}")
    
    return invoice_schema


def example_programmatic_usage():
    """Show how to work with extraction results."""
    print("\n" + "=" * 60)
    print("Working with Extraction Results")
    print("=" * 60)
    
    code_example = '''
from pdf_extractor import PDFExtractor

# Extract
extractor = PDFExtractor()
result = extractor.extract("invoice.pdf")

# Access metadata
print(f"Pages: {result.metadata.page_count}")
print(f"Scanned: {result.metadata.is_scanned}")

# Get specific values
invoice_num = result.get_value("Invoice Number")
print(f"Invoice: {invoice_num}")

# Iterate key-values
for kv in result.key_values:
    print(f"{kv.key}: {kv.value} ({kv.confidence})")

# Access tables
for table in result.tables:
    print(f"Table headers: {table.headers}")
    for row in table.rows:
        print(f"  Row: {row}")

# Export to JSON
json_output = result.to_dict()

# Check warnings
for warning in result.warnings:
    print(f"Warning: {warning.message}")
'''
    print(code_example)


def main():
    """Run all examples."""
    example_basic_extraction()
    example_with_schema()
    example_programmatic_usage()
    
    print("\n" + "=" * 60)
    print("PDF Extractor Module Ready!")
    print("=" * 60)
    print("\nUsage:")
    print("  from pdf_extractor import PDFExtractor")
    print("  extractor = PDFExtractor()")
    print("  result = extractor.extract('document.pdf')")
    print("  print(result.to_dict())")


if __name__ == "__main__":
    main()

