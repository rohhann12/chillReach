"""
Tool definitions and implementations for the Claude orchestrator.

Each tool fetches a slice of the user's profile from Supabase and returns it
as a plain dict that Claude can reason about and pass to the Playwright runner.
"""
from __future__ import annotations
import json
import anthropic
from db.client import get_client


# ── Tool schemas (Anthropic tool_use format) ───────────────────────────────────

TOOL_DEFINITIONS: list[dict] = [
    {
        "name": "get_personal_info",
        "description": (
            "Fetch the applicant's basic personal information: name, email, phone, "
            "location, LinkedIn, GitHub, portfolio URL, and work authorization status."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "profile_id": {"type": "string", "description": "UUID of the profile"}
            },
            "required": ["profile_id"],
        },
    },
    {
        "name": "get_work_experience",
        "description": (
            "Fetch the applicant's work experience as an array of job objects. "
            "Each object has: company, title, start_date, end_date, duration, description, technologies."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "profile_id": {"type": "string", "description": "UUID of the profile"}
            },
            "required": ["profile_id"],
        },
    },
    {
        "name": "get_education",
        "description": "Fetch the applicant's education history (degrees, institutions, GPA).",
        "input_schema": {
            "type": "object",
            "properties": {
                "profile_id": {"type": "string", "description": "UUID of the profile"}
            },
            "required": ["profile_id"],
        },
    },
    {
        "name": "get_skills",
        "description": "Fetch the applicant's skills list with categories and years of experience.",
        "input_schema": {
            "type": "object",
            "properties": {
                "profile_id": {"type": "string", "description": "UUID of the profile"}
            },
            "required": ["profile_id"],
        },
    },
    {
        "name": "get_projects",
        "description": (
            "Fetch the applicant's projects as an array of project objects. "
            "Each object has: name, description, url, technologies, duration."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "profile_id": {"type": "string", "description": "UUID of the profile"}
            },
            "required": ["profile_id"],
        },
    },
    {
        "name": "get_achievements",
        "description": "Fetch the applicant's awards, certifications, and achievements.",
        "input_schema": {
            "type": "object",
            "properties": {
                "profile_id": {"type": "string", "description": "UUID of the profile"}
            },
            "required": ["profile_id"],
        },
    },
    {
        "name": "answer_custom_question",
        "description": (
            "Generate a thoughtful answer to a custom application question (e.g. 'Why do you want "
            "to work here?', 'Describe a challenge you overcame'). Uses the applicant's profile "
            "and job description to craft a relevant, personalised answer."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "The exact question text from the form"},
                "profile_id": {"type": "string", "description": "UUID of the profile"},
                "job_description": {
                    "type": "string",
                    "description": "Full job description text to tailor the answer",
                },
            },
            "required": ["question", "profile_id"],
        },
    },
    {
        "name": "tailor_experience",
        "description": (
            "Rewrite the applicant's work experience bullet points to better match the job "
            "requirements. Returns the tailored experience array."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "profile_id": {"type": "string", "description": "UUID of the profile"},
                "job_requirements": {
                    "type": "string",
                    "description": "Key requirements or responsibilities from the job posting",
                },
            },
            "required": ["profile_id", "job_requirements"],
        },
    },
]


# ── Tool implementations ────────────────────────────────────────────────────────

def get_personal_info(profile_id: str) -> dict:
    db = get_client()
    result = (
        db.table("profiles")
        .select(
            "id,name,email,phone,location_city,location_state,location_country,"
            "linkedin_url,github_url,portfolio_url,work_authorization"
        )
        .eq("id", profile_id)
        .single()
        .execute()
    )
    return result.data or {}


def get_work_experience(profile_id: str) -> list[dict]:
    db = get_client()
    result = (
        db.table("profiles")
        .select("work_experience")
        .eq("id", profile_id)
        .single()
        .execute()
    )
    return result.data.get("work_experience", []) if result.data else []


def get_education(profile_id: str) -> list[dict]:
    db = get_client()
    result = (
        db.table("education")
        .select("*")
        .eq("profile_id", profile_id)
        .execute()
    )
    return result.data or []


def get_skills(profile_id: str) -> list[dict]:
    db = get_client()
    result = (
        db.table("skills")
        .select("name,category,years_experience")
        .eq("profile_id", profile_id)
        .execute()
    )
    return result.data or []


def get_projects(profile_id: str) -> list[dict]:
    db = get_client()
    result = (
        db.table("profiles")
        .select("projects")
        .eq("id", profile_id)
        .single()
        .execute()
    )
    return result.data.get("projects", []) if result.data else []


def get_achievements(profile_id: str) -> list[dict]:
    db = get_client()
    result = (
        db.table("achievements")
        .select("title,issuer,issued_date,description")
        .eq("profile_id", profile_id)
        .execute()
    )
    return result.data or []


def answer_custom_question(
    question: str,
    profile_id: str,
    job_description: str = "",
) -> str:
    """Use Claude to generate an answer to a custom form question."""
    from config import settings

    personal = get_personal_info(profile_id)
    experience = get_work_experience(profile_id)
    education = get_education(profile_id)
    achievements = get_achievements(profile_id)

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    prompt = f"""You are helping {personal.get('name', 'an applicant')} answer a job application question.

APPLICANT PROFILE:
- Work experience: {json.dumps(experience, indent=2)}
- Education: {json.dumps(education, indent=2)}
- Achievements: {json.dumps(achievements, indent=2)}

JOB DESCRIPTION:
{job_description or 'Not provided'}

APPLICATION QUESTION:
{question}

Write a concise, genuine, first-person answer (2-4 sentences). Do not use buzzwords.
Focus on specific, relevant experience from the profile."""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


def tailor_experience(profile_id: str, job_requirements: str) -> list[dict]:
    """Use Claude to tailor work experience descriptions to the job requirements."""
    from config import settings

    experience = get_work_experience(profile_id)
    if not experience:
        return []

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    prompt = f"""You are tailoring a candidate's work experience for a job application.

ORIGINAL WORK EXPERIENCE:
{json.dumps(experience, indent=2)}

JOB REQUIREMENTS:
{job_requirements}

Rewrite ONLY the description field of each job entry to better highlight relevant skills and achievements
that match the job requirements. Keep descriptions concise (2-3 bullet points max).
Return the full array as valid JSON, preserving all other fields unchanged.
Output ONLY the JSON array, no explanation."""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}],
    )
    try:
        return json.loads(response.content[0].text)
    except json.JSONDecodeError:
        return experience  # fallback to original if parsing fails


# ── Tool dispatcher ─────────────────────────────────────────────────────────────

def dispatch_tool(tool_name: str, tool_input: dict) -> str:
    """Execute a tool by name and return its result as a JSON string."""
    match tool_name:
        case "get_personal_info":
            result = get_personal_info(**tool_input)
        case "get_work_experience":
            result = get_work_experience(**tool_input)
        case "get_education":
            result = get_education(**tool_input)
        case "get_skills":
            result = get_skills(**tool_input)
        case "get_projects":
            result = get_projects(**tool_input)
        case "get_achievements":
            result = get_achievements(**tool_input)
        case "answer_custom_question":
            result = answer_custom_question(**tool_input)
        case "tailor_experience":
            result = tailor_experience(**tool_input)
        case _:
            result = {"error": f"Unknown tool: {tool_name}"}
    return json.dumps(result, default=str)
