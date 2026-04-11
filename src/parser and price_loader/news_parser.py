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


def get_google_news():
    google_news=gnews.GNews(language='en',period='7d')
    google_news.max_results = 5

    all_news=[]

    for country in tqdm(contries, desc="Запросы к GNews по странам"):
        google_news.country=country
        try:
            news_items=google_news.get_news(gnews_target)
            if news_items:
                all_news.extend(news_items)
        except Exception as e:
            print(f'случилась невезуха {e}')

    unique_gnews = {item['url']: item for item in all_news}.values()
    return list(unique_gnews)

def parse_bitcoin_news():
    #Основная функция сбора новостей
    existing_urls = get_existing_urls(DB_PATH)
    new_data = []
    combined_entries = []

    gnews_items = get_google_news()
    for item in gnews_items:
        url = item.get('url')

        if url not in existing_urls:
            combined_entries.append({
                'url': url,
                'title': item.get('title'),
                'published_at': item.get('published date', 'N/A'),
                'source': item.get('publisher', {}).get('title', 'Google News')
            })

    for url in RSS_URLS:
        print(f"--- чек ленты: {url} ---")
        feed = get_access(url)

        # Фильтруем записи: только те, что про Биткоин и которых нет в базе
        try:
            for entry in feed.entries:
                title_l = entry.title.lower()
                is_bitcoin = any(key in title_l for key in TARGET_KEYWORDS)

                if is_bitcoin and entry.link not in existing_urls:
                    combined_entries.append({
                        'url': entry.link,
                        'title': entry.title,
                        'published_at': entry.get('published', 'N/A'),
                        'source': url
                    })
        except Exception as e:
            continue

        print(f"Найдено новых релевантных новостей: {len(combined_entries)}")

        #links=links_from_gnews | set(relevant_entries)
        #all_links=links-existing_urls

        #config=Config()
        #config.request_timeout = 20
        #config.browser_user_agent =  'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:78.0) Gecko/20100101 Firefox/78.0'
        #config.fetch_images = False
        scraper = cloudscraper.create_scraper(browser=browser)

        # Проходим по каждой отфильтрованной новости
        for entry in tqdm(combined_entries, desc="Парсинг текстов"):
            try:
                response = scraper.get(entry['url'], timeout=20)

                if response.status_code != 200:
                    print(f'случилась невезуха с доступом, ошибка {response.status_code}')
                    continue
                # 1. Извлекаем текст статьи
                article = Article(entry['url'], timeout=15)
                article.set_html(response.text)
                article.parse()

                if not article.text.strip():
                    continue

                # 2. Формируем запись
                new_data.append({
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'published_at': entry['published_at'],
                    'title': entry['title'],
                    'text': article.text,
                    'url': entry['url'],
                    'source': entry['source'],
                })

                # Пауза, чтобы не забанили
                time.sleep(5)

            except Exception as e:
                print(f"\nОшибка при парсинге {entry['url']}: {e}")
                pass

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