import sqlite3
import os
import pandas as pd
from transformers import pipeline
from tqdm import tqdm
from config import DB_PATH, for_pipeline, model_name, batch_size, csv_after_finbert_path_2


def finbert_script():
    conn = sqlite3.connect(DB_PATH)
    df=pd.read_sql("SELECT * FROM news",conn)

    print(f"новостей для модели: {len(df)}")

    fnbert=pipeline(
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
        result=fnbert(batch)
        res.extend(result)
    res_df=pd.DataFrame(res)
    final_df=pd.concat([df,res_df],axis=1)

    final_df.to_sql('news_after_finbert_2', conn, if_exists='replace', index=False)
    os.makedirs(os.path.dirname(csv_after_finbert_path_2), exist_ok=True)
    final_df.to_csv(csv_after_finbert_path_2, index=False)

    conn.close()

if __name__=='__main__':
    finbert_script()

