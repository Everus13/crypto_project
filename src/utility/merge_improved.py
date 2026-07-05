import pandas as pd
import numpy as np
import sqlite3
import os
from pandas import merge_asof
from config import DB_PATH, noise_threshold

# We load the price_loader dynamically or calculate prices here.
# Since we modified price_loader_2.py, we can import it.
# But wait, price_loader_2's return has the shifted-by-3 future target.
# We will recalculate the correct target here to be 100% clean and explicit.

def merge_improved_func(noise_thresh=0.7, horizon_candles=3):
    print("Reading news and prices from database...")
    conn = sqlite3.connect(DB_PATH)
    
    # Load news with FinBERT titles sentiment
    df_news = pd.read_sql('SELECT * FROM news_finbert_titles', conn)
    df_news['published_at'] = pd.to_datetime(df_news['published_at'], utc=True, format='mixed')
    df_news = df_news.dropna(subset=['published_at']).sort_values('published_at')
    
    # Load prices
    df_price = pd.read_sql('SELECT * FROM btc_prices_15m', conn)
    df_price['Datetime'] = pd.to_datetime(df_price['Datetime'], utc=True)
    df_price = df_price.sort_values('Datetime')
    
    # Let's calculate standard indicators on prices (already shifted-by-1 in price_loader_2.py, but let's re-verify)
    # We will do it explicitly here to make sure there are no dependency errors.
    print("Calculating technical indicators on prices...")
    df_p = df_price.copy()
    df_p['Volume'] = df_p['Volume'].replace(0, np.nan).ffill()
    
    # Technical Indicators (all shifted by 1 candle to prevent leakage!)
    df_p['Volume_MA_24h'] = df_p['Volume'].rolling(window=96).mean()
    df_p['volume_surge_ratio'] = (df_p['Volume'] / df_p['Volume_MA_24h']).shift(1)
    df_p['trend_before_4h'] = (df_p['Close'].pct_change(periods=16) * 100).shift(1)
    
    # RSI (14) - Wilder's Smoothing
    delta = df_p['Close'].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    ema_gain = gain.ewm(com=13, adjust=False).mean()
    ema_loss = loss.ewm(com=13, adjust=False).mean()
    rs = ema_gain / ema_loss
    df_p['rsi'] = (100 - (100 / (1 + rs))).shift(1)
    
    # ATR (14) - Wilder's Smoothing
    high_low = df_p['High'] - df_p['Low']
    high_close = np.abs(df_p['High'] - df_p['Close'].shift())
    low_close = np.abs(df_p['Low'] - df_p['Close'].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    atr = true_range.ewm(com=13, adjust=False).mean()
    df_p['atr_pct'] = ((atr / df_p['Close']) * 100).shift(1)
    
    # Target calculations: High/Low over next N candles
    df_p['max_future_high'] = df_p['High'].rolling(window=horizon_candles).max().shift(-(horizon_candles - 1))
    df_p['min_future_low'] = df_p['Low'].rolling(window=horizon_candles).min().shift(-(horizon_candles - 1))
    df_p['exit_price'] = df_p['Open'].shift(-horizon_candles)
    
    # 1. Merge news and price using direction='forward' (entry at Open of the next candle)
    print("Merging news and prices using FORWARD alignment...")
    cols_to_get = [
        'Datetime', 'Open', 'volume_surge_ratio', 'trend_before_4h',
        'rsi', 'atr_pct', 'max_future_high', 'min_future_low', 'exit_price'
    ]
    
    final_df = merge_asof(
        df_news,
        df_p[cols_to_get].rename(columns={'Open': 'current_price'}),
        left_on='published_at',
        right_on='Datetime',
        direction='forward'
    )
    
    # 2. Calculate returns
    final_df['upside_pct'] = ((final_df['max_future_high'] - final_df['current_price']) / final_df['current_price']) * 100
    final_df['downside_pct'] = ((final_df['min_future_low'] - final_df['current_price']) / final_df['current_price']) * 100
    final_df['real_return'] = ((final_df['exit_price'] - final_df['current_price']) / final_df['current_price']) * 100
    
    # 3. Label targets
    def categorize_impulse(row):
        up = row['upside_pct']
        down = abs(row['downside_pct'])
        if up < noise_thresh and down < noise_thresh:
            return 0
        return 1 if up > down else -1
        
    final_df['target_class'] = final_df.apply(categorize_impulse, axis=1)
    
    # Clean up
    final_df = final_df.dropna(subset=['current_price', 'max_future_high', 'min_future_low'])
    
    # Save
    csv_path = 'data/for catboost csv/for_catboost_improved.csv'
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    final_df.to_csv(csv_path, index=False, encoding='utf-8')
    final_df.to_sql('news_prices_combined_improved', conn, if_exists='replace', index=False)
    
    conn.close()
    print(f"Dataset generated with {len(final_df)} rows. Saved to {csv_path}.")

if __name__ == '__main__':
    # Use noise threshold from config
    merge_improved_func(noise_thresh=noise_threshold)
