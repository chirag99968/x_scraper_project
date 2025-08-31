# save_login.py
import asyncio
from playwright.async_api import async_playwright

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()
        await page.goto("https://x.com/login")
        print("👉 Please login manually in the opened browser window...")
        # Give you 90 seconds to log in manually
        await page.wait_for_timeout(90000)
        # Save cookies + storage to auth.json
        await context.storage_state(path="auth.json")
        await browser.close()
        print("✅ Login session saved to auth.json")

asyncio.run(run())
