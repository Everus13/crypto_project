import requests
import pandas as pd
import sqlite3
import time
from datetime import datetime
from config import DB_PATH, api_key
from tqdm import tqdm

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

def parse_ccdata_historical(max_requests=3):
    if not api_key:
        print("Внимание: API-ключ CryptoCompare не задан в переменной окружения CRYPTOCOMPARE_API_KEY или файле .env.")

    existing_urls = get_existing_urls(DB_PATH)
    new_data = []

    # Переменная для хранения времени самой старой новости (для пагинации)
    last_timestamp = None

    # Авторизация по ключу передается в заголовках
    headers = {
        "authorization": f"Apikey {api_key}"
    }

    for i in range(max_requests):
        print(f"Отправка запроса {i + 1}/{max_requests}...")
        # categories=BTC фильтрует новости на стороне сервера
        url = "https://min-api.cryptocompare.com/data/v2/news/?lang=EN&categories=BTC"
        if last_timestamp:
            url += f"&lTs={last_timestamp}"

        try:
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                data = response.json()

                # Ловим внутренние ограничения API
                if data.get('Response') == 'Error':
                    print(f"невезуха с api: {data.get('Message')}")
                    break

                posts = data.get('Data', [])

                if not posts:
                    print("API вернул пустой список. История закончилась.")
                    break

                for post in posts:
                    post_url = post.get('url')

                    if post_url not in existing_urls:
                        title = post.get('title', '')
                        body = post.get('body', '')

                        # ФОРМИРУЕМ ИДЕАЛЬНЫЙ ТЕКСТ ДЛЯ МОДЕЛИ
                        text_for_model = f"{title}. {body}"

                        new_data.append({
                            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                            'published_at': datetime.fromtimestamp(post.get('published_on', 0)).strftime(
                                '%Y-%m-%d %H:%M:%S'),
                            'title': title,
                            'text': text_for_model,  # ДЛЯ CRYPTOBERT
                            'url': post_url,
                            'source': post.get('source_info', {}).get('name', 'CCData')
                        })

                # Берем время публикации самой последней (старой) новости из списка для пагинации
                last_timestamp = posts[-1].get('published_on')

                # Защита от бана: 1 секунда паузы между запросами
                time.sleep(1)

            else:
                print(f"Случилась невезуха: Ошибка HTTP {response.status_code}")
                break

        except Exception as e:
            print(f"Ошибка при подключении: {e}")
            break

    # Сохраняем в базу данных
    if new_data:
        df_new = pd.DataFrame(new_data)
        conn = sqlite3.connect(DB_PATH)
        df_new.to_sql('news', conn, if_exists='append', index=False)
        conn.close()
        print(f"\nУспешно сохранено в базу: {len(new_data)} новостей.")
    else:
        print("\nНовых новостей не найдено (вероятно, они уже есть в базе).")


if __name__ == '__main__':
    parse_ccdata_historical()