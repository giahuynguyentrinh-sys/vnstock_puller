from config import MODEL_FEATURES, label_col, data_path
from run_ic import *
import pandas as pd
import numpy as np
def add_rank(df, model_features, label_col):
    cols = model_features + [label_col]
    df = df.copy().dropna(subset = cols)
    col_rank_list = []
    for col in model_features:
        df[f"{col}_rank"] = df.groupby("t")[col].rank(pct= True)
        col_rank_list.append(f"{col}_rank")
    return col_rank_list,df
def fit_linear(train_df,col_list):
    train_df = train_df.groupby("t").filter(lambda x: len(x)>=50)
    train_df= train_df.copy()
    train_df["cotso1"] = 1
    train_df["label_5d_rank"] = train_df.groupby("t")["label_5d"].rank(pct= True)
    w = np.linalg.lstsq(train_df[col_list + ["cotso1"]], train_df["label_5d_rank"], rcond = None)[0]
    return w
def predict_linear(df, col_list, w):
    df = df.copy()
    df["cotso1"] = 1
    df = df.groupby("t").filter(lambda x: len(x)>=50)
    df["pred_line"] = df[col_list + ["cotso1"]] @ w
    return df
if __name__ == "__main__": 
    df = pd.read_parquet("data/data.parquet")  
    train_df, valid_df, test_df = split_by_time(df)
    train_col_list, train_df = add_rank(train_df, MODEL_FEATURES, label_col)
    valid_col_list, valid_df = add_rank(valid_df, MODEL_FEATURES, label_col)
    w = fit_linear(train_df, train_col_list)
    df = predict_linear(valid_df, valid_col_list, w)
    output_dir = Path("data/ic_valid")
    output_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(
        output_dir / "df_predict_linear.csv",
        index=True,
        encoding="utf-8-sig"
    )
