"""
Jobs table schema for SQLite database.

This table stores job listings scraped from various sources with detailed information
about the company, position, location, and application details.
"""

import sqlite3
from typing import Optional
from pathlib import Path


class JobsTable:
    """Schema definition for the jobs table."""
    
    TABLE_NAME = "jobs"
    
    # SQL schema for creating the jobs table
    CREATE_TABLE_SQL = """
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            
            -- Job Identifiers
            job_id TEXT UNIQUE,
            ref_id TEXT,
            tracking_id TEXT,
            
            -- URLs
            input_url TEXT,
            apply_url TEXT,
            link TEXT,
            
            -- Job Details
            title TEXT,
            description_html TEXT,
            description_text TEXT,
            employment_type TEXT,
            seniority_level TEXT,
            job_function TEXT,
            
            -- Company Information
            company_name TEXT,
            company_description TEXT,
            company_slogan TEXT,
            company_logo TEXT,
            company_website TEXT,
            company_linkedin_url TEXT,
            company_employees_count TEXT,
            
            -- Company Address
            company_address_type TEXT,
            company_address_street_address TEXT,
            company_address_locality TEXT,
            company_address_region TEXT,
            company_address_postal_code TEXT,
            company_address_country TEXT,
            
            -- Location & Salary
            location TEXT,
            salary TEXT,
            salary_info_0 TEXT,
            salary_info_1 TEXT,
            
            -- Job Poster Information
            job_poster_name TEXT,
            job_poster_title TEXT,
            job_poster_photo TEXT,
            job_poster_profile_url TEXT,
            
            -- Metadata
            industries TEXT,
            benefits_0 TEXT,
            applicants_count INTEGER,
            posted_at TEXT,
            
            -- Timestamps
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """
    
    # Indexes for better query performance
    CREATE_INDEXES_SQL = [
        "CREATE INDEX IF NOT EXISTS idx_jobs_job_id ON jobs(job_id)",
        "CREATE INDEX IF NOT EXISTS idx_jobs_company_name ON jobs(company_name)",
        "CREATE INDEX IF NOT EXISTS idx_jobs_title ON jobs(title)",
        "CREATE INDEX IF NOT EXISTS idx_jobs_location ON jobs(location)",
        "CREATE INDEX IF NOT EXISTS idx_jobs_posted_at ON jobs(posted_at)",
        "CREATE INDEX IF NOT EXISTS idx_jobs_employment_type ON jobs(employment_type)",
    ]


def create_jobs_table(db_path: str = "data/app.db") -> None:
    """
    Create the jobs table in the SQLite database.
    
    Args:
        db_path: Path to the SQLite database file
    """
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(str(db_file))
    try:
        # Create table
        conn.execute(JobsTable.CREATE_TABLE_SQL)
        
        # Create indexes
        for index_sql in JobsTable.CREATE_INDEXES_SQL:
            conn.execute(index_sql)
        
        conn.commit()
        print(f"✓ Jobs table created successfully in {db_path}")
    except Exception as e:
        print(f"✗ Error creating jobs table: {e}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    # Create the table when run directly
    create_jobs_table()

