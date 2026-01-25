#!/usr/bin/env python3
"""
Run form filler with existing Chrome profile (preserves login sessions).

Usage:
    # Using Default profile (rsharma7_be22@thapar.edu):
    python run_with_profile.py "https://jobs.example.com/apply"
    
    # Using different profile:
    python run_with_profile.py "https://jobs.example.com/apply" --profile "Profile 3"
    
    # With wait-for-login (manual login first, then agent takes over):
    python run_with_profile.py "https://jobs.example.com/apply" --wait-for-login
"""

import asyncio
import argparse
import os
import sys
from pathlib import Path

# Add parent dir to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from form_filler_poc.services.integrated_form_filler import IntegratedFormFiller

# Your profile data (already vectorized)
PROFILE = {
    "personal_details": {
        "full_name": "Rohan Sharma",
        "first_name": "Rohan",
        "last_name": "Sharma",
        "phone": "+91-9711631793",
        "phone_number": "9711631793",
        "country_code": "+91",
        "email": "rsharma7be22@thapar.edu",
        "linkedin": "https://linkedin.com/in/rohansharma",
        "github": "https://github.com/rohansharma",
        "leetcode": "https://leetcode.com/rohansharma",
        "codeforces": "https://codeforces.com/profile/rohansharma",
        "address": "Thapar University Campus",
        "city": "Patiala",
        "state": "Punjab",
        "postal_code": "147004",
        "country": "India",
    },
    "education": {
        "university": "Thapar University, Patiala, Punjab",
        "institution": "Thapar University, Patiala, Punjab",
        "degree": "Bachelor of Technology (B.Tech)",
        "major": "Electronics and Computer Science",
        "location": "Patiala, Punjab",
        "start_date": "Sep 2022",
        "end_date": "May 2026",
        "duration": "Sep 2022 – May 2026",
        "graduation_year": "2026",
    },
    "work_experience": {
        # Current job
        "current_company": "Clearsight Technologies (Apptile.com)",
        "current_role": "Software Engineer (Full-time)",
        "current_location": "Bangalore (Onsite)",
        "current_duration": "Dec 2025 – Present",
        "current_tech": "TypeScript, Node.js, Next.js",
        "current_highlights": "Built a Git-based revert system for AI-generated code with full database + chat history sync. Fixed critical UI bugs leading to 10% revenue increase and improved customer experience.",
        # Previous job 1
        "previous_company_1": "TwoSpoon.ai",
        "previous_role_1": "AI Intern",
        "previous_location_1": "Bangalore (Onsite)",
        "previous_duration_1": "Sep 2025 – Nov 2025",
        "previous_tech_1": "TypeScript, Node.js, Next.js",
        "previous_highlights_1": "Built analytics dashboard using Jira APIs for real-time ticket lifecycle insights. Designed Jira webhook architecture with workflow sync latency under 5ms.",
        # Previous job 2
        "previous_company_2": "GoQuant",
        "previous_role_2": "Backend Developer Intern",
        "previous_location_2": "Remote",
        "previous_duration_2": "May 2025 – Jun 2025",
        "previous_tech_2": "TypeScript, Node.js, Prometheus, Grafana",
        "previous_highlights_2": "Achieved <500ms latency using async event-driven pipelines. Built Grafana dashboards tracking KPIs like block time and transaction fees.",
        "years_of_experience": "1",
        "technologies": "TypeScript, Node.js, Next.js, Prometheus, Grafana",
    },
    "open_source": {
        "contribution_1_project": "Autumn (YC F24)",
        "contribution_1_role": "Open Source Contributor (PR)",
        "contribution_1_date": "July 2025",
        "contribution_1_tech": "Next.js, TypeScript",
        "contribution_1_highlights": "Added dashboard CTA with API integrations. Improved engagement and efficiency by 50%.",
        "contribution_2_project": "Mail.Zero (YC 25)",
        "contribution_2_role": "Open Source Contributor (PR)",
        "contribution_2_date": "October 2025",
        "contribution_2_tech": "Next.js, TypeScript",
        "contribution_2_highlights": "Removed 100% redundant API calls, reducing backend load.",
    },
    "skills": {
        "programming_languages": "JavaScript, TypeScript, C++, HTML, CSS, SQL",
        "languages": "JavaScript, TypeScript, C++, HTML, CSS, SQL",
        "frameworks": "Next.js, React.js, Node.js, Prisma, Docker, AWS, Nginx, Prometheus, Grafana",
        "frameworks_tools": "Next.js, React.js, Node.js, Prisma, Docker, AWS, Nginx, Prometheus, Grafana",
        "databases": "PostgreSQL, MongoDB, Firebase, Redis",
        "tools": "Docker, AWS, Nginx, Prometheus, Grafana, Git, GitHub",
        "version_control": "Git, GitHub",
        "cloud": "Vercel, AWS",
    },
    "projects": {
        "project_1_name": "GetYouPlaced",
        "project_1_tech": "TypeScript, Next.js, Supabase, Vercel",
        "project_1_description": "Cold-email outreach platform targeting newly funded startup founders. Implemented web scraping pipelines for external datasets. Optimized joins on 70k+ records for performance and data integrity.",
        "project_1_links": "Live Website, GitHub",
        "project_2_name": "CodeDarshan",
        "project_2_users": "30 active users",
        "project_2_tech": "Browser Extension, TypeScript, React.js, jQuery",
        "project_2_description": "Debugging assistant with execution tracing & visual hints. 80% accuracy, 15K+ Twitter impressions. Winner: Most Voted Award, Makeathon5 (National Hackathon, MLSC TIET).",
        "project_2_links": "Demo",
    },
}


async def main():
    parser = argparse.ArgumentParser(description="Fill forms with your Chrome profile")
    parser.add_argument("url", help="URL of the form to fill")
    parser.add_argument(
        "--profile",
        default="Default",
        help="Chrome profile name (Default, Profile 3, etc.)",
    )
    parser.add_argument(
        "--wait-for-login",
        action="store_true",
        help="Wait for manual login before filling (press Enter when ready)",
    )
    parser.add_argument(
        "--login-delay",
        type=int,
        default=20,
        help="Seconds to wait for manual login (default: 20)",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=50,
        help="Maximum agent steps",
    )
    
    args = parser.parse_args()
    
    # Load env
    load_dotenv()
    
    print(f"🔧 Configuration:")
    print(f"   URL: {args.url}")
    print(f"   Chrome Profile: {args.profile}")
    print(f"   Login delay: {args.login_delay}s")
    print(f"   Max steps: {args.max_steps}")
    print()
    
    # Create filler
    filler = IntegratedFormFiller(
        user_id="rohan_sharma_001",
        user_profile=PROFILE,
        use_cloud=False,
    )
    
    print("✅ Profile loaded and vectorized")
    print()
    
    # Important: Close any existing Chrome instances using this profile
    print("⚠️  IMPORTANT: Close Chrome if it's using the same profile!")
    print("   (Chrome locks the profile directory)")
    print()
    
    # Run form filler
    result = await filler.fill_form(
        url=args.url,
        max_steps=args.max_steps,
        chrome_profile=args.profile,
        wait_for_login=args.wait_for_login,
        login_delay=args.login_delay,
    )
    
    print("\n" + "=" * 50)
    print(f"📊 RESULT: {'✅ SUCCESS' if result['success'] else '❌ FAILED'}")
    print(f"   Steps: {result['steps']}")
    print(f"   Fields filled: {len(result['filled_fields'])}")
    print(f"   Form submitted: {result['form_submitted']}")
    if result['error']:
        print(f"   Error: {result['error']}")
    print("=" * 50)
    
    return result


if __name__ == "__main__":
    asyncio.run(main())

