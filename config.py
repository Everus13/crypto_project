import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Автоматическая загрузка локального файла .env при наличии
env_path = os.path.join(BASE_DIR, '.env')
if os.path.exists(env_path):
    with open(env_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                os.environ.setdefault(k.strip(), v.strip(' "\''))

model_name="ElKulako/cryptobert"
for_pipeline="sentiment-analysis"
batch_size=16

random_state=42

ticker = "BTC-USD"
interval = "1h"

DB_PATH = os.path.join(BASE_DIR, 'data', 'database', 'crypto_project.db')
cryptobert_csv_path = os.path.join(BASE_DIR, 'data', 'after cryptobert csv', 'news_after_cryptobert.csv')
csv_after_finbert_path_2 = os.path.join(BASE_DIR, 'data', 'after finbert csv', 'news_after_finbert_2.csv')
final_csv_path = os.path.join(BASE_DIR, 'data', 'for catboost csv', 'for_catboost.csv')
final_csv_path_2 = os.path.join(BASE_DIR, 'data', 'for catboost csv', 'for_catboost_2.csv')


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

# Чтение API-ключа из переменной окружения CRYPTOCOMPARE_API_KEY
api_key = os.getenv("CRYPTOCOMPARE_API_KEY", "")

noise_threshold=0.7

features = [
    'score_bullish', 'score_bearish', 'score_neutral',
    'current_price', 'volume_surge_ratio', 'trend_before_4h',
    'rsi', 'atr_pct'
]
target='target_class'