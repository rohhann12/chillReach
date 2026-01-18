# Form Filler Agent Guards & Fixes

This document describes all the safeguards, fixes, and rules implemented to make the LLM form-filling agent more reliable and robust.

## Rate Limiting Guards

### 5-Second Step Delay
- **Problem**: Gemini API returns 429 (RESOURCE_EXHAUSTED) when too many requests are made
- **Solution**: Added `register_new_step_callback` that waits 5 seconds between each step
- **Location**: `integrated_form_filler.py` - `step_delay_callback` function

## Dropdown Selection Guards

### JavaScript-Based Selection (CRITICAL FIX)
- **Problem**: Element indices become stale between opening dropdown and clicking option
- **Error**: `Failed to click element: Element with given id not found`
- **Solution**: Use JavaScript to select dropdown options instead of element index clicks
  ```javascript
  // For selecting "No":
  [...document.querySelectorAll('[role=option]')].find(el => el.textContent.includes('No')).click()

  // For selecting "Yes":
  [...document.querySelectorAll('[role=option]')].find(el => el.textContent.includes('Yes')).click()
  ```

### Extended Wait Times
- **Problem**: Dropdowns not registering selections because options weren't fully loaded
- **Solution**:
  - Wait **5 seconds** after clicking dropdown to open (was 2 seconds)
  - Wait **2 seconds** after selecting an option (was 1 second)
  - Verify selection before moving to next field

### One Dropdown At A Time
- **Problem**: Trying to fill multiple dropdowns in one step caused failures
- **Solution**: Handle ONE dropdown at a time with full wait sequence

### Max Retry Guard
- **Problem**: Agent would loop indefinitely on stubborn dropdowns
- **Solution**: Skip dropdown after 3 failed attempts and move on

### Degree Equivalence (CRITICAL)
- **Problem**: Agent kept trying to find "Bachelor of Technology" which doesn't exist in Workday
- **Solution**:
  - "Bachelor of Technology" = "Bachelor of Engineering" (they are equivalent)
  - If dropdown shows "Bachelor of Engineering" → ACCEPT IT, it is correct
  - NEVER spend more than 1 step on the Degree dropdown
  - After ANY selection → MOVE TO NEXT FIELD immediately

## Anti-Loop Guards

### Same Action Prevention
- Never repeat the same action twice in a row
- Track actions in memory to detect repetition
- If same dropdown tried 3 times → SKIP and proceed

### Field Already Filled Check
- Check if field has value before typing
- Use `clear=True` to replace existing text
- Skip fields that are already correctly filled

### Page Progress Guard
- If Save/Continue clicked 3 times with no page change → try scrolling/other buttons
- After 5 consecutive failures on same page → force click any Next/Continue button
- Progress is more important than perfection

### Max Actions Per Step
- Limit to 4 actions per step maximum
- Prevents runaway loops within a single step

## Data Quality Guards

### Profile Data Validation
- Use exact profile data: city="Patiala", postal_code="147004"
- Phone number: 9711631793 (NO country code +91)
- Never use "random" placeholder data

### Fallback Values
- For non-critical fields: pick any option and move on
- "How did you hear about us?" → "Company Website" or first option
- "Referral source" → "Online Job Board"
- Marketing/survey questions → Pick first option

## Questionnaire Page Handling

### User Persona Based Answers
For Rohan Sharma (Indian student at Thapar University):
- "Have you worked for government?" → "No"
- "Are you a US citizen?" → "No"
- "Do you need visa sponsorship?" → "Yes"
- "Are you legally authorized to work (USA)?" → "No"
- "Non-compete agreements?" → "No"
- "Willing to relocate?" → "Yes"
- "Criminal record?" → "No"
- "Previously worked for this company?" → "No"
- "Use Workday system?" → "No"
- "Related to Workday employee?" → "No"
- "Export control countries?" → "No"

### Take Your Time Principle
- DO NOT RUSH on questionnaire pages
- Accuracy matters more than speed
- Full wait times between each dropdown

## Error Handling

### Validation Error Recovery
- Check for red text/error banners after Save/Continue
- Call `handle_validation_errors()` to get fix instructions
- Fix errors and retry up to 3 times

### Element Not Found Recovery
- If element index invalid → page may have changed
- Refresh browser state and retry
- Skip after 2-3 attempts

## Date Field Handling

### Direct Input (No Calendar Picker)
- **Problem**: Calendar picker is unreliable across different UIs
- **Solution**: Type directly into MM/YYYY text fields
- Format: "08" for month, "2025" for year

## Phone Number Rules

- Use ONLY digits: 9711631793
- NO country code prefix (+91)
- If separate country code field exists → select India
- Leave extension field empty

## Summary of Wait Times

| Action | Wait Time |
|--------|-----------|
| After opening dropdown | 5 seconds |
| After selecting option | 2 seconds |
| Between agent steps | 5 seconds |
| After page navigation | 2 seconds |

## Summary of Retry Limits

| Situation | Max Retries | Action After |
|-----------|-------------|--------------|
| Same dropdown | 3 | Skip to next field |
| Same error | 3 | Accept and move on |
| Same page stuck | 5 | Force click Next/Continue |
| Validation error | 3 | Move to next section |

