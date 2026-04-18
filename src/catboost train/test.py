import catboost
from catboost import CatBoostClassifier
from config import final_csv_path, target, features
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import classification_report, confusion_matrix
import pandas as pd
import numpy as np

def test_model():
    df = pd.read_csv(final_csv_path)

    df.dropna(subset=features+[target]).reset_index(drop=True)

    x=df[features]
    y=df[target]

    n_splits=5
    tsplit=TimeSeriesSplit(n_splits=n_splits)

    for fold, (train_index, test_index) in enumerate(tsplit.split(x)):

        x_train, x_test = x.iloc[train_index], x.iloc[test_index]
        y_train, y_test = y.iloc[train_index], y.iloc[test_index]

        model=CatBoostClassifier(
            iterations=500,
            depth=6,
            loss_function='MultiClass',
            verbose=0,
            learning_rate=0.03,
            class_weights=[5.0,1.0,5.0]
        )
        model.fit(x_train, y_train, eval_set=(x_test,y_test),early_stopping_rounds=30)

        y_pred=model.predict(x_test)

        print(f"фолд{fold+1}, {classification_report(y_test, y_pred)}")

if __name__=="__main__":
    test_model()


