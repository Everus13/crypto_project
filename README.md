# Crypto Sentiment Prediction Project

> **Status: Abandoned / Unfinished**  
> This project has been discontinued. The final model metrics were unsatisfactory, and further development has been suspended. It is uploaded to GitHub for archival and portfolio purposes.

## Overview
This project aimed to predict Bitcoin (BTC) price movements using a combination of technical indicators and sentiment analysis of cryptocurrency news. 

## Features & Methodology
1. **News Parsing:** Fetched crypto news from various RSS feeds (CoinDesk, Bitcoin Magazine, CryptoDaily, etc.) and Google News.
2. **Sentiment Analysis:** Utilized NLP models (`ElKulako/cryptobert` and `FinBERT`) to analyze news sentiment (bullish, bearish, neutral).
3. **Market Data:** Collected BTC-USD market data and calculated technical indicators (RSI, ATR, Volume Surge Ratio, etc.).
4. **Machine Learning:** Trained a `CatBoost` classifier using the combined dataset (sentiment scores + technical indicators) to predict future price trends.

## Why it was abandoned
Despite combining multiple data sources and using advanced NLP models for sentiment analysis, the market's noise-to-signal ratio proved too high for this approach. The resulting CatBoost model metrics were poor and failed to provide reliable predictive power.

## Stack
- Python
- NLP: Hugging Face `transformers` (CryptoBERT, FinBERT)
- Machine Learning: `CatBoost`
- Data Collection: Custom Parsers, RSS feeds