"""
LLM Decision Layer - Intelligent decision making for form filling.

This module provides:
1. Page state analysis (detect if fields are already filled)
2. Smart fallback for unknown/ambiguous fields
3. Navigation decisions when stuck
4. Recovery strategies for roadblocks

The decision layer acts as a "supervisor" that helps the agent:
- Skip already-filled pages
- Generate reasonable values for unknown fields
- Find alternative navigation paths when stuck
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class DecisionType(str, Enum):
    FILL_FIELD = "fill_field"
    SKIP_PAGE = "skip_page"
    NAVIGATE_NEXT = "navigate_next"
    FALLBACK_VALUE = "fallback_value"
    RETRY_WITH_ALTERNATIVE = "retry_alternative"
    ESCALATE = "escalate"


@dataclass
class Decision:
    """A decision made by the LLM layer."""
    decision_type: DecisionType
    action: str
    value: Optional[str] = None
    confidence: float = 0.0
    reasoning: str = ""


class LLMDecisionLayer:
    """
    LLM-powered decision layer for intelligent form filling.
    
    Provides:
    1. analyze_page_state() - Check if page needs filling
    2. get_fallback_value() - Generate value for unknown fields
    3. find_navigation_option() - Find way to proceed when stuck
    4. recover_from_error() - Handle errors gracefully
    """
    
    def __init__(self, model: str = "gemini-2.0-flash"):
        """Initialize the decision layer with LLM."""
        self.model = model
        self._llm = None
        
    def _get_llm(self):
        """Lazy load the LLM."""
        if self._llm is None:
            from langchain_google_genai import ChatGoogleGenerativeAI
            self._llm = ChatGoogleGenerativeAI(
                model=self.model,
                google_api_key=os.getenv("GEMINI_API_KEY")
            )
        return self._llm
    
    async def analyze_page_state(
        self,
        page_html: str,
        form_fields: List[Dict[str, Any]],
        user_profile: Dict[str, Any]
    ) -> Decision:
        """
        Analyze current page to decide next action.
        
        Checks:
        - Are all fields already filled?
        - Which fields need filling?
        - Should we skip this page?
        
        Returns:
            Decision on what to do next
        """
        llm = self._get_llm()
        
        # Build context about fields
        fields_info = []
        filled_count = 0
        empty_count = 0
        
        for field in form_fields:
            has_value = bool(field.get("value", "").strip())
            if has_value:
                filled_count += 1
            else:
                empty_count += 1
            fields_info.append({
                "label": field.get("label", field.get("name", "unknown")),
                "type": field.get("type", "text"),
                "has_value": has_value,
                "current_value": field.get("value", "")[:50] if has_value else ""
            })
        
        prompt = f"""Analyze this form page and decide what action to take.

FORM FIELDS ({len(form_fields)} total, {filled_count} filled, {empty_count} empty):
{json.dumps(fields_info, indent=2)}

USER PROFILE SECTIONS AVAILABLE:
{list(user_profile.keys())}

DECISION OPTIONS:
1. SKIP_PAGE - All fields are already filled, find navigation to next page
2. FILL_FIELD - Some fields need filling, continue with form filling
3. NAVIGATE_NEXT - Page seems complete, look for Next/Continue button

