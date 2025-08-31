"""Simple analysis: TF-IDF vectorization and signal building.

- Reads clean parquet
- Produces TF-IDF vectors (sparse) and simple sentiment-like signal via keyword heuristics
- Saves aggregated signals as parquet
"""

import argparse, os, logging
from utils import setup_logging
setup_logging()
logger = logging.getLogger(__name__)
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np

def build_signals(infile, outfile):
    if not os.path.exists(infile):
        raise FileNotFoundError(infile)
    df = pd.read_parquet(infile)
    logger.info('loaded %d rows', len(df))
    texts = df['content'].fillna('').astype(str).tolist()
    # light-weight preprocessing inside vectorizer
    vectorizer = TfidfVectorizer(max_features=4096, ngram_range=(1,2), stop_words='english')
    X = vectorizer.fit_transform(texts)
    logger.info('tfidf shape %s', X.shape)
    # build a simple composite signal: sum of top-k tfidf scores for selected market keywords
    keywords = ['buy','sell','long','short','target','resistance','support','call','put','breakout']
    kw_idx = [i for i,k in enumerate(vectorizer.get_feature_names_out()) if any(k.lower().startswith(kk) for kk in keywords)]
    # fallback: compute row sums as proxy signal
    signals = np.asarray(X.sum(axis=1)).ravel()
    df_signals = pd.DataFrame({
        'tweet_id': df['tweet_id'],
        'timestamp': df['timestamp'],
        'signal_raw': signals,
        'likes': df.get('likes', 0),
        'retweets': df.get('retweets', 0),
        'replies': df.get('replies', 0)
    })
    # aggregate by minute
    df_signals['ts_min'] = pd.to_datetime(df_signals['timestamp']).dt.floor('T')
    agg = df_signals.groupby('ts_min').agg({
        'signal_raw':'mean',
        'tweet_id':'count',
        'likes':'sum'
    }).rename(columns={'tweet_id':'count'}).reset_index()
    os.makedirs(os.path.dirname(outfile), exist_ok=True)
    agg.to_parquet(outfile, index=False)
    logger.info('signals saved to %s', outfile)

def parse_args():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--infile', required=True)
    p.add_argument('--out', required=True)
    return p.parse_args()

if __name__ == '__main__':
    args = parse_args()
    build_signals(args.infile, args.out)
