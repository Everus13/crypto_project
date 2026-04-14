import pandas as pd
import numpy as np
from config import label_name, score_name, csv_after_finbert_path_2


def edit_score(csv_path=csv_after_finbert_path_2 , label_name=label_name, score_name=score_name)->pd.DataFrame:
    df = pd.read_csv(csv_path)
    coef= {
        'negative':-1
        ,'neutral':0
        ,'positive':1
          }
    df_copy=df.copy()
    df_copy[score_name] = df[score_name]*df[label_name].map(coef)

    df_copy.to_csv('C:/Users/111/PycharmProjects/crypto_project/data/news_after_editscore/news_after_editscore_2.csv',index=False)

if __name__ == '__main__':
    edit_score()