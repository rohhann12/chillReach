"""Check existing database schema."""

import sqlite3
from pathlib import Path

db_path = "form_filler_poc/data/app.db"
db_file = Path(db_path)

if not db_file.exists():
    print(f"Database does not exist at {db_path}")
else:
    conn = sqlite3.connect(str(db_file))
    
    # Get all tables
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    
    print(f"Tables in {db_path}:")
    for table in tables:
        print(f"\n=== Table: {table[0]} ===")
        cursor = conn.execute(f"PRAGMA table_info({table[0]})")
        columns = cursor.fetchall()
        for col in columns:
            print(f"  {col[1]} ({col[2]})")
    
    conn.close()

