import pandas as pd
import numpy as np
from pandas import merge_asof
import sqlite3
import os
from config import DB_PATH, final_csv_path_2, noise_threshold
from price_loader_2 import price_loader


def categorize_impulse(row):
    up = row['upside_pct']
    # Берем модуль падения, чтобы было удобно сравнивать (например, -3.0 превращается в 3.0)
    down = abs(row['downside_pct'])

    # Если оба движения меньше порога - это боковик (шум)
    if up < noise_threshold and down < noise_threshold:
        return 0

    # Если пробили порог, смотрим, КУДА движение было сильнее
    if up > down:
        return 1  # Истинный памп перекрыл падение
    else:
        return -1  # Дамп был сильнее роста

def merge_asof_func():
    print("Собираем импульсный датасет с техническими индикаторами...")
    conn = sqlite3.connect(DB_PATH)

    df_news = pd.read_sql('SELECT * FROM news_after_cryptobert', conn)

    df_news['published_at'] = pd.to_datetime(df_news['published_at'], utc=True, format='mixed')
    df_news = df_news.dropna(subset=['published_at'])
    df_news['published_at'] = df_news['published_at'].astype('datetime64[ns, UTC]')
    df_news = df_news.sort_values('published_at')

    # Получаем всю базу с просчитанным будущим
    df_price = price_loader()
    df_price['Datetime'] = df_price['Datetime'].astype('datetime64[ns, UTC]')

    # 1. ЗАБИРАЕМ ФИЧИ И ТАРГЕТЫ В ОДНО СЛИЯНИЕ
    cols_to_get = [
        'Datetime', 'Open', 'volume_surge_ratio', 'trend_before_4h',
        'rsi', 'atr_pct', 'max_future_high', 'min_future_low'
    ]

    final_df = merge_asof(
        df_news,
        df_price[cols_to_get].rename(columns={'Open': 'current_price'}),
        left_on='published_at',
        right_on='Datetime',
        direction='backward',
    )

    # 2. СЧИТАЕМ ИМПУЛЬСЫ (Максимальный % движения вверх и вниз за 45 мин)
    final_df['upside_pct'] = ((final_df['max_future_high'] - final_df['current_price']) / final_df[
        'current_price']) * 100
    final_df['downside_pct'] = ((final_df['min_future_low'] - final_df['current_price']) / final_df[
        'current_price']) * 100

    # 3. КЛАССИФИЦИРУЕМ СИГНАЛЫ
    final_df['target_class'] = final_df.apply(categorize_impulse, axis=1)

    # Очистка и удаление новостей, для которых еще не вышло 3 свечи будущего
    final_df = final_df.sort_values('published_at')
    cols_to_drop = ['Datetime']
    final_df = final_df.drop(columns=[c for c in cols_to_drop if c in final_df.columns], errors='ignore')

    # Очень важно дропнуть строки, где max_future_high равен NaN
    final_df = final_df.dropna(subset=['current_price', 'max_future_high', 'min_future_low'])

    # Сохранение
    os.makedirs(os.path.dirname(final_csv_path_2), exist_ok=True)

    final_df.to_csv(
        final_csv_path_2,
        index=False,
        encoding='utf-8',
        mode='w'
    )

    final_df.to_sql('news_prices_combined_2', conn, if_exists='replace', index=False)

    conn.close()
    print(f"Готово! Датасет из {len(final_df)} строк успешно собран.")


if __name__ == '__main__':
    merge_asof_func()