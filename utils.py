import asyncio, random, time, logging, re
from datetime import datetime
logger = logging.getLogger(__name__)

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(message)s'
    )

async def backoff_sleep(attempt, base=1.0, cap=60.0):
    delay = min(cap, base * (2 ** attempt) + random.random())
    logger.info(f"backoff sleeping for {delay:.2f}s (attempt {attempt})")
    await asyncio.sleep(delay)

def extract_tweet_id_from_url(url: str):
    # typical status URL: /username/status/1234567890123456789
    m = re.search(r'/status/(\d+)', url)
    return m.group(1) if m else None

def clean_text(s: str):
    if s is None:
        return ''
    # normalize spaces, remove non-printable
    return ' '.join(s.split())
