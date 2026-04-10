import feedparser
import sqlite3
import pandas as pd
import time
from newspaper import Article, Config
from tqdm import tqdm
from datetime import datetime ,timedelta
from config import DB_PATH, RSS_URLS, TARGET_KEYWORDS, headers, browser, contries, gnews_target
import requests
import cloudscraper
import gnews

def get_access(url):
    scraper = cloudscraper.create_scraper(browser=browser)
    try:
        response = scraper.get(url, timeout=15)
        if response.status_code == 200:
            return feedparser.parse(response.content)
        else:
            print(f"случилась невезуха {response.status_code}")
            return None
    except Exception as e:
        return None


def get_existing_urls(db_path):
    """Получает список URL, которые уже есть в базе, чтобы не парсить их снова."""
    try:
        conn = sqlite3.connect(db_path)
        # Читаем только колонку url из таблицы news
        df = pd.read_sql("SELECT url FROM news", conn)
        conn.close()
        return set(df['url'].tolist())
    except Exception:
        # Если таблицы еще нет (первый запуск), возвращаем пустое множество
        return set()


#def get_google_news():
    #google_news=gnews.GNews(language='en',period='7d')
    #google_news.max_results = 5

    #all_news=[]

    #for country in contries:
        #google_news.country=country
        #news_items=google_news.get_news('Bitcoin')
        #all_news.extend(news_items)

    #df = pd.DataFrame(all_news)
    #return df

def parse_bitcoin_news():
    #Основная функция сбора новостей
    existing_urls = get_existing_urls(DB_PATH)
    new_data = []

    #df_google = get_google_news()
    #links_from_gnews=set(df_google['url'].tolist())

    for url in RSS_URLS:
        print(f"--- чек ленты: {url} ---")
        feed = get_access(url)

        # Фильтруем записи: только те, что про Биткоин и которых нет в базе
        relevant_entries = []
        try:
            for entry in feed.entries:
                title_l = entry.title.lower()
                is_bitcoin = any(key in title_l for key in TARGET_KEYWORDS)
                is_new = entry.link not in existing_urls

                if is_bitcoin and is_new:
                    relevant_entries.append(entry)

            print(f"Найдено новых релевантных новостей: {len(relevant_entries)}")
        except Exception as e:
            continue

        #links=links_from_gnews | set(relevant_entries)
        #all_links=links-existing_urls

        config=Config()
        config.request_timeout = 20
        config.browser_user_agent =  'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:78.0) Gecko/20100101 Firefox/78.0'
        config.fetch_images = False

        # Проходим по каждой отфильтрованной новости
        for entry in tqdm(relevant_entries, desc="Парсинг текстов"):
            try:
                # 1. Извлекаем текст статьи
                article = Article(entry.link, config=config)
                article.download()
                article.parse()

                # 2. Формируем запись
                new_data.append({
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'published_at': entry.get('published', 'N/A'),
                    'title': entry.title,
                    'text': article.text,
                    'url': entry.link,
                    'source': url
                })

                # Пауза, чтобы не забанили
                time.sleep(5)

            except Exception as e:
                print(f"\nОшибка при парсинге {entry.link}: {e}")

    # Сохраняем результат в базу данных
    if new_data:
        df_new = pd.DataFrame(new_data)
        conn = sqlite3.connect(DB_PATH)
        # append добавит новые строки в конец существующей таблицы
        df_new.to_sql('news', conn, if_exists='append', index=False)
        conn.close()
        print(f"\nУспешно сохранено в базу: {len(new_data)} новостей.")
    else:
        print("\nНовых новостей про Биткоин не найдено.")

if __name__== '__main__':
    parse_bitcoin_news()