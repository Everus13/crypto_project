from catboost import CatBoostClassifier
from config import final_csv_path_2, target, features
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import classification_report, confusion_matrix
import pandas as pd
import numpy as np

def test_model():
    df = pd.read_csv(final_csv_path_2)
    THRESHOLD=0.4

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
            learning_rate=0.01,
            auto_class_weights='Balanced'
        )
        model.fit(x_train, y_train, eval_set=(x_test,y_test),early_stopping_rounds=30)

        print("\n[ВАЖНОСТЬ ПРИЗНАКОВ (Feature Importance)]")
        importances = model.get_feature_importance()
        for i, val in enumerate(importances):
            print(f"{x_train.columns[i]}: {val:.2f}%")
        print("-" * 30)

        y_pred=model.predict_proba(x_test)

        class_list=list(model.classes_)
        dump_idx = class_list.index(-1)  # Индекс колонки вероятности падения
        noise_idx = class_list.index(0)  # Индекс колонки шума
        pump_idx = class_list.index(1)  # Индекс колонки роста

        # --- НАШ РЕНТГЕН ---
        print("\n[РЕНТГЕН ВЕРОЯТНОСТЕЙ]")
        print("Первые 5 строк [Дамп(-1), Шум(0), Памп(1)]:")
        print(np.round(y_pred[:5], 3))  # Печатаем 5 случайных новостей

        # Смотрим абсолютный максимум уверенности модели за весь тест
        max_pump = np.max(y_pred[:, pump_idx])
        max_dump = np.max(y_pred[:, dump_idx])
        print(f"Самая сильная уверенность в ПАМПЕ: {max_pump * 100:.1f}%")
        print(f"Самая сильная уверенность в ДАМПЕ: {max_dump * 100:.1f}%")
        print("----------------------\n")

        # 3. ФИЛЬТРУЕМ СИГНАЛЫ ПО ПОРОГУ
        custom_preds = []
        for prob in y_pred:
            if prob[pump_idx] > THRESHOLD:
                custom_preds.append(1)  # Уверенный ЛОНГ
            elif prob[dump_idx] > THRESHOLD:
                custom_preds.append(-1)  # Уверенный ШОРТ
            else:
                custom_preds.append(0)  # Сомневается -> сидим в кеше (ШУМ)

        print(f"фолд{fold+1}, {classification_report(y_test, custom_preds)}")

if __name__=="__main__":
    test_model()