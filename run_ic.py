from config import MODEL_FEATURES, label_col, data_path
from pathlib import Path
feature_cols = MODEL_FEATURES   # giữ tên biến cũ để không phải sửa phần code bên dưới
import pandas as pd
import numpy as np
pd.set_option("display.max_rows", None)      # không giới hạn số hàng
pd.set_option("display.max_columns", None)   # không giới hạn số cột
pd.set_option("display.width", None)         # tự lấy theo độ rộng cửa sổ terminal
pd.set_option("display.max_colwidth", None)  # không cắt nội dung trong ô
def calc_ic(df, feature_cols, label_col="label_5d", min_n=30):

    result = {}

    for t, g in df.groupby("t"):

        row = {}

        for col in feature_cols:

            sub = g[[col, label_col]].dropna()

            if len(sub) < min_n:
                row[col] = np.nan

            else:
                row[col] = sub[col].rank().corr(
                    sub[label_col].rank()
                )

        result[t] = row

    ic = pd.DataFrame.from_dict(result, orient="index")
    ic.index.name = "t"

    return ic.sort_index()

def summarize_ic(ic, step=5):

    out = pd.DataFrame({
        "mean_ic": ic.mean(),
        "std_ic": ic.std(),
        "count_ic": ic.count()
    })

    out["icir"] = out["mean_ic"] / out["std_ic"]

    out["pos_rate"] = (ic > 0).sum() / ic.count()

    ic_s = ic.iloc[::step]

    out["t_stat"] = (
        ic_s.mean() / ic_s.std()
    ) * np.sqrt(ic_s.count())

    return out.sort_values(
        "t_stat",
        key=abs,
        ascending=False
    )

def test_ic(df, feature_cols, label_col="label_5d",
            step=5, min_n=30):

    ic = calc_ic(df, feature_cols, label_col, min_n)

    summary = summarize_ic(ic, step)

    offset_t = {}

    for k in range(step):

        s = ic.iloc[k::step]

        offset_t[f"t_off{k}"] = (
            s.mean() / s.std()
        ) * np.sqrt(s.count())

    offset_df = pd.DataFrame(offset_t)

    summary = summary.join(offset_df)

    summary["stable"] = (
        (offset_df > 2).all(axis=1)
        |
        (offset_df < -2).all(axis=1)
    )

    return ic, summary

def split_by_time(df):
    df = df.copy()
    df["t"] = pd.to_datetime(df["t"]).dt.normalize()
    train_df = df[(df["t"] >= "2018-01-01") & (df["t"] <= "2023-12-31")]
    valid_df = df[(df["t"]>= "2024-01-01") & (df["t"]<= "2024-12-31")]
    test_df = df[df["t"]>="2025-01-01"]
    train_df = train_df[train_df["t"] < train_df["t"].drop_duplicates().sort_values().iloc[-5]]
    valid_df = valid_df[valid_df["t"] < valid_df["t"].drop_duplicates().sort_values().iloc[-5]]
    return train_df, valid_df, test_df
df = pd.read_parquet(data_path)

df["t"] = pd.to_datetime(df["t"]).dt.normalize()

print("Data shape:", df.shape)
train_df, valid_df, test_df = split_by_time(df)
for name, d in [("train", train_df), ("valid", valid_df), ("test", test_df)]:
    print(name, d["t"].min().date(), d["t"].max().date(),
          d["t"].nunique(), "ngày", len(d), "dòng")
"""
missing = [c for c in feature_cols + [label_col] if c not in df.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")

ic, summary = test_ic(
    df,
    feature_cols,
    label_col="label_5d",
    step=5,
    min_n=30
)
"""

""" Luu vao summary.csv
output_dir = Path("data/ic_results")
output_dir.mkdir(parents=True, exist_ok=True)

# Lưu summary
summary.to_csv(
    output_dir / "summary.csv",
    index=True,
    encoding="utf-8-sig"
)

print(f"Summary saved to: {output_dir / 'summary.csv'}")
"""

"""
stage2
stable_cols = summary.index[summary["stable"]].tolist()   # lấy tự động, khỏi gõ tay

ic_year_mean  = ic[stable_cols].groupby(ic.index.year).mean()
ic_year_count = ic[stable_cols].groupby(ic.index.year).count()


print(df[stable_cols].corr(method="spearman").round(2)) 
"""

"""
stage3
grouped = df.groupby("t")
grouped = grouped[feature_cols].corr(method="spearman", min_periods = 30)
mean_df = grouped.groupby(level=1).mean()
mean_df = mean_df.reindex(feature_cols)
print(mean_df)
"""

