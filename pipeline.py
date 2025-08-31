"""Pipeline: load raw parquet, clean, dedupe, normalize, write clean parquet"""

import argparse, os, logging, pandas as pd, pyarrow
from utils import setup_logging, clean_text
setup_logging()
logger = logging.getLogger(__name__)

def parse_count(s):
    if s is None:
        return 0
    s = str(s).strip()
    if s == '':
        return 0
    # support formats like 1.2K, 3M, 1,234
    s = s.replace(',', '')
    multipliers = {'K':1000, 'k':1000, 'M':1000000, 'm':1000000}
    m = s[-1] if s else ''
    try:
        if m in multipliers:
            return int(float(s[:-1]) * multipliers[m])
        return int(float(s))
    except:
        return 0

def pipeline(infile, outfile):
    if not os.path.exists(infile):
        raise FileNotFoundError(infile)
    df = pd.read_parquet(infile)
    logger.info('raw rows: %d', len(df))
    # drop duplicates by tweet id or (username + content + timestamp)
    if 'tweet_id' in df.columns:
        df = df.drop_duplicates(subset=['tweet_id'])
    else:
        df = df.drop_duplicates(subset=['username','content','timestamp'])
    # normalize text
    df['content'] = df['content'].fillna('').apply(clean_text)
    # parse counts
    df['likes'] = df['likes'].apply(parse_count)
    df['retweets'] = df['retweets'].apply(parse_count)
    df['replies'] = df['replies'].apply(parse_count)
    # ensure proper types
    df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
    os.makedirs(os.path.dirname(outfile), exist_ok=True)
    df.to_parquet(outfile, index=False)
    logger.info('clean rows: %d saved to %s', len(df), outfile)

def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--infile', required=True)
    p.add_argument('--out', required=True)
    return p.parse_args()

if __name__ == '__main__':
    args = parse_args()
    pipeline(args.infile, args.out)
