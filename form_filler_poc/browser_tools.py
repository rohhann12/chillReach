"""
Custom browser-use tools for form filling with memory integration.

These tools extend browser-use's Agent with form-filling capabilities
that leverage the per-user vector memory store.
"""

import logging
from typing import TYPE_CHECKING, Dict, Any

from browser_use import Tools, ActionResult, Browser

if TYPE_CHECKING:
    from form_filler_poc.user_memory import UserMemoryStore

logger = logging.getLogger(__name__)


def create_form_filler_tools(
    memory_store: "UserMemoryStore",
    user_id: str,
) -> Tools:
    """
    Create browser-use tools that integrate with the memory store.

    These tools allow the browser-use Agent to:
    1. Look up user data from the vector store using semantic search
    2. Get a value for any form field label
    3. List all available user data

    Args:
        memory_store: UserMemoryStore instance
        user_id: The user whose data to use

    Returns:
        Tools instance with custom form-filling actions
    """
    tools = Tools()

    @tools.action(
        description="Get the value to fill for a form field. Pass the field label/name and get back the user's value for it."
    )
    def get_fill_value(field_label: str, browser: Browser) -> ActionResult:
        """
        Given a form field label (like 'Email', 'Phone Number', 'Full Name'),
        returns the user's value for that field from their profile.

        Use this BEFORE using input_text to know what value to type.

        Args:
            field_label: The label or name of the form field

        Returns:
            The value to fill, or 'NOT_FOUND' if no match
        """
        try:
            results = memory_store.query_user_data(
                user_id=user_id,
                field_description=field_label,
                n_results=1
            )

            if results and results[0].get('confidence') in ['high', 'medium']:
                value = results[0]['value']
                field_name = results[0]['field_name']
                logger.info(f"✓ '{field_label}' → {field_name}: {value}")
                return ActionResult(
                    extracted_content=f"{value}"
                )
            else:
                logger.warning(f"✗ No match for: {field_label}")
                return ActionResult(
                    extracted_content="NOT_FOUND"
                )
        except Exception as e:
            logger.error(f"Error: {e}")
            return ActionResult(error=str(e))

    @tools.action(
        description="Get all user profile data available for form filling. Call this once to see all fields."
    )
    def get_all_user_data(browser: Browser) -> ActionResult:
        """
        Returns all available user data that can be used to fill forms.
        Call this at the start to know what data is available.
        """
        try:
            all_data = memory_store.get_all_user_data(user_id)
            if all_data:
                lines = [f"{k}: {v}" for k, v in all_data.items()]
                return ActionResult(
                    extracted_content="User profile data:\n" + "\n".join(lines)
                )
            else:
                return ActionResult(extracted_content="No user data available")
        except Exception as e:
            return ActionResult(error=str(e))

    @tools.action(
        description="Smart lookup: find the best matching user data for a field description using semantic search"
    )
    def smart_lookup(query: str, browser: Browser) -> ActionResult:
        """
        Semantic search for user data. Use when the field label doesn't
        exactly match standard field names.

        Examples:
            - 'mobile number' → finds phone
            - 'what company do you work for' → finds company
            - 'your email' → finds email_address
        """
        try:
            results = memory_store.query_user_data(
                user_id=user_id,
                field_description=query,
                n_results=3
            )

            if results:
                matches = []
                for r in results:
                    matches.append(f"- {r['field_name']}: {r['value']} ({r['confidence']})")
                return ActionResult(
                    extracted_content="Matches:\n" + "\n".join(matches)
                )
            else:
                return ActionResult(extracted_content="No matches found")
        except Exception as e:
            return ActionResult(error=str(e))

    return tools


def build_form_fill_task(url: str, memory_store: "UserMemoryStore", user_id: str) -> str:
    """
    Build a task prompt for browser-use that includes user data context.

    This creates an optimized prompt that tells the agent:
    1. What form to fill
    2. What user data is available
    3. How to match fields to data
    """
    all_data = memory_store.get_all_user_data(user_id)

    data_lines = "\n".join([f"  - {k}: {v}" for k, v in all_data.items()])

    task = f"""
Fill out the form at {url} with my information.

MY PROFILE DATA:
{data_lines}

INSTRUCTIONS:
1. Navigate to the URL
2. Find all form fields (inputs, textareas, selects)
3. For each field:
   - Look at its label/placeholder
   - Use get_fill_value(field_label) to get the value OR use the profile data above
   - Use input_text to fill the field
4. After filling all fields, submit the form

FIELD MATCHING TIPS:
- "Full Name" or "Name" → use full_name
- "Email" or "Email Address" → use email
- "Phone" or "Phone Number" or "Mobile" → use phone
- "LinkedIn" or "LinkedIn URL" → use linkedin
- "GitHub" → use github
- "Company" or "Current Company" → use company
- "Job Title" or "Position" or "Role" → use job_title

Fill ALL visible form fields, then submit.
"""
    return task