Respond with JSON:
{{
    "decision": "SKIP_PAGE" | "FILL_FIELD" | "NAVIGATE_NEXT",
    "reasoning": "why this decision",
    "fields_to_fill": ["field1", "field2"] if FILL_FIELD,
    "navigation_hint": "button text to look for" if SKIP_PAGE or NAVIGATE_NEXT
}}"""
        
        try:
            response = await llm.ainvoke(prompt)
            result = json.loads(response.content)
            
            decision_map = {
                "SKIP_PAGE": DecisionType.SKIP_PAGE,
                "FILL_FIELD": DecisionType.FILL_FIELD,
                "NAVIGATE_NEXT": DecisionType.NAVIGATE_NEXT
            }
            
            return Decision(
                decision_type=decision_map.get(result["decision"], DecisionType.FILL_FIELD),
                action=result.get("navigation_hint", ""),
                reasoning=result.get("reasoning", ""),
                confidence=0.9 if filled_count == len(form_fields) else 0.7
            )
        except Exception as e:
            logger.warning(f"Page analysis failed: {e}, defaulting to FILL_FIELD")
            return Decision(
                decision_type=DecisionType.FILL_FIELD,
                action="continue_filling",
                reasoning=f"Analysis failed: {e}"
            )

    async def get_fallback_value(
        self,
        field_label: str,
        field_type: str,
        user_profile: Dict[str, Any],
        page_context: str = ""
    ) -> Decision:
        """
        Generate a reasonable fallback value for an unknown field.

        Uses LLM to infer what value would be appropriate based on:
        - The field label and type
        - Available user profile data
        - Page context

        Args:
            field_label: The label of the field we can't match
            field_type: HTML input type (text, select, checkbox, etc.)
            user_profile: All available user data
            page_context: Any additional context about the page

        Returns:
            Decision with fallback value
        """
        llm = self._get_llm()

        # Flatten profile for context
        profile_flat = {}
        for section, data in user_profile.items():
            for k, v in data.items():
                profile_flat[f"{section}.{k}"] = v

        prompt = f"""Generate a reasonable value for this form field that we couldn't match.

FIELD TO FILL:
- Label: "{field_label}"
- Type: {field_type}
- Page context: {page_context or 'job application form'}

AVAILABLE USER DATA:
{json.dumps(profile_flat, indent=2)}

INSTRUCTIONS:
1. Analyze what this field is asking for
2. Find the most relevant data from the user profile
3. If no exact match, infer a reasonable value
4. For select/dropdown, suggest what option text to look for
5. For checkbox, respond "check" or "uncheck"

EXAMPLES:
- "Preferred Name" → use first_name from profile
- "Years of Experience" → calculate from work history or estimate
- "Are you authorized to work?" → typically "Yes" for job apps
- "Salary Expectation" → if not in profile, suggest "Negotiable" or a range
- "How did you hear about us?" → suggest "LinkedIn" or "Company Website"

Respond with JSON:
{{
    "value": "the value to fill",
    "source": "which profile field this came from, or 'inferred'",
    "confidence": 0.0-1.0,
    "reasoning": "why this value"
}}"""

        try:
            response = await llm.ainvoke(prompt)
            # Parse JSON from response
            content = response.content
            # Handle markdown code blocks
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            result = json.loads(content.strip())

            logger.info(
                f"Fallback value for '{field_label}': {result.get('value')} "
                f"(source: {result.get('source')}, confidence: {result.get('confidence')})"
            )

            return Decision(
                decision_type=DecisionType.FALLBACK_VALUE,
                action="fill_with_fallback",
                value=str(result.get("value", "")),
                confidence=float(result.get("confidence", 0.5)),
                reasoning=result.get("reasoning", "")
            )
        except Exception as e:
            logger.warning(f"Fallback generation failed for '{field_label}': {e}")
            # Return sensible defaults based on field type
            default_values = {
                "text": "",
                "email": user_profile.get("personal_details", {}).get("email", ""),
                "tel": user_profile.get("personal_details", {}).get("phone", ""),
                "number": "0",
                "select": "",
                "checkbox": "uncheck",
                "radio": ""
            }
            return Decision(
                decision_type=DecisionType.FALLBACK_VALUE,
                action="fill_with_default",
                value=default_values.get(field_type, ""),
                confidence=0.3,
                reasoning=f"Used default for type {field_type}"
            )

    async def find_navigation_option(
        self,
        page_elements: List[Dict[str, str]],
        current_situation: str,
        goal: str = "proceed to next page"
    ) -> Decision:
        """
        Find the best navigation option when stuck.

        Analyzes clickable elements to find the best way forward.

        Args:
            page_elements: List of clickable elements with text/aria-label
            current_situation: Description of why we're stuck
            goal: What we're trying to achieve

        Returns:
            Decision with navigation action
        """
        llm = self._get_llm()

        prompt = f"""Find the best navigation option on this page.

CURRENT SITUATION: {current_situation}
GOAL: {goal}

AVAILABLE CLICKABLE ELEMENTS:
{json.dumps(page_elements[:30], indent=2)}

INSTRUCTIONS:
1. Find button/link that helps achieve the goal
2. Prioritize: "Next" > "Continue" > "Save & Continue" > "Submit"
3. Avoid: "Cancel", "Back", "Clear", "Reset"
4. If multiple options, pick the most likely to progress

Respond with JSON:
{{
    "element_text": "exact text of element to click",
    "element_index": index in the list (if known),
    "action": "click" | "scroll_down" | "wait" | "no_action",
    "confidence": 0.0-1.0,
    "reasoning": "why this choice"
}}"""

        try:
            response = await llm.ainvoke(prompt)
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            result = json.loads(content.strip())

            return Decision(
                decision_type=DecisionType.NAVIGATE_NEXT,
                action=result.get("action", "click"),
                value=result.get("element_text", ""),
                confidence=float(result.get("confidence", 0.5)),
                reasoning=result.get("reasoning", "")
            )
        except Exception as e:
            logger.warning(f"Navigation analysis failed: {e}")
            # Default: look for common navigation buttons
            for elem in page_elements:
                text = elem.get("text", "").lower()
                if any(nav in text for nav in ["next", "continue", "proceed", "save"]):
                    return Decision(
                        decision_type=DecisionType.NAVIGATE_NEXT,
                        action="click",
                        value=elem.get("text", ""),
                        confidence=0.6,
                        reasoning="Found navigation keyword"
                    )
            return Decision(
                decision_type=DecisionType.ESCALATE,
                action="scroll_down",
                reasoning="No clear navigation found"
            )

    async def recover_from_error(
        self,
        error_message: str,
        last_action: str,
        page_state: str,
        retry_count: int = 0
    ) -> Decision:
        """
        Decide how to recover from an error.

        Args:
            error_message: The error that occurred
            last_action: What we were trying to do
            page_state: Current page description
            retry_count: How many times we've retried

        Returns:
            Decision on recovery action
        """
        llm = self._get_llm()

        prompt = f"""An error occurred during form filling. Decide how to recover.

ERROR: {error_message}
LAST ACTION: {last_action}
PAGE STATE: {page_state}
RETRY COUNT: {retry_count}

RECOVERY OPTIONS:
1. RETRY - Try the same action again
2. SKIP - Skip this field/action and continue
3. ALTERNATIVE - Try a different approach
4. REFRESH - Refresh the page and restart
5. ESCALATE - Cannot recover, need human help

Respond with JSON:
{{
    "recovery": "RETRY" | "SKIP" | "ALTERNATIVE" | "REFRESH" | "ESCALATE",
    "alternative_action": "if ALTERNATIVE, what to do instead",
    "reasoning": "why this recovery"
}}"""

        try:
            response = await llm.ainvoke(prompt)
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            result = json.loads(content.strip())

            recovery_map = {
                "RETRY": DecisionType.FILL_FIELD,
                "SKIP": DecisionType.NAVIGATE_NEXT,
                "ALTERNATIVE": DecisionType.RETRY_WITH_ALTERNATIVE,
                "REFRESH": DecisionType.RETRY_WITH_ALTERNATIVE,
                "ESCALATE": DecisionType.ESCALATE
            }

            return Decision(
                decision_type=recovery_map.get(result["recovery"], DecisionType.ESCALATE),
                action=result.get("alternative_action", result["recovery"].lower()),
                reasoning=result.get("reasoning", ""),
                confidence=0.7 if retry_count < 2 else 0.4
            )
        except Exception as e:
            logger.warning(f"Recovery analysis failed: {e}")
            if retry_count < 2:
                return Decision(
                    decision_type=DecisionType.RETRY_WITH_ALTERNATIVE,
                    action="skip_and_continue",
                    reasoning="Default: skip problematic field"
                )
            return Decision(
                decision_type=DecisionType.ESCALATE,
                action="stop",
                reasoning="Max retries exceeded"
            )

