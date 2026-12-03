from config import MODEL_FEATURES, label_col, data_path
from run_ic import *
import pandas as pd
def split_by_time(df):
    df = df.copy()
    df["t"] = pd.to_datetime(df["t"]).dt.normalize()
    train_df = df[(df["t"] >= "2018-01-01") & (df["t"] <= "2023-12-31")]
    valid_df = df[(df["t"]>= "2024-01-01") & (df["t"]<= "2024-12-31")]
    test_df = df[df["t"]>="2025-01-01"]
    train_df = train_df[train_df["t"] < train_df["t"].drop_duplicates().sort_values().iloc[-5]]
    valid_df = valid_df[valid_df["t"] < valid_df["t"].drop_duplicates().sort_values().iloc[-5]]
    return train_df, valid_df, test_df

def add_rank(df, model_features, label_col):
    cols = model_features + [label_col]
    df = df.copy().dropna(subset = cols)
    col_rank_list = []
    for col in model_features:
        df[f"{col}_rank"] = df.groupby("t")[col].rank(pct= True)
        col_rank_list.append(f"{col}_rank")
    return col_rank_list,df

if __name__ == "__main__":  
    df = pd.read_parquet("data/data.parquet")
    train_df, valid_df, test_df = split_by_time(df)
    col_list, train_df = add_rank(train_df, MODEL_FEATURES, label_col)
    x = MODEL_FEATURES + [label_col] + col_list
    col_list, valid_df = add_rank(valid_df, MODEL_FEATURES, label_col)
    df = df.groupby("t").filter(lambda x: len(x)>=50)
    valid_df["pred_base"] = -valid_df["close_ma5_rank"]
    ic, summary = test_ic(valid_df, ["pred_base","close_ma5"], label_col)
    output_dir = Path("data/ic_valid")
    output_dir.mkdir(parents=True, exist_ok=True)
    summary.to_csv(
        output_dir / "valid1.csv",
        index=True,
        encoding="utf-8-sig"
    )