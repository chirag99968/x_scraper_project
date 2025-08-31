#!/usr/bin/env bash
set -e
echo "Activating virtualenv is recommended. Make sure Playwright browsers are installed: playwright install"
python scraper.py --hashtags "#nifty50 #sensex #intraday #banknifty" --min_tweets 2000 --out ./data/raw_tweets.parquet
python pipeline.py --infile ./data/raw_tweets.parquet --out ./data/clean_tweets.parquet
python analysis.py --infile ./data/clean_tweets.parquet --out ./data/signals.parquet
echo "Done. Output in ./data/"
