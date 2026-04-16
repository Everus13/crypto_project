import pandas as pd
import numpy as np
import yfinance as yf
import sqlite3
from config import DB_PATH, ticker

def price_loader():
    df_price = yf.download("BTC-USD", interval="1h", period="120d")

    df_price.columns = df_price.columns.droplevel(1)

    # Убираем нули (ошибки API) и заполняем предыдущими значениями
    df_price['Volume'] = df_price['Volume'].replace(0, np.nan)
    df_price['Volume'] = df_price['Volume'].ffill()

    # Считаем "Всплеск объема" (во сколько раз текущий объем больше среднего за сутки)
    df_price['Volume_MA_24h'] = df_price['Volume'].rolling(window=24).mean()
    df_price['volume_surge_ratio'] = df_price['Volume'] / df_price['Volume_MA_24h']

    df_price = df_price.reset_index()

    date_col = 'Datetime' if 'Datetime' in df_price.columns else 'Date'
    df_price[date_col] = pd.to_datetime(df_price[date_col], utc=True)

    if date_col == 'Date':
        df_price = df_price.rename(columns={'Date': 'Datetime'})

    df_price = df_price.sort_values("Datetime")

    return df_price