"""
Run form filler on a form URL with optional authentication.

Usage:
    python run_jpmc.py [URL] [--auth EMAIL]

Examples:
    python run_jpmc.py  # Fill Google Form (no auth)
    python run_jpmc.py https://example.com/apply --auth user@email.com

If authentication is required, the script will wait for OTP input.
"""
import asyncio
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

from integrated_form_filler import IntegratedFormFiller
from logging_config import setup_logging

# Setup logging
setup_logging(level="INFO", json_output=True)

# Sample profile - customize with your data
profile = {
    'personal_details': {
        'full_name': 'Rohan Sharma',
        'first_name': 'Rohan',
        'last_name': 'Sharma',
        'email': 'rohan.sharma@example.com',
        'phone': '5551234567',
        'address': '123 Main Street',
        'city': 'New York',
        'state': 'NY',
        'zip_code': '10001',
        'country': 'United States',
    },
    'work_experience': {
        'current_company': 'Tech Corp',
        'current_title': 'Senior Software Engineer',
        'years_experience': '5',
        'previous_company': 'Startup Inc',
        'previous_title': 'Software Engineer',
    },
    'education': {
        'degree': 'Bachelor of Science in Computer Science',
        'university': 'MIT',
        'graduation_year': '2019',
        'gpa': '3.8',
    },
    'skills': {
        'technical_skills': 'Python, Java, JavaScript, AWS, Docker, Kubernetes',
        'languages': 'English (Native), Hindi (Fluent)',
    },
    'documents': {
        'linkedin_url': 'https://linkedin.com/in/rohansharma',
        'github_url': 'https://github.com/rohansharma',
    },
    'disclosures': {
        'authorized_to_work': 'Yes',
        'requires_sponsorship': 'No',
        'willing_to_relocate': 'Yes',
    }
}

# Default URL - Google Form
DEFAULT_URL = 'https://docs.google.com/forms/d/e/1FAIpQLSd3WiiBKRkUpLZ8-mvsa8OZdVkxrrt1JJMfAMTqB6IWW1ID9g/viewform'


def parse_args():
    """Parse command line arguments."""
    url = DEFAULT_URL
    auth_email = None

    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == '--auth' and i + 1 < len(args):
            auth_email = args[i + 1]
            i += 2
        elif not args[i].startswith('--'):
            url = args[i]
            i += 1
        else:
            i += 1

    return url, auth_email


def start_otp_listener(filler):
    """Start a thread to listen for OTP input."""
    import threading

    def listen():
        while True:
            try:
                otp = input("\n🔐 Enter OTP code (or 'q' to quit): ")
                if otp.lower() == 'q':
                    break
                if otp.strip():
                    filler.submit_otp(otp.strip())
                    print(f"✅ OTP '{otp.strip()}' submitted!")
            except EOFError:
                break
            except Exception:
                break

    thread = threading.Thread(target=listen, daemon=True)
    thread.start()
    return thread


async def main():
    url, auth_email = parse_args()

    print(f"\n{'='*60}")
    print("FORM FILLER")
    print(f"{'='*60}")
    print(f"URL: {url}")
    if auth_email:
        print(f"Auth Email: {auth_email}")
        print("⚠️  If OTP is required, enter it when prompted.")
    print(f"{'='*60}\n")

    filler = IntegratedFormFiller(
        user_id='rohan_form',
        user_profile=profile,
        use_cloud=False,
        model='gemini-2.0-flash',
        auth_email=auth_email,  # Pass auth email if provided
    )

    # Start OTP listener thread if auth is enabled
    otp_thread = None
    if auth_email:
        otp_thread = start_otp_listener(filler)

    # Use fresh browser (not existing session)
    result = await filler.fill_form(
        url=url,
        max_steps=50,
        headless=False,  # Show browser
        use_existing_browser=False  # Launch new browser
    )

    # OTP thread is daemon, will end with main process

    print('\n' + '='*60)
    print('FORM FILL RESULT')
    print('='*60)
    print(f'Success: {result["success"]}')
    print(f'Fields filled: {len(result["filled_fields"])} - {result["filled_fields"]}')
    print(f'Fallback fields: {len(result.get("fallback_fields", []))} - {result.get("fallback_fields", [])}')
    print(f'Pages completed: {len(result["pages_completed"])}')
    print(f'Form submitted: {result["form_submitted"]}')
    print(f'Steps: {result["steps"]}')
    print(f'Duration: {result["duration_seconds"]:.1f}s')
    if result.get('error'):
        print(f'Error: {result["error"]}')
    print('='*60)

if __name__ == '__main__':
    asyncio.run(main())
