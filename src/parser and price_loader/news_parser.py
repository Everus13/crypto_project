import feedparser
import sqlite3
import pandas as pd
import time
from newspaper import Article
from tqdm import tqdm
from datetime import datetime
from config import DB_PATH, RSS_URLS, TARGET_KEYWORDS, headers
import requests

def get_access(url):
    try:
        response = requests.get(url, headers=headers, timeout=10)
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


def parse_bitcoin_news():
    #Основная функция сбора новостей
    existing_urls = get_existing_urls(DB_PATH)
    new_data = []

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
        # Проходим по каждой отфильтрованной новости
        for entry in tqdm(relevant_entries, desc="Парсинг текстов"):
            try:
                # 1. Извлекаем текст статьи
                article = Article(entry.link)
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