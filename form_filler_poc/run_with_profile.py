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
from form_filler_poc.integrated_form_filler import IntegratedFormFiller

# Your profile data (already vectorized)
PROFILE = {
    "personal_details": {
        "full_name": "Rohan Sharma",
        "first_name": "Rohan",
        "last_name": "Sharma",
        "phone": "9711631793",  # Just the number, no country code
        "country_code": "+91",  # Country code separate if needed
        "email": "rsharma7be22@thapar.edu",
        "linkedin": "https://linkedin.com/in/rohansharma",
        "github": "https://github.com/rohansharma",
        "address": "Thapar University Campus",
        "city": "Patiala",
        "state": "Punjab",
        "postal_code": "147004",
        "country": "India",
    },
    "education": {
        "university": "Thapar University",
        "degree": "Bachelor of Engineering",  # Workday only has B.E., not B.Tech
        "major": "Electronics and Computer Science",
        "location": "Patiala, Punjab",
        "start_date": "Sep 2022",
        "end_date": "May 2026",
        "graduation_year": "2026",
    },
    "work_experience": {
        "current_company": "TwoSpoon.ai",
        "current_role": "Full Stack Developer Intern",
        "current_duration": "Aug 2025 – Dec 2025",
        "years_of_experience": "1",
        "previous_company_1": "GoQuant",
        "previous_role_1": "Backend Developer Intern",
        "previous_duration_1": "Mar 2025 – Jun 2025",
        "technologies": "Typescript, Node.js, Next.js, Prometheus, Grafana",
    },
    "skills": {
        "programming_languages": "JavaScript, TypeScript, Python, Golang, C++",
        "frameworks": "Next.js, React.js, Node.js, Prisma",
        "databases": "PostgreSQL, MongoDB, Firebase, Redis, Supabase",
        "tools": "Docker, AWS, Nginx, Prometheus, Grafana, Git",
        "cloud": "Vercel, AWS",
    },
    "projects": {
        "project_1_name": "GetyouPlaced",
        "project_1_description": "Platform for mass cold-email outreach to startup CEOs/CTOs",
        "project_2_name": "CodeDarshan",
        "project_2_description": "Browser extension for program execution visualization",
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

