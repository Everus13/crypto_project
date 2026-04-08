model_name="ProsusAI/finbert"
for_pipeline="sentiment-analysis"
batch_size=16

random_state=42

ticker = "BTC-USD"
timeframe = "3h"

DB_PATH = 'C:/Users/111/PycharmProjects/crypto_project/data/database/crypto_project.db'
RSS_URLS = [
    "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "https://decrypt.co/feed",
    "https://www.newsbtc.com/feed/",
    "https://bitcoinmagazine.com/.rss/full/"
]
TARGET_KEYWORDS = ['bitcoin', 'btc', 'биткоин', 'satoshi']

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}
browser={
            'browser': 'chrome',
            'platform': 'windows',
            'desktop': True
        }