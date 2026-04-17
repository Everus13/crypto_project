import pandas as pd
import numpy as np
from pandas import merge_asof
from config import DB_PATH, final_csv_path, noise_threshold
import sqlite3
import yfinance as yf
from price_loader import price_loader
import os

def categorize_reaction(pct):
    if pct > noise_threshold:
        return 1  # Истинный рост (Памп)
    elif pct < -noise_threshold:
        return -1  # Истинное падение (Дамп)
    else:
        return 0  # Шум (Ничего не произошло)

def merge_asof_func():
    conn=sqlite3.connect(DB_PATH)
    df_news=pd.read_sql('SELECT * FROM news_after_cryptobert', conn)

    df_news['published_at']=pd.to_datetime(df_news['published_at'], utc=True, format='mixed')
    df_news=df_news.dropna(subset=['published_at'])
    df_news['published_at'] = df_news['published_at'].astype('datetime64[ns, UTC]')
    df_news = df_news.sort_values('published_at')


    df_price=price_loader()
    df_price['Datetime'] = df_price['Datetime'].astype('datetime64[ns, UTC]')

    final_df=merge_asof(
        df_news,
        df_price[['Datetime', 'Open', 'volume_surge_ratio', 'trend_before_4h']].rename(columns={'Open':'current_price'}),
        left_on='published_at',
        right_on='Datetime',
        direction='backward',
    )

    final_df['+1h']=final_df['published_at']+pd.Timedelta(hours=1)
    final_df = final_df.sort_values('+1h')

    final_df=merge_asof(
        final_df,
        df_price[['Datetime', 'Open']].rename(columns={'Open':'future_price'}),
        left_on='+1h',
        right_on='Datetime',
        direction='backward',
    )

    final_df['market_reaction']=((final_df['future_price']-final_df['current_price'])/final_df['current_price'])*100

    final_df['target_class'] = final_df['market_reaction'].apply(categorize_reaction)

    final_df = final_df.sort_values('published_at')
    cols_to_drop = ['Datetime_x', 'Datetime_y', '+1h']

    final_df = final_df.drop(columns=[c for c in cols_to_drop if c in final_df.columns], errors='ignore')

    final_df = final_df.dropna(subset=['current_price', 'future_price'])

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




