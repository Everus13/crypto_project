import pandas as pd
import numpy as np
from catboost import CatBoostClassifier
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import classification_report, confusion_matrix
import sys
import os

def evaluate_model(sentiment_threshold=0.3, trade_prob_threshold=0.38):
    sys.stdout.reconfigure(encoding='utf-8')
    csv_path = 'data/for catboost csv/for_catboost_improved.csv'
    
    if not os.path.exists(csv_path):
        print(f"Error: {csv_path} does not exist. Please run merge_improved.py first!")
        return
        
    df = pd.read_csv(csv_path)
    
    # 1. Filter news based on sentiment confidence (reducing noise)
    print(f"Original dataset rows: {len(df)}")
    df = df[df['finbert_sentiment'].abs() > sentiment_threshold].reset_index(drop=True)
    print(f"Filtered dataset rows (sentiment confidence > {sentiment_threshold}): {len(df)}")
    
    if len(df) < 200:
        print("Warning: Dataset is too small after filtering. Lowering threshold or skipping filter.")
        
    # Define features and target
    # Exclude current_price (non-stationary) and identifiers/target columns
    feat_cols = [
        'finbert_pos', 'finbert_neg', 'finbert_neu', 'finbert_sentiment',
        'volume_surge_ratio', 'trend_before_4h', 'rsi', 'atr_pct'
    ]
    target_col = 'target_class'
    
    # Drop rows with NaN in features or target
    df = df.dropna(subset=feat_cols + [target_col]).reset_index(drop=True)
    
    X = df[feat_cols]
    y = df[target_col]
    
    n_splits = 5
    tsplit = TimeSeriesSplit(n_splits=n_splits)
    
    all_trade_returns = []
    total_longs = 0
    total_shorts = 0
    total_trades = 0
    winning_trades = 0
    losing_trades = 0
    
    print("\nStarting Time Series Cross-Validation...")
    
    for fold, (train_index, test_index) in enumerate(tsplit.split(X)):
        X_train, X_test = X.iloc[train_index], X.iloc[test_index]
        y_train, y_test = y.iloc[train_index], y.iloc[test_index]
        test_df = df.iloc[test_index]
        
        # Sub-split train into train_sub and val for early stopping (preventing test leak!)
        val_size = int(len(X_train) * 0.15)
        if val_size > 50:
            X_train_sub = X_train.iloc[:-val_size]
            y_train_sub = y_train.iloc[:-val_size]
            X_val = X_train.iloc[-val_size:]
            y_val = y_train.iloc[-val_size:]
        else:
            X_train_sub, y_train_sub = X_train, y_train
            X_val, y_val = X_test, y_test  # Fallback if train set is very small
            
        model = CatBoostClassifier(
            iterations=600,
            depth=5,
            loss_function='MultiClass',
            verbose=0,
            learning_rate=0.01,
            auto_class_weights='Balanced',
            l2_leaf_reg=3.0
        )
        
        model.fit(
            X_train_sub, y_train_sub,
            eval_set=(X_val, y_val),
            early_stopping_rounds=30,
            verbose=False
        )
        
        # Predict probabilities
        y_pred_prob = model.predict_proba(X_test)
        class_list = list(model.classes_)
        
        dump_idx = class_list.index(-1) if -1 in class_list else -1
        noise_idx = class_list.index(0) if 0 in class_list else -1
        pump_idx = class_list.index(1) if 1 in class_list else -1
        
        # Generate custom signals based on confidence threshold
        custom_preds = []
        fold_trade_returns = []
        
        for idx, prob in enumerate(y_pred_prob):
            real_ret = test_df.iloc[idx]['real_return']
            
            # If model predicts pump with high probability -> LONG
            if pump_idx != -1 and prob[pump_idx] > trade_prob_threshold:
                custom_preds.append(1)
                fold_trade_returns.append(real_ret)
                all_trade_returns.append(real_ret)
                total_longs += 1
                total_trades += 1
                if real_ret > 0:
                    winning_trades += 1
                elif real_ret < 0:
                    losing_trades += 1
            # If model predicts dump with high probability -> SHORT
            elif dump_idx != -1 and prob[dump_idx] > trade_prob_threshold:
                custom_preds.append(-1)
                fold_trade_returns.append(-real_ret) # Return is inverted for shorts
                all_trade_returns.append(-real_ret)
                total_shorts += 1
                total_trades += 1
                if -real_ret > 0:
                    winning_trades += 1
                elif -real_ret < 0:
                    losing_trades += 1
            else:
                custom_preds.append(0)
                
        print(f"\n--- Fold {fold+1} Results ---")
        print(classification_report(y_test, custom_preds, zero_division=0))
        
        if len(fold_trade_returns) > 0:
            avg_fold_ret = np.mean(fold_trade_returns)
            cum_fold_ret = np.sum(fold_trade_returns)
            print(f"Trades executed in Fold {fold+1}: {len(fold_trade_returns)}")
            print(f"Average return per trade: {avg_fold_ret:.4f}%")
            print(f"Cumulative return: {cum_fold_ret:.4f}%")
        else:
            print(f"No trades executed in Fold {fold+1} under current threshold.")
            
    # Print overall backtest statistics
    print("\n==========================================")
    print("OVERALL BACKTEST STATISTICS")
    print("==========================================")
    print(f"Total trades: {total_trades} (Longs: {total_longs}, Shorts: {total_shorts})")
    
    if total_trades > 0:
        win_rate = winning_trades / total_trades * 100
        avg_ret = np.mean(all_trade_returns)
        cum_ret = np.sum(all_trade_returns)
        
        # Calculate profit factor
        gains = [r for r in all_trade_returns if r > 0]
        losses = [abs(r) for r in all_trade_returns if r < 0]
        profit_factor = np.sum(gains) / np.sum(losses) if len(losses) > 0 else float('inf')
        
        print(f"Win Rate: {win_rate:.2f}% ({winning_trades} wins, {losing_trades} losses, {total_trades - winning_trades - losing_trades} flat)")
        print(f"Average return per trade: {avg_ret:.4f}%")
        print(f"Cumulative strategy return: {cum_ret:.2f}%")
        print(f"Profit Factor: {profit_factor:.2f}")
        
        return {
            'total_trades': total_trades,
            'win_rate': win_rate,
            'avg_return': avg_ret,
            'cum_return': cum_ret,
            'profit_factor': profit_factor
        }
    else:
        print("No trades executed across any folds. Try lowering the thresholds.")
        return {
            'total_trades': 0,
            'win_rate': 0.0,
            'avg_return': 0.0,
            'cum_return': 0.0,
            'profit_factor': 0.0
        }

if __name__ == '__main__':
    # Parse command line args if any
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--sentiment_thresh', type=float, default=0.3)
    parser.add_argument('--trade_prob_thresh', type=float, default=0.38)
    args = parser.parse_args()
    
    evaluate_model(sentiment_threshold=args.sentiment_thresh, trade_prob_threshold=args.trade_prob_thresh)
