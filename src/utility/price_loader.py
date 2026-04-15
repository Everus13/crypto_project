import pandas as pd
import numpy as np
import yfinance as yf
import sqlite3
from config import DB_PATH, ticker

def price_loader():
    df_price = yf.download("BTC-USD", interval="1h", period="120d")
    df_price.columns = df_price.columns.droplevel(1)
    df_price = df_price.reset_index()
    date_col = 'Datetime' if 'Datetime' in df_price.columns else 'Date'
    df_price[date_col] = pd.to_datetime(df_price[date_col], utc=True)
    df_price = df_price.sort_values(date_col)
    return df_price