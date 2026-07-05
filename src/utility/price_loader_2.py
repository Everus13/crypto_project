import pandas as pd
import numpy as np
import yfinance as yf
import sqlite3
from config import DB_PATH, ticker


def price_loader():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. ЗАГРУЖАЕМ СВЕЖИЕ ДАННЫЕ
    df_fresh = yf.download(ticker, interval="15m", period="60d")

    # Защита от мульти-индексов в новых версиях yfinance
    if isinstance(df_fresh.columns, pd.MultiIndex):
        df_fresh.columns = df_fresh.columns.droplevel(1)

    df_fresh = df_fresh.reset_index()

    date_col = 'Datetime' if 'Datetime' in df_fresh.columns else 'Date'
    df_fresh[date_col] = pd.to_datetime(df_fresh[date_col], utc=True)

    if date_col == 'Date':
        df_fresh = df_fresh.rename(columns={'Date': 'Datetime'})

    df_fresh = df_fresh.sort_values("Datetime")

    # 2. ДОБАВЛЯЕМ НОВЫЕ СВЕЧИ В БАЗУ (Только сырые OHLCV)
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='btc_prices_15m'")

    if cursor.fetchone():
        max_date_query = "SELECT MAX(Datetime) FROM btc_prices_15m"
        max_date_str = pd.read_sql(max_date_query, conn).iloc[0, 0]

        if pd.notna(max_date_str):
            max_date = pd.to_datetime(max_date_str, utc=True)
            df_new = df_fresh[df_fresh['Datetime'] > max_date].copy()
        else:
            df_new = df_fresh.copy()
    else:
        df_new = df_fresh.copy()

    if not df_new.empty:
        df_new['Datetime'] = df_new['Datetime'].astype(str)
        # Оставляем только базовые колонки для БД, чтобы не мусорить
        cols_to_save = [c for c in ['Datetime', 'Open', 'High', 'Low', 'Close', 'Volume'] if c in df_new.columns]
        df_new[cols_to_save].to_sql('btc_prices_15m', conn, if_exists='append', index=False)
        print(f"В БД добавлено {len(df_new)} новых 15-минутных свечей.")
    else:
        print("Новых свечей нет, база цен актуальна.")

    # 3. ВЫГРУЖАЕМ ПОЛНУЮ ИСТОРИЮ И СЧИТАЕМ ИНДИКАТОРЫ ДИНАМИЧЕСКИ
    full_history = pd.read_sql("SELECT * FROM btc_prices_15m", conn)
    full_history['Datetime'] = pd.to_datetime(full_history['Datetime'], utc=True)
    full_history = full_history.sort_values('Datetime')

    full_history['Volume'] = full_history['Volume'].replace(0, np.nan).ffill()

    # Фичи объема и тренда (сдвинуты на 1 свечу для исключения утечек)
    full_history['Volume_MA_24h'] = full_history['Volume'].rolling(window=96).mean()
    full_history['volume_surge_ratio'] = (full_history['Volume'] / full_history['Volume_MA_24h']).shift(1)
    full_history['trend_before_4h'] = (full_history['Close'].pct_change(periods=16) * 100).shift(1)

    # RSI (14) с использованием экспоненциального сглаживания Уайлдера (сдвинут на 1 свечу)
    delta = full_history['Close'].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    ema_gain = gain.ewm(com=13, adjust=False).mean()
    ema_loss = loss.ewm(com=13, adjust=False).mean()
    rs = ema_gain / ema_loss
    full_history['rsi'] = (100 - (100 / (1 + rs))).shift(1)

    # ATR (14) с использованием сглаживания Уайлдера (сдвинут на 1 свечу)
    high_low = full_history['High'] - full_history['Low']
    high_close = np.abs(full_history['High'] - full_history['Close'].shift())
    low_close = np.abs(full_history['Low'] - full_history['Close'].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    atr = true_range.ewm(com=13, adjust=False).mean()
    full_history['atr_pct'] = ((atr / full_history['Close']) * 100).shift(1)

    # === ЦЕЛЕВЫЕ ЗНАЧЕНИЯ (ИМПУЛЬС) НА 3 СВЕЧИ ВПЕРЕД (45 мин) ===
    # Для backward стратегии (будет переопределено/использовано в merge_asof_func)
    full_history['max_future_high'] = full_history['High'].rolling(window=3).max().shift(-3)
    full_history['min_future_low'] = full_history['Low'].rolling(window=3).min().shift(-3)

    conn.close()
    return full_history