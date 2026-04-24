"""
Playwright form runner: executes the generated fill_form() script against
the real job application URL using the data assembled by the orchestrator.
"""
from __future__ import annotations
import asyncio
import importlib.util
import os
import tempfile
import traceback
from datetime import datetime, timezone
from pathlib import Path

from playwright.async_api import async_playwright, Page

SCREENSHOTS_DIR = Path(__file__).parent.parent / "screenshots"
SCREENSHOTS_DIR.mkdir(exist_ok=True)


async def _execute(
    script_code: str,
    filled_data: dict,
    job_url: str,
    headless: bool = True,
) -> dict:
    """
    Core async execution:
    1. Write script_code to a temp module
    2. Import and call fill_form(page, data)
    3. Capture screenshot
    """
    screenshot_path: str | None = None
    error: str | None = None
    filled_fields: dict = {}

    # Write script to a temp file so we can import it
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, prefix="fill_script_"
    ) as tmp:
        tmp.write(script_code)
        tmp_path = tmp.name

    try:
        # Dynamically import the generated fill_form function
        spec = importlib.util.spec_from_file_location("fill_script", tmp_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        if not hasattr(module, "fill_form"):
            raise AttributeError("Generated script is missing the fill_form() function.")

        fill_form = module.fill_form

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=headless)
            context = await browser.new_context(
                viewport={"width": 1280, "height": 900},
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
            )
            page: Page = await context.new_page()

            # Navigate to the job application URL
            await page.goto(job_url, wait_until="networkidle", timeout=30_000)

            # Run the generated fill function
            await fill_form(page, filled_data)

            # Take a screenshot after filling
            ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            screenshot_filename = f"fill_{ts}.png"
            screenshot_path = str(SCREENSHOTS_DIR / screenshot_filename)
            await page.screenshot(path=screenshot_path, full_page=True)

            filled_fields = filled_data
            await browser.close()

    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}"
    finally:
        os.unlink(tmp_path)

    return {
        "success": error is None,
        "screenshot_path": screenshot_path,
        "filled_fields": filled_fields,
        "error": error,
    }


def run(
    script_code: str,
    filled_data: dict,
    job_url: str,
    headless: bool = True,
) -> dict:
    """Synchronous wrapper around the async executor."""
    return asyncio.run(_execute(script_code, filled_data, job_url, headless))
