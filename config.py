model_name="ElKulako/cryptobert"
for_pipeline="sentiment-analysis"
batch_size=16

random_state=42

ticker = "BTC-USD"
interval = "1h"

DB_PATH = 'C:/Users/111/PycharmProjects/crypto_project/data/database/crypto_project.db'
cryptobert_csv_path='C:/Users/111/PycharmProjects/crypto_project/data/after cryptobert csv/news_after_cryptobert.csv'
csv_after_finbert_path_2='C:/Users/111/PycharmProjects/crypto_project/data/after finbert csv/news_after_finbert_2.csv'
final_csv_path='C:/Users/111/PycharmProjects/crypto_project/data/for catboost csv/for_catboost.csv'
final_csv_path_2='C:/Users/111/PycharmProjects/crypto_project/data/for catboost csv/for_catboost_2.csv'


RSS_URLS = [
    "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "https://bitcoinmagazine.com/.rss/full/",
    "https://cryptodaily.co.uk/feed/",
    "https://cryptobriefing.com/feed/",
    "https://news.bitcoin.com/feed/",
    "https://beincrypto.com/feed/"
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

label_name='label'
score_name='score'

contries=['US','United Kingdom']
gnews_target='intitle:bitcoin OR intitle:btc OR intitle:BTC OR intitle:Bitcoin'

api_key="ec30d82e5f59d8328e1fb6c45823d4dab0b9b9a4d2e214136fdfa316d32699c1"

noise_threshold=0.7

features = [
    'score_bullish', 'score_bearish', 'score_neutral',
    'current_price', 'volume_surge_ratio', 'trend_before_4h',
    'rsi', 'atr_pct'
]
target='target_class'