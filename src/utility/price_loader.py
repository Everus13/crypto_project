import pandas as pd
import numpy as np
import yfinance as yf
import sqlite3
from config import DB_PATH, ticker

def price_loader():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    df_price = yf.download(ticker, interval="1h", period="240d")
    df_price.columns = df_price.columns.droplevel(1)
    df_price = df_price.reset_index()

    date_col = 'Datetime' if 'Datetime' in df_price.columns else 'Date'
    df_price[date_col] = pd.to_datetime(df_price[date_col], utc=True)

    if date_col == 'Date':
        df_price = df_price.rename(columns={'Date': 'Datetime'})

    df_price = df_price.sort_values("Datetime")

    # Убираем нули (ошибки API) и заполняем предыдущими значениями
    df_price['Volume'] = df_price['Volume'].replace(0, np.nan)
    df_price['Volume'] = df_price['Volume'].ffill()

    # Считаем Всплеск объема (во сколько раз текущий объем больше среднего за сутки)
    df_price['Volume_MA_24h'] = df_price['Volume'].rolling(window=24).mean()
    df_price['volume_surge_ratio'] = df_price['Volume'] / df_price['Volume_MA_24h']

    # Тренд за 4 часа ДО текущей свечи
    df_price['trend_before_4h'] = df_price['Open'].pct_change(periods=4) * 100

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='btc_prices_1h'")

    if cursor.fetchone():
        max_date_query = "SELECT MAX(Datetime) FROM 'btc_prices_1h'"
        max_date_str = pd.read_sql(max_date_query, conn).iloc[0, 0]

        if pd.notna(max_date_str):
            max_date = pd.to_datetime(max_date_str, utc=True)
            df_new = df_price[df_price['Datetime'] > max_date].copy()
        else:
            df_new = df_price.copy()
    else:
        df_new = df_price.copy()

    if not df_new.empty:
        df_new['Datetime'] = df_new['Datetime'].astype(str)
        df_new.to_sql('btc_prices_1h', conn, if_exists='append', index=False)
        print(f"В БД добавлено {len(df_new)} новых 1-часовых свечей")
    else:
        print("Новых часовых свечей нет")

    full_history = pd.read_sql("SELECT * FROM btc_prices_1h", conn)
    full_history['Datetime'] = pd.to_datetime(full_history['Datetime'], utc=True)
    full_history = full_history.sort_values('Datetime')

    conn.close()

    return full_history