# main.py
import asyncio
import os
import argparse
import logging
import subprocess
import sys
from playwright.async_api import async_playwright
from utils import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

AUTH_FILE = "auth.json"

async def ensure_login():
    """Check if auth.json exists, otherwise ask user to login once."""
    if os.path.exists(AUTH_FILE):
        logger.info("✅ Using existing login session (auth.json)")
        return

    logger.info("🔑 No login session found, opening browser for manual login...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()
        await page.goto("https://x.com/login")
        print("👉 Please log in manually in the opened browser window, then press ENTER here...")
        input()  # wait for user confirmation
        await context.storage_state(path=AUTH_FILE)
        await browser.close()
        logger.info("✅ Login session saved to auth.json")

def run_step(cmd: list[str], description: str):
    """Run a subprocess step with the same Python interpreter."""
    logger.info(f"▶ {description} ...")
    result = subprocess.run([sys.executable] + cmd)  # ensure venv Python is used
    if result.returncode != 0:
        raise RuntimeError(f"❌ {description} failed")
    logger.info(f"✅ {description} completed")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hashtags", type=str, default="#nifty50 #sensex #intraday #banknifty")
    parser.add_argument("--min_tweets", type=int, default=10)
    parser.add_argument("--data_dir", type=str, default="data")
    args = parser.parse_args()

    raw_path = os.path.join(args.data_dir, "raw_tweets.parquet")
    clean_path = os.path.join(args.data_dir, "clean_tweets.parquet")
    signals_path = os.path.join(args.data_dir, "signals.parquet")

    os.makedirs(args.data_dir, exist_ok=True)

    # Step 1: Ensure login
    asyncio.run(ensure_login())

    # Step 2: Scraper
    run_step(
        ["scraper.py",
         "--hashtags", args.hashtags,
         "--min_tweets", str(args.min_tweets),
         "--out", raw_path],
        "Scraping tweets"
    )

    # Step 3: Pipeline
    run_step(
        ["pipeline.py",
         "--infile", raw_path,
         "--out", clean_path],
        "Cleaning & deduplication"
    )

    # Step 4: Analysis
    run_step(
        ["analysis.py",
         "--infile", clean_path,
         "--out", signals_path],
        "Analysis & signal generation"
    )

    logger.info("🎉 All steps completed successfully!")
    logger.info(f"Raw tweets: {raw_path}")
    logger.info(f"Clean tweets: {clean_path}")
    logger.info(f"Signals: {signals_path}")

if __name__ == "__main__":
    main()
