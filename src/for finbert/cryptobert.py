import sqlite3
import pandas as pd
from transformers import pipeline
from tqdm import tqdm
from config import DB_PATH, for_pipeline, model_name,batch_size


def finbert_script():
    conn = sqlite3.connect(DB_PATH)
    df=pd.read_sql("SELECT * FROM news",conn)

    print(f"новостей для модели: {len(df)}")

    fnbert=pipeline(
                    for_pipeline,
                    model="ElKulako/cryptobert",
                    device=-1,
                    truncation=True,
                    max_length=512
                    )
    res=[]
    text_for_model=df['text'].tolist()

    for i in tqdm(range(0, len(text_for_model), batch_size)):
        batch=text_for_model[i:i+batch_size]
        result=fnbert(batch, top_k=None)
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
    final_df=pd.concat([df,res_df],axis=1)

    final_df.to_sql('news_after_cryptobert', conn, if_exists='replace', index=False)
    final_df.to_csv('C:/Users/111/PycharmProjects/crypto_project/data/after cryptobert csv/news_after_cryptobert.csv',index=False)

    conn.close()

if __name__=='__main__':
    finbert_script()