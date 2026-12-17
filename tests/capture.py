from pathlib import Path
from playwright.sync_api import sync_playwright

Path("evidence").mkdir(exist_ok=True)
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(args=["--no-sandbox"])
    context = browser.new_context(viewport={"width": 1600, "height": 1500},
                                  record_video_dir="evidence")
    page = context.new_page()
    page.goto("http://localhost:14305/d/medipulse/monitor")
    page.get_by_text("SIM-01", exact=True).first.wait_for()
    page.wait_for_timeout(15000)
    if page.get_by_text("No data", exact=True).count() > 2:
        raise AssertionError("Several dashboard panels have no data")
    page.screenshot(path="evidence/dashboard.png", full_page=True)
    context.close()
    browser.close()
