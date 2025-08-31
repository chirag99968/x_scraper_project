"""Playwright-based scraper for X (twitter.com -> x.com)

Notes:
- Uses Playwright to open search pages for hashtags and scroll to load more tweets.
- Extracts tweets from article[role='article'] nodes.
- This is a best-effort implementation; X's markup changes frequently. Tweak selectors as needed.
"""

import asyncio, argparse, os, re, json, logging
from datetime import datetime, timedelta
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError
import pandas as pd
from utils import setup_logging, backoff_sleep, extract_tweet_id_from_url, clean_text
from tqdm.asyncio import tqdm as async_tqdm
import random
from urllib.parse import quote_plus
import os

setup_logging()
logger = logging.getLogger(__name__)

async def scroll_and_collect(page, max_scrolls, target_count):
    tweets = []
    seen_ids = set()
    last_height = None
    scroll_attempt = 0
    for i in range(max_scrolls):
        # collect articles
        articles = await page.query_selector_all("article[role='article']")
        for art in articles:
            try:
                # extract tweet url (link to status)
                link_el = await art.query_selector('a[href*="/status/"]')
                if not link_el:
                    continue
                href = await link_el.get_attribute('href')
                tweet_id = extract_tweet_id_from_url(href) or href
                if tweet_id in seen_ids:
                    continue
                seen_ids.add(tweet_id)

                # username
                user_el = await art.query_selector('div[dir="auto"] a[href^="/"]')
                username = await user_el.get_attribute('href') if user_el else None
                if username and username.startswith('/'):
                    username = username[1:].split('?')[0]

                # content - many tweets keep text in div[lang]
                content_el = await art.query_selector('div[lang]')
                content = await (content_el.inner_text() if content_el else '')
                content = clean_text(content)

                # time
                time_el = await art.query_selector('time')
                timestamp = await time_el.get_attribute('datetime') if time_el else None

                # engagement - search for numeric labels
                engagement = {'replies': None, 'retweets': None, 'likes': None}
                # look for spans with aria-label like "Like" or title
                spans = await art.query_selector_all('div[role="group"] span')
                for sp in spans:
                    txt = await sp.inner_text()
                    # numbers may be short like 1.2K, convert later
                    if 'Like' in txt or 'Likes' in txt:
                        engagement['likes'] = txt
                    elif 'Retweet' in txt or 'Retweets' in txt:
                        engagement['retweets'] = txt
                    elif 'Reply' in txt or 'Replies' in txt:
                        engagement['replies'] = txt

                # fallback: try to parse numeric presence in text of spans
                if not any(engagement.values()):
                    for sp in spans:
                        txt = await sp.inner_text()
                        if re.match(r'^[0-9,\.KkMm]+$', txt.strip()):
                            # heuristics: assign based on order if unknown
                            if engagement['replies'] is None:
                                engagement['replies'] = txt

                hashtags = re.findall(r'#\w+', content)
                mentions = re.findall(r'@\w+', content)

                tweets.append({
                    'tweet_id': tweet_id,
                    'url': href,
                    'username': username,
                    'timestamp': timestamp,
                    'content': content,
                    'likes': engagement['likes'],
                    'retweets': engagement['retweets'],
                    'replies': engagement['replies'],
                    'hashtags': hashtags,
                    'mentions': mentions
                })
            except Exception as e:
                logger.debug('article parse err: %s', e)

        # stop if enough
        if len(seen_ids) >= target_count:
            logger.info(f"collected {len(seen_ids)} tweets, stopping scroll")
            break

        # scroll
        try:
            await page.evaluate('window.scrollBy(0, document.body.scrollHeight)')
        except Exception:
            pass
        await asyncio.sleep(1 + random.random()*1.5)

    return tweets

async def scrape_hashtag(browser, hashtag, max_scrolls, min_tweets, headless, user_agent):
    logger.info(f"Scraping {hashtag}")
   

    storage = "auth.json" if os.path.exists("auth.json") else None
    context = await browser.new_context(
        user_agent=user_agent,
        java_script_enabled=True,
        storage_state=storage
    )

    page = await context.new_page()
    # compute time window - last 24 hours: since:YYYY-MM-DD until:YYYY-MM-DD
    today = datetime.utcnow()
    since = (today - timedelta(days=1)).strftime('%Y-%m-%d')
    until = today.strftime('%Y-%m-%d')
    q = quote_plus(f"{hashtag} since:{since} until:{until}")
    url = f"https://x.com/search?q={q}&f=live"
    logger.info('opening %s', url)
    await page.goto(url, timeout=60000)
    await asyncio.sleep(2 + random.random()*2)

    tweets = await scroll_and_collect(page, max_scrolls=max_scrolls, target_count=min_tweets)
    await context.close()
    return tweets

async def main_async(hashtags, min_tweets, max_scrolls, headless, concurrency, user_agent, outpath):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless, args=['--no-sandbox'])
        tasks = []
        per_tag = max(50, min_tweets // max(1, len(hashtags)))
        sem = asyncio.Semaphore(concurrency)
        results = []

        async def worker(tag):
            async with sem:
                for attempt in range(5):
                    try:
                        res = await scrape_hashtag(browser, tag, max_scrolls, min_tweets, headless, user_agent)
                        return res
                    except Exception as e:
                        logger.warning('error scraping %s: %s', tag, e)
                        await backoff_sleep(attempt)
                return []

        for tag in hashtags:
            tasks.append(asyncio.create_task(worker(tag)))

        for t in async_tqdm(tasks):
            res = await t
            results.extend(res)

        # Save to parquet via pandas
        import pandas as pd
        df = pd.DataFrame(results)
        os.makedirs(os.path.dirname(outpath), exist_ok=True)
        df.to_parquet(outpath, index=False)
        logger.info('saved %d rows to %s', len(df), outpath)
        await browser.close()

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('--hashtags', type=str, default='#nifty50 #sensex', help='space separated hashtags')
    parser.add_argument('--min_tweets', type=int, default=2000)
    parser.add_argument('--max_scrolls', type=int, default=800)
    parser.add_argument('--out', dest='outpath', type=str, default='./data/raw_tweets.parquet')
    parser.add_argument('--headless', action='store_true')
    parser.add_argument('--concurrency', type=int, default=2)
    return parser.parse_args()

def main():
    args = parse_args()
    hashtags = args.hashtags.split()
    asyncio.run(main_async(hashtags=hashtags, min_tweets=args.min_tweets, max_scrolls=args.max_scrolls, headless=args.headless, concurrency=args.concurrency, user_agent='PlaywrightCrawler/1.0', outpath=args.outpath))

if __name__ == '__main__':
    main()
