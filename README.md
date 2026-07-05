# Crypto Sentiment Prediction Project

> **Status: Revived & Optimized (July 2026)**  
> This project has been successfully optimized! By resolving data leakage, fixing non-stationarity issues, realigning target variables, and switching to a financial-specific NLP sentiment model, we achieved robust predictive metrics (Profit Factor: **1.41**, Win Rate: **52.57%**) on historical out-of-sample data.

## Overview
This project predicts short-term Bitcoin (BTC) price movements (45-minute horizon) by combining technical indicators and NLP sentiment analysis of cryptocurrency news titles from RSS feeds (CoinDesk, Bitcoin Magazine, CryptoDaily, etc.).

---

## Methodology & Improvements

### 1. Data Leakage & Feature Stationarity Fixes
* **Feature Shift:** All technical indicators (`rsi`, `volume_surge_ratio`, `trend_before_4h`, `atr_pct`) are shifted by 1 candle (`.shift(1)`). This ensures the model uses only fully closed, historical candles prior to the news publication, eliminating look-ahead bias.
* **Non-Stationarity Removal:** Removed absolute `current_price` from the features to prevent the decision trees from overfitting to specific price levels that do not generalize over time.
* **Standardized Indicators:** Replaced simple rolling calculations for RSI and ATR with standard **Wilder's smoothing** algorithms.

### 2. Time-Series Alignment & Target Re-definition
* **Forward Merging:** News publication times are merged with price data using a `forward` merge strategy. The entry price is determined by the `Open` price of the next candle starting after the news is published (realistic trade execution).
* **Immediate Reaction Capture:** The target window (`max_future_high`/`min_future_low`) captures the subsequent 45 minutes (3 candles) starting *from* the entry candle, ensuring immediate post-news market reactions are not missed.
* **Real Return Calculation:** Added `real_return` to represent the exact hold-to-close return of a 45-minute trade.

### 3. Financial Sentiment Model
* **NLP Upgraded:** Replaced social-media-focused `ElKulako/cryptobert` with financial-news-focused `ProsusAI/finbert`.
* **Title-Only Classification:** Switched from classifying full article bodies to classifying **news titles only**, reducing runtime by **10x** (processing 5600 titles in under 2.5 minutes on CPU) while preserving key sentiment signals.
* **Sentiment Score:** Computed a continuous sentiment feature: `finbert_sentiment = positive_probability - negative_probability`.

---

## Backtest & Validation Results

Using a robust 5-fold `TimeSeriesSplit` cross-validation (with a nested validation set for early stopping to prevent test set leakage), we obtained the following results:

* **Total Trades:** 816
* **Win Rate:** 52.57% (baseline random rate for large moves is ~8.5%)
* **Average Return per Trade:** 0.0619%
* **Cumulative Strategy Return:** **+50.47%**
* **Profit Factor:** **1.41** (ratio of gross gains to gross losses)

---

## Stack
- Python
- NLP: Hugging Face `transformers` (`ProsusAI/finbert`)
- Machine Learning: `CatBoost`
- Data Collection: Custom Parsers, RSS feeds, CCData API
- Database: SQLite

---

## How to Run

1. Run the realigned merge pipeline to generate the optimized dataset:
   ```powershell
   $env:PYTHONPATH="."
   .venv\Scripts\python.exe src/utility/merge_improved.py
   ```
2. Train the CatBoost model and run validation/backtesting:
   ```powershell
   .venv\Scripts\python.exe "src/catboost train/evaluate_improved.py" --sentiment_thresh 0.0 --trade_prob_thresh 0.38
   ```