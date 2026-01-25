#!/usr/bin/env python3
"""
Form Filler CLI - Command-line interface for batch form filling.

Usage:
    # Add a job to the queue
    python -m form_filler_poc.scripts.cli add --user user123 --url "https://example.com/form"

    # Process the queue
    python -m form_filler_poc.scripts.cli run --continuous

    # Check job status
    python -m form_filler_poc.scripts.cli status --job abc123

    # Get stats
    python -m form_filler_poc.scripts.cli stats

    # Load user profile from JSON
    python -m form_filler_poc.scripts.cli load-profile --user user123 --file profile.json
"""

import argparse
import asyncio
import json
import uuid
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

from form_filler_poc.jobs.job_tracker import JobTracker
from form_filler_poc.services.user_memory import UserMemoryStore
from form_filler_poc.logging_config import setup_logging
from form_filler_poc.scripts.batch_runner import process_queue, fill_form_with_tracking


def cmd_add(args, tracker: JobTracker):
    """Add a job to the queue."""
    job_id = str(uuid.uuid4())[:8]
    job = tracker.create_job(
        job_id=job_id,
        user_id=args.user,
        form_url=args.url,
        metadata={"priority": args.priority} if args.priority else None
    )
    print(f"✅ Job created: {job_id}")
    print(f"   User: {args.user}")
    print(f"   URL: {args.url}")
    return job_id


def cmd_status(args, tracker: JobTracker):
    """Check job status."""
    if args.job:
        job = tracker.get_job(args.job)
        if job:
            print(f"\nJob: {job['job_id']}")
            print(f"  User: {job['user_id']}")
            print(f"  URL: {job['form_url']}")
            print(f"  Status: {job['status']}")
            print(f"  Created: {job['created_at']}")
            print(f"  Confirmation: {'Yes' if job['confirmation_detected'] else 'No'}")
            if job['error_message']:
                print(f"  Error: {job['error_message']}")
            if job['logs']:
                print(f"\n  Logs:\n{job['logs']}")
        else:
            print(f"Job not found: {args.job}")
    elif args.user:
        jobs = tracker.get_jobs_by_user(args.user)
        print(f"\nJobs for user {args.user}:")
        for job in jobs:
            status_icon = {"success": "✅", "failed": "❌", "partial": "⚠️", "running": "🔄", "pending": "⏳"}.get(job['status'], "?")
            print(f"  {status_icon} {job['job_id']}: {job['status']} - {job['form_url'][:50]}...")


def cmd_stats(args, tracker: JobTracker):
    """Show job statistics."""
    stats = tracker.get_stats()
    print("\n📊 Job Statistics:")
    for status, count in stats.items():
        icon = {"success": "✅", "failed": "❌", "partial": "⚠️", "running": "🔄", "pending": "⏳"}.get(status, "?")
        print(f"  {icon} {status}: {count}")
    print(f"  Total: {sum(stats.values())}")


def cmd_run(args, tracker: JobTracker, memory: UserMemoryStore):
    """Process the job queue."""
    setup_logging(level=args.log_level, json_output=not args.no_json)
    headless = not args.no_headless
    print(f"🚀 Starting batch runner")
    print(f"   Continuous: {args.continuous}")
    print(f"   Headless: {headless}")
    print(f"   Log level: {args.log_level}")
    asyncio.run(process_queue(tracker, memory, continuous=args.continuous, headless=headless))


def cmd_load_profile(args, memory: UserMemoryStore):
    """Load a user profile from JSON or resume file."""
    from pathlib import Path

    file_path = Path(args.file)
    ext = file_path.suffix.lower()

    if ext == ".json":
        # Load from JSON
        with open(args.file, 'r') as f:
            profile = json.load(f)
        memory.add_sectioned_profile(args.user, profile)
    elif ext in [".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp"]:
        # Parse from resume
        from form_filler_poc.utils import ProfileLoader
        loader = ProfileLoader(memory)
        profile = loader.load_from_resume(args.user, args.file)
    else:
        print(f"❌ Unsupported file type: {ext}")
        print("   Supported: .json, .pdf, .png, .jpg, .jpeg, .tiff, .bmp")
        return

    sections = memory.list_sections(args.user)
    print(f"✅ Loaded profile for user: {args.user}")
    print(f"   Sections: {', '.join(sections)}")

    # Show a summary of what was loaded
    all_data = memory.get_all_user_data(args.user)
    for section, fields in all_data.items():
        if fields:
            print(f"   [{section}]: {len(fields)} fields")


def main():
    parser = argparse.ArgumentParser(description="Form Filler CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Add job
    add_parser = subparsers.add_parser("add", help="Add a job to the queue")
    add_parser.add_argument("--user", "-u", required=True, help="User ID")
    add_parser.add_argument("--url", required=True, help="Form URL")
    add_parser.add_argument("--priority", type=int, help="Priority (optional)")

    # Status
    status_parser = subparsers.add_parser("status", help="Check job status")
    status_parser.add_argument("--job", "-j", help="Job ID")
    status_parser.add_argument("--user", "-u", help="User ID")

    # Stats
    subparsers.add_parser("stats", help="Show job statistics")

    # Run
    run_parser = subparsers.add_parser("run", help="Process the job queue")
    run_parser.add_argument("--continuous", "-c", action="store_true", help="Run continuously")
    run_parser.add_argument("--log-level", default="INFO", help="Log level")
    run_parser.add_argument("--no-json", action="store_true", help="Disable JSON logging")
    run_parser.add_argument("--no-headless", action="store_true", help="Show browser UI")

    # Load profile
    profile_parser = subparsers.add_parser("load-profile", help="Load user profile from JSON or resume")
    profile_parser.add_argument("--user", "-u", required=True, help="User ID")
    profile_parser.add_argument("--file", "-f", required=True, help="Profile file (JSON, PDF, or image)")

    args = parser.parse_args()

    # Initialize components
    tracker = JobTracker()
    memory = UserMemoryStore()

    if args.command == "add":
        cmd_add(args, tracker)
    elif args.command == "status":
        cmd_status(args, tracker)
    elif args.command == "stats":
        cmd_stats(args, tracker)
    elif args.command == "run":
        cmd_run(args, tracker, memory)
    elif args.command == "load-profile":
        cmd_load_profile(args, memory)


if __name__ == "__main__":
    main()

