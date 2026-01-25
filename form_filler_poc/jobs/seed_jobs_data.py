"""
Script to seed jobs data from CSV files into the SQLite database.
"""

import sqlite3
import csv
from pathlib import Path
from typing import List


def seed_jobs_from_csv(csv_files: List[str], db_path: str = "form_filler_poc/data/app.db") -> None:
    """
    Seed jobs data from CSV files into the database.
    
    Args:
        csv_files: List of paths to CSV files
        db_path: Path to the SQLite database file
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    total_inserted = 0
    total_skipped = 0
    
    try:
        for csv_file in csv_files:
            csv_path = Path(csv_file)
            if not csv_path.exists():
                print(f"⚠️  CSV file not found: {csv_file}")
                continue
            
            print(f"\n📂 Processing: {csv_file}")
            
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row_num, row in enumerate(reader, start=2):  # start=2 because row 1 is header
                    try:
                        # Map CSV columns to database columns
                        # Handle the slash notation in CSV headers (e.g., "benefits/0" -> "benefits_0")
                        data = {
                            'id': row.get('id', ''),
                            'applicantsCount': row.get('applicantsCount', ''),
                            'applyUrl': row.get('applyUrl', ''),
                            'benefits_0': row.get('benefits/0', ''),
                            'companyAddress_addressCountry': row.get('companyAddress/addressCountry', ''),
                            'companyAddress_addressLocality': row.get('companyAddress/addressLocality', ''),
                            'companyAddress_addressRegion': row.get('companyAddress/addressRegion', ''),
                            'companyAddress_postalCode': row.get('companyAddress/postalCode', ''),
                            'companyAddress_streetAddress': row.get('companyAddress/streetAddress', ''),
                            'companyAddress_type': row.get('companyAddress/type', ''),
                            'companyDescription': row.get('companyDescription', ''),
                            'companyEmployeesCount': row.get('companyEmployeesCount', ''),
                            'companyLinkedinUrl': row.get('companyLinkedinUrl', ''),
                            'companyLogo': row.get('companyLogo', ''),
                            'companyName': row.get('companyName', ''),
                            'companySlogan': row.get('companySlogan', ''),
                            'companyWebsite': row.get('companyWebsite', ''),
                            'descriptionHtml': row.get('descriptionHtml', ''),
                            'descriptionText': row.get('descriptionText', ''),
                            'employmentType': row.get('employmentType', ''),
                            'inputUrl': row.get('inputUrl', ''),
                            'link': row.get('link', ''),
                            'industries': row.get('industries', ''),
                            'jobFunction': row.get('jobFunction', ''),
                            'location': row.get('location', ''),
                            'postedAt': row.get('postedAt', ''),
                            'refId': row.get('refId', ''),
                            'seniorityLevel': row.get('seniorityLevel', ''),
                            'title': row.get('title', ''),
                            'trackingId': row.get('trackingId', ''),
                            'salary': row.get('salary', ''),
                            'salaryInfo_0': row.get('salaryInfo/0', ''),
                            'salaryInfo_1': row.get('salaryInfo/1', ''),
                            'jobPosterName': row.get('jobPosterName', ''),
                            'jobPosterPhoto': row.get('jobPosterPhoto', ''),
                            'jobPosterProfileUrl': row.get('jobPosterProfileUrl', ''),
                            'jobPosterTitle': row.get('jobPosterTitle', ''),
                        }
                        
                        # Convert empty strings to None for INTEGER fields
                        if data['applicantsCount'] == '':
                            data['applicantsCount'] = None
                        
                        # Insert into database
                        cursor.execute("""
                            INSERT OR REPLACE INTO jobs (
                                id, applicantsCount, applyUrl, benefits_0,
                                companyAddress_addressCountry, companyAddress_addressLocality,
                                companyAddress_addressRegion, companyAddress_postalCode,
                                companyAddress_streetAddress, companyAddress_type,
                                companyDescription, companyEmployeesCount, companyLinkedinUrl,
                                companyLogo, companyName, companySlogan, companyWebsite,
                                descriptionHtml, descriptionText, employmentType,
                                inputUrl, link, industries, jobFunction, location,
                                postedAt, refId, seniorityLevel, title, trackingId,
                                salary, salaryInfo_0, salaryInfo_1,
                                jobPosterName, jobPosterPhoto, jobPosterProfileUrl, jobPosterTitle
                            ) VALUES (
                                :id, :applicantsCount, :applyUrl, :benefits_0,
                                :companyAddress_addressCountry, :companyAddress_addressLocality,
                                :companyAddress_addressRegion, :companyAddress_postalCode,
                                :companyAddress_streetAddress, :companyAddress_type,
                                :companyDescription, :companyEmployeesCount, :companyLinkedinUrl,
                                :companyLogo, :companyName, :companySlogan, :companyWebsite,
                                :descriptionHtml, :descriptionText, :employmentType,
                                :inputUrl, :link, :industries, :jobFunction, :location,
                                :postedAt, :refId, :seniorityLevel, :title, :trackingId,
                                :salary, :salaryInfo_0, :salaryInfo_1,
                                :jobPosterName, :jobPosterPhoto, :jobPosterProfileUrl, :jobPosterTitle
                            )
                        """, data)
                        
                        total_inserted += 1
                        
                    except Exception as e:
                        print(f"  ⚠️  Error on row {row_num}: {str(e)[:100]}")
                        total_skipped += 1
                        continue
            
            print(f"  ✓ Processed {csv_file}")
        
        conn.commit()
        print(f"\n✅ Seeding complete!")
        print(f"   📊 Total inserted/updated: {total_inserted}")
        print(f"   ⚠️  Total skipped: {total_skipped}")
        
        # Show count
        cursor.execute("SELECT COUNT(*) FROM jobs")
        count = cursor.fetchone()[0]
        print(f"   📈 Total jobs in database: {count}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    # List your CSV files here
    csv_files = [
        "form_filler_poc/data/dats-2.csv",
        # Add the second CSV file path here
    ]
    
    seed_jobs_from_csv(csv_files)

