"""
Standalone script to create the jobs table in SQLite database.
Run this directly without importing the full form_filler_poc package.
"""

import sqlite3
from pathlib import Path


def create_jobs_table(db_path: str = "form_filler_poc/data/app.db", drop_existing: bool = False) -> None:
    """
    Create the jobs table in the SQLite database.

    Args:
        db_path: Path to the SQLite database file
        drop_existing: If True, drop the existing jobs table before creating new one
    """
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_file))
    try:
        # Drop existing table if requested
        if drop_existing:
            print("⚠️  Dropping existing 'jobs' table...")
            conn.execute("DROP TABLE IF EXISTS jobs")
            conn.commit()
            print("✓ Existing table dropped")

        # Create table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                -- Primary Key
                id TEXT PRIMARY KEY,

                -- Applicants & Apply
                applicantsCount INTEGER,
                applyUrl TEXT,

                -- Benefits
                benefits_0 TEXT,

                -- Company Address
                companyAddress_addressCountry TEXT,
                companyAddress_addressLocality TEXT,
                companyAddress_addressRegion TEXT,
                companyAddress_postalCode TEXT,
                companyAddress_streetAddress TEXT,
                companyAddress_type TEXT,

                -- Company Information
                companyDescription TEXT,
                companyEmployeesCount TEXT,
                companyLinkedinUrl TEXT,
                companyLogo TEXT,
                companyName TEXT,
                companySlogan TEXT,
                companyWebsite TEXT,

                -- Job Description
                descriptionHtml TEXT,
                descriptionText TEXT,

                -- Employment Details
                employmentType TEXT,

                -- URLs & Links
                inputUrl TEXT,
                link TEXT,

                -- Job Details
                industries TEXT,
                jobFunction TEXT,
                location TEXT,
                postedAt TEXT,
                refId TEXT,
                seniorityLevel TEXT,
                title TEXT,
                trackingId TEXT,

                -- Salary Information
                salary TEXT,
                salaryInfo_0 TEXT,
                salaryInfo_1 TEXT,

                -- Job Poster Information
                jobPosterName TEXT,
                jobPosterPhoto TEXT,
                jobPosterProfileUrl TEXT,
                jobPosterTitle TEXT,

                -- Timestamps
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_jobs_id ON jobs(id)",
            "CREATE INDEX IF NOT EXISTS idx_jobs_companyName ON jobs(companyName)",
            "CREATE INDEX IF NOT EXISTS idx_jobs_title ON jobs(title)",
            "CREATE INDEX IF NOT EXISTS idx_jobs_location ON jobs(location)",
            "CREATE INDEX IF NOT EXISTS idx_jobs_postedAt ON jobs(postedAt)",
            "CREATE INDEX IF NOT EXISTS idx_jobs_employmentType ON jobs(employmentType)",
        ]
        
        for index_sql in indexes:
            conn.execute(index_sql)
        
        conn.commit()
        print(f"✓ Jobs table created successfully in {db_path}")
        
        # Show table info
        cursor = conn.execute("PRAGMA table_info(jobs)")
        columns = cursor.fetchall()
        print(f"\n✓ Table has {len(columns)} columns:")
        for col in columns:
            print(f"  - {col[1]} ({col[2]})")
            
    except Exception as e:
        print(f"✗ Error creating jobs table: {e}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    # Drop existing table and create new one
    create_jobs_table(drop_existing=True)

