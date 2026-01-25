"""
Standalone script to create the user_selected_jobs table in SQLite database.
Run this directly without importing the full form_filler_poc package.
"""

import sqlite3
from pathlib import Path


def create_user_selected_jobs_table(db_path: str = "form_filler_poc/data/app.db", drop_existing: bool = False) -> None:
    """
    Create the user_selected_jobs table in the SQLite database.

    Args:
        db_path: Path to the SQLite database file
        drop_existing: If True, drop the existing table before creating new one
    """
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_file))
    try:
        # Drop existing table if requested
        if drop_existing:
            print("⚠️  Dropping existing 'user_selected_jobs' table...")
            conn.execute("DROP TABLE IF EXISTS user_selected_jobs")
            conn.commit()
            print("✓ Existing table dropped")

        # Create table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_selected_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                job_id TEXT NOT NULL,
                session_id TEXT NOT NULL,
                selected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                
                -- Foreign keys
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (job_id) REFERENCES jobs(id),
                
                -- Ensure unique combination of user, job, and session
                UNIQUE(user_id, job_id, session_id)
            )
        """)
        
        # Create indexes for better query performance
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_user_selected_jobs_user_id ON user_selected_jobs(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_user_selected_jobs_session_id ON user_selected_jobs(session_id)",
            "CREATE INDEX IF NOT EXISTS idx_user_selected_jobs_job_id ON user_selected_jobs(job_id)",
            "CREATE INDEX IF NOT EXISTS idx_user_selected_jobs_user_session ON user_selected_jobs(user_id, session_id)",
        ]
        
        for index_sql in indexes:
            conn.execute(index_sql)
        
        conn.commit()
        print(f"✓ user_selected_jobs table created successfully in {db_path}")
        
        # Show table info
        cursor = conn.execute("PRAGMA table_info(user_selected_jobs)")
        columns = cursor.fetchall()
        print(f"\n✓ Table has {len(columns)} columns:")
        for col in columns:
            print(f"  - {col[1]} ({col[2]})")
            
    except Exception as e:
        print(f"✗ Error creating user_selected_jobs table: {e}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    # Drop existing table and create new one
    create_user_selected_jobs_table(drop_existing=True)

