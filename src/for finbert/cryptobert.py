import sqlite3
import pandas as pd
from transformers import pipeline
from tqdm import tqdm
from config import DB_PATH, for_pipeline, model_name, batch_size, cryptobert_csv_path
import os


def crypto_script():
    conn = sqlite3.connect(DB_PATH)

    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='news_after_cryptobert'")
    table_exists = cursor.fetchone()

    if table_exists:
        # ЗАПРОС-ФИЛЬТР: Берем новости, которых НЕТ в таблице результатов
        query = "SELECT * FROM news WHERE url NOT IN (SELECT url FROM news_after_cryptobert)"
        df = pd.read_sql(query, conn)
    else:
        # Если таблицы еще нет, берем всё
        df = pd.read_sql("SELECT * FROM news", conn)

    if df.empty:
        print("Новых новостей для обработки нет. Выходим.")
        conn.close()
        return

    print(f"новостей для модели: {len(df)}")

    cryptobert=pipeline(
                    for_pipeline,
                    model=model_name,
                    device=-1,
                    truncation=True,
                    max_length=512
                    )

    res=[]
    text_for_model=df['text'].tolist()

    for i in tqdm(range(0, len(text_for_model), batch_size)):
        batch=text_for_model[i:i+batch_size]
        result=cryptobert(batch, top_k=None)
        res.extend(result)

    parsed_scores = []
    for item in res:
        # item - это список словарей для одной новости: [{'label': 'Bullish', 'score': 0.8}, ...]
        row_scores = {}
        for pred in item:
            # Создаем динамические названия колонок: score_bullish, score_bearish, score_neutral
            col_name = f"score_{pred['label'].lower()}"
            row_scores[col_name] = pred['score']
        parsed_scores.append(row_scores)

    res_df=pd.DataFrame(parsed_scores)
    final_df=pd.concat([df.reset_index(drop=True),res_df],axis=1)

    final_df.to_sql('news_after_cryptobert', conn, if_exists='append', index=False)
    file_exists = os.path.isfile(cryptobert_csv_path)
    final_df.to_csv(cryptobert_csv_path, mode='a', index=False, header=not file_exists, encoding='utf-8')

    conn.close()

if __name__=='__main__':
    crypto_script()