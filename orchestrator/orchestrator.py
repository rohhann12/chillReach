"""
Master orchestrator: Claude agent that fetches profile data via tool calls,
then assembles the filled_data dict to pass to the Playwright runner.
"""
from __future__ import annotations
import json
import re
import anthropic
from db.client import get_client
from orchestrator.tools import TOOL_DEFINITIONS, dispatch_tool
from config import settings

_anthropic = anthropic.Anthropic(api_key=settings.anthropic_api_key)


# ── Platform detection ─────────────────────────────────────────────────────────

PLATFORM_PATTERNS: dict[str, re.Pattern] = {
    "greenhouse": re.compile(r"greenhouse\.io", re.IGNORECASE),
    "workday": re.compile(r"myworkdayjobs\.com|workday\.com", re.IGNORECASE),
    "lever": re.compile(r"jobs\.lever\.co", re.IGNORECASE),
}


def detect_platform(url: str) -> str | None:
    for platform, pattern in PLATFORM_PATTERNS.items():
        if pattern.search(url):
            return platform
    return None


def get_form_script(platform: str) -> dict | None:
    """Fetch the Playwright script + field_map for a given platform."""
    db = get_client()
    result = (
        db.table("form_scripts")
        .select("id,platform,script_code,field_map,url_pattern")
        .eq("platform", platform)
        .single()
        .execute()
    )
    return result.data


# ── Main orchestrator ──────────────────────────────────────────────────────────

def orchestrate(
    url: str,
    profile_id: str,
    job_description: str | None = None,
) -> dict:
    """
    Run the full orchestration loop:
    1. Detect platform from URL
    2. Fetch the registered Playwright script + field_map
    3. Claude makes tool calls to gather profile data
    4. Return filled_data dict + script_code for the runner

    Returns:
        {
            "platform": str,
            "script_code": str,
            "filled_data": dict,   # all data the Playwright script needs
            "error": str | None,
        }
    """
    # Step 1 — detect platform
    platform = detect_platform(url)
    if not platform:
        return {"error": f"Could not detect ATS platform from URL: {url}"}

    # Step 2 — fetch script
    form_script = get_form_script(platform)
    if not form_script:
        return {
            "error": (
                f"No script registered for platform '{platform}'. "
                f"Run POST /scripts/generate first."
            )
        }

    field_map: dict = form_script.get("field_map", {})
    script_code: str = form_script["script_code"]

    # Step 3 — Claude tool-calling loop to gather all required data
    system_prompt = f"""You are a form-filling assistant. Your job is to collect all data needed
to fill a {platform} job application form for profile ID: {profile_id}.

The form has the following fields (field_map):
{json.dumps(field_map, indent=2)}

Job URL: {url}
Job description: {job_description or 'Not provided'}

Use the available tools to fetch the required profile data. For any custom text questions
in the field_map (marked as "custom_question"), call answer_custom_question with the question text.
For work experience descriptions, call tailor_experience if a job description is provided.

Once you have all the data, output a JSON object called "filled_data" that maps every field
in the field_map to its value. Output ONLY this JSON object, no explanation.
Start your final response with the exact string: FILLED_DATA:"""

    messages = [
        {
            "role": "user",
            "content": f"Please collect all form data for the {platform} application at {url}",
        }
    ]

    filled_data: dict = {}

    # Agentic loop — max 10 rounds to avoid runaway
    for _ in range(10):
        response = _anthropic.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2000,
            system=system_prompt,
            tools=TOOL_DEFINITIONS,
            messages=messages,
        )

        # Append assistant response to conversation
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            # Extract filled_data from the final text block
            for block in response.content:
                if block.type == "text" and "FILLED_DATA:" in block.text:
                    json_str = block.text.split("FILLED_DATA:", 1)[1].strip()
                    try:
                        filled_data = json.loads(json_str)
                    except json.JSONDecodeError:
                        # Try to extract JSON from the text
                        match = re.search(r"\{.*\}", json_str, re.DOTALL)
                        if match:
                            filled_data = json.loads(match.group())
            break

        if response.stop_reason == "tool_use":
            # Process all tool calls in this response
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    tool_result = dispatch_tool(block.name, block.input)
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": tool_result,
                        }
                    )

            messages.append({"role": "user", "content": tool_results})

    return {
        "platform": platform,
        "script_code": script_code,
        "filled_data": filled_data,
        "error": None,
    }
