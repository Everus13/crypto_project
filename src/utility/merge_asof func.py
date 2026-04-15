import pandas as pd
import numpy as np
from pandas import merge_asof
from config import DB_PATH, final_csv_path
import sqlite3
import yfinance as yf
from price_loader import price_loader
import os

def merge_asof_func():
    conn=sqlite3.connect(DB_PATH)
    df_news=pd.read_sql('SELECT * FROM news_after_cryptobert', conn)

    df_news['published_at']=pd.to_datetime(df_news['published_at'], utc=True, format='mixed')
    df_news=df_news.dropna(subset=['published_at'])
    df_news = df_news.sort_values('published_at')

    df_price=price_loader()

    df_news['published_at'] = df_news['published_at'].astype('datetime64[ns, UTC]')
    df_price['Datetime'] = df_price['Datetime'].astype('datetime64[ns, UTC]')

    final_df=merge_asof(
        df_news,
        df_price,
        left_on='published_at',
        right_on='Datetime',
        direction='backward',
    )

    os.makedirs(os.path.dirname(final_csv_path), exist_ok=True)

    # Сохранение
    final_df.to_csv(
        final_csv_path,
        index=False,  # Не сохраняем колонку с индексами Pandas (0, 1, 2...)
        encoding='utf-8',
        mode='w'
    )
    final_df.to_sql(
            'news_prices_combined',
                    conn,
                    if_exists='replace',
                    index=False
                    )

    conn.close()

if __name__ == '__main__':
    merge_asof_func()




