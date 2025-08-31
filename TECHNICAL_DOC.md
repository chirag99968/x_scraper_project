# Technical Documentation

## Architecture
1. **Scraper** (Playwright async) → fetch tweets
2. **Pipeline** (pandas) → clean, deduplicate
3. **Analysis** (scikit-learn) → TF–IDF signals

## Data
- Uses **pandas DataFrames**
- Saves in **Parquet (PyArrow)**

## Reliability
- Central logging
- Retry/backoff for loads
- Session stored in `auth.json`

## Scalability
- Configurable hashtags
- Parquet supports larger datasets
- Extendable to cron/Docker

## Market context
- Focus on Indian market hashtags (#nifty50, #sensex, etc.)
- Simple keyword-based signal generation

## Future work
- FinBERT sentiment
- Streaming mode
- Proxy rotation for scraping
