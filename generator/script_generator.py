"""
Script generator: uses browser-use to explore an ATS form and produce a
reusable Playwright fill_form() function + field_map JSON.

Run once per platform (Greenhouse, Workday, Lever). The result is stored in
the form_scripts Supabase table and reused for every future application.
"""
from __future__ import annotations
import asyncio
import json
import re
from datetime import datetime, timezone

from browser_use import Agent, Browser
from browser_use.llm import ChatAnthropic
from db.client import get_client
from config import settings


# Default URL patterns for known ATSes
DEFAULT_URL_PATTERNS: dict[str, str] = {
    "greenhouse": "*.greenhouse.io/*",
    "workday": "*.myworkdayjobs.com/*",
    "lever": "jobs.lever.co/*",
}

SYSTEM_PROMPT = """You are a browser automation expert. Your task is to:
1. Navigate to the provided job application form URL.
2. Carefully explore EVERY input field on the page (scroll down to find all fields).
   For multi-page forms, explore all pages.
3. For each field note: its label/name, input type (text, select, checkbox, radio, file upload), and any options.
4. Generate a Python async function with this exact signature:
   async def fill_form(page, data: dict) -> None:
   The function must use Playwright to fill every field you found.
   For array fields (work experience, projects, education): loop over the list in data and
   click "Add" buttons as needed before filling each entry.
5. Generate a field_map JSON object that maps each field's semantic name to the dict key
   the fill_form function expects from data. For example:
   {"first_name": "personal_info.name_parts.first", "email": "personal_info.email", ...}
   For custom text questions, mark the value as: "custom_question:<the exact question text>"
   For file upload fields (resume), mark as: "file_upload:resume"

Output ONLY a JSON object in this exact format (no other text):
{
  "script": "<the full fill_form async function as a string>",
  "field_map": {<field semantic names mapped to data keys>}
}"""


async def _run_browser_agent(sample_url: str) -> dict:
    """Run browser-use agent to explore the form and generate the script."""
    llm = ChatAnthropic(
        model="claude-sonnet-4-6",
        api_key=settings.anthropic_api_key,
    )

    # headless=False so you can watch the agent work and intervene if needed
    browser = Browser(headless=False)

    agent = Agent(
        task=(
            f"Go to this job application form: {sample_url}\n\n"
            "Explore ALL form fields on every page/step of the application. "
            "Then generate a Playwright fill_form() function and field_map JSON. "
            + SYSTEM_PROMPT
        ),
        llm=llm,
        browser=browser,
    )

    result = await agent.run(max_steps=50)

    # Extract the JSON from the agent's final output
    final_text = ""
    if hasattr(result, "final_result"):
        final_text = result.final_result() or ""
    elif hasattr(result, "__str__"):
        final_text = str(result)

    # Try to parse JSON from the output
    # Look for the JSON block
    json_match = re.search(r'\{[\s\S]*"script"[\s\S]*"field_map"[\s\S]*\}', final_text)
    if json_match:
        return json.loads(json_match.group())

    # Fallback: try parsing the whole output
    return json.loads(final_text)


def generate_and_store(
    platform: str,
    sample_url: str,
    url_pattern: str | None = None,
) -> dict:
    """
    Main entry point: explore the form, generate a Playwright script,
    and store it in the form_scripts table.

    Returns the stored form_script record.
    """
    pattern = url_pattern or DEFAULT_URL_PATTERNS.get(platform, f"*.{platform}.io/*")

    print(f"[generator] Exploring {platform} form at: {sample_url}")
    agent_output = asyncio.run(_run_browser_agent(sample_url))

    script_code: str = agent_output.get("script", "")
    field_map: dict = agent_output.get("field_map", {})

    if not script_code:
        raise ValueError("Browser agent did not produce a script. Check the sample URL.")

    db = get_client()
    now = datetime.now(timezone.utc).isoformat()

    # Upsert — update if platform already exists
    existing = (
        db.table("form_scripts")
        .select("id,version")
        .eq("platform", platform)
        .execute()
    )

    if existing.data:
        new_version = existing.data[0]["version"] + 1
        result = (
            db.table("form_scripts")
            .update(
                {
                    "script_code": script_code,
                    "field_map": field_map,
                    "url_pattern": pattern,
                    "version": new_version,
                    "updated_at": now,
                }
            )
            .eq("platform", platform)
            .execute()
        )
    else:
        result = (
            db.table("form_scripts")
            .insert(
                {
                    "platform": platform,
                    "url_pattern": pattern,
                    "script_code": script_code,
                    "field_map": field_map,
                    "version": 1,
                    "created_at": now,
                    "updated_at": now,
                }
            )
            .execute()
        )

    stored = result.data[0] if result.data else {}
    print(f"[generator] Script stored for platform='{platform}', fields={list(field_map.keys())}")
    return stored
