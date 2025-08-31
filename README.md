# X (Twitter) Scraper & Analysis

A complete pipeline to **scrape tweets from X (formerly Twitter)** about Indian stock market hashtags, clean and deduplicate the data, and generate **buy/sell sentiment signals** using TF–IDF analysis.  

---

## 📂 What this repo contains
- **scraper.py** — Playwright-based scraper
- **pipeline.py** — Cleans, normalizes, deduplicates
- **analysis.py** — TF–IDF and signal generation
- **utils.py** — Helpers (logging, retries)
- **main.py** — Entry point (login → scrape → pipeline → analysis)
- **requirements.txt**, **README.md**, **TECHNICAL_DOC.md**, **.gitignore**
- **data/** — Sample Parquet outputs

---

## 🚀 Quick start

```bash
python -m venv venv
source venv/bin/activate   # or .\venv\Scripts\activate on Windows
pip install -r requirements.txt
python -m playwright install

python main.py --hashtags "#nifty50 #sensex" --min_tweets 100
```

Outputs are saved to `data/` folder.
