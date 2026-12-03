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

def quintile(df, model_features, label_col, n_groups=5, min_n =50):
    df = df.copy()
    quintile_f = {}
    for col in model_features:
        q= df[["t", "symbol", col, label_col]].dropna()
        q=q.groupby("t").filter(lambda x:len(x)>=min_n)
        q["quintile"] = q.groupby("t")[col].transform(lambda x: pd.qcut(x.rank(method = "first"), n_groups, labels = False))
        table = q.groupby(["t", "quintile"])[label_col].mean().unstack()
        quintile_f[col] = table
    quintile_f = pd.concat(quintile_f, axis = 1)
    return quintile_f

def summarize_quintile(df):
    df = df.copy()
    spread = df.xs(4, axis = 1,level = 1) - df.xs(0, axis = 1, level=1)
    s_dict = {}
    tstat_dict = {}
    for k in range(5):
        s = spread.dropna().iloc[k::5]
        t_stat = s.mean() / s.std() * np.sqrt(s.count())
        s_dict[f"start {k}"] = s
        tstat_dict[f"start {k}"] = t_stat
    s_df = pd.concat(s_dict, axis=0)
    tstat_df  = pd.concat(tstat_dict, axis = 0).unstack()
    return s_df, tstat_df

if __name__ == "__main__":    
    df = pd.read_parquet(data_path)

    df["t"] = pd.to_datetime(df["t"]).dt.normalize()
    train_df, valid_df, test_df = split_by_time(df)
    result = quintile(valid_df, MODEL_FEATURES, label_col)
    x,y = summarize_quintile(result)
    output_dir = Path("data/ic_valid")
    output_dir.mkdir(parents=True, exist_ok=True)
    x.to_csv(
        output_dir / "spread_quintile.csv",
        index=True,
        encoding="utf-8-sig"
    )
    y.to_csv(
        output_dir / "t_stat_quintile.csv",
        index=True,
        encoding="utf-8-sig"
    )
    """
    missing = [c for c in feature_cols + [label_col] if c not in train_df.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    ic, summary = test_ic(
        valid_df,
        feature_cols,
        label_col,
        step=5,
        min_n=30
    )


    output_dir = Path("data/ic_results")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_dir = Path("data/ic_valid")
    output_dir.mkdir(parents=True, exist_ok=True)
    # Lưu summary
    summary.to_csv(
        output_dir / "ic_summary_train.csv",
        index=True,
        encoding="utf-8-sig"
    )

    print(f"Summary saved to: {output_dir / 'ic_summary_train.csv'}")


    #stage2
    ic_groupby = ic[feature_cols].groupby(ic.index.year)
    iloc5= ic[feature_cols].iloc[::5]
    ic_groupby5 = iloc5.groupby(iloc5.index.year)
    ic_year_mean  = ic_groupby.mean()
    ic_year_count = ic_groupby.count()
    ic_t_stat = (ic_groupby5.mean() / ic_groupby5.std()) * np.sqrt(ic_groupby5.count())

    ic_t_stat.to_csv(
        output_dir / "ic_t_stat.csv",
        index=True,
        encoding="utf-8-sig")
    # Lưu summary
    ic_year_mean.to_csv(
        output_dir / "ic_year_mean.csv",
        index=True,
        encoding="utf-8-sig")
    ic_year_count.to_csv(
        output_dir / "ic_year_count.csv",
        index=True,
        encoding="utf-8-sig")
    grouped = df.groupby("t")
    grouped = grouped[feature_cols].corr(method="spearman", min_periods = 30)
    mean_df = grouped.groupby(level=1).mean()
    mean_df = mean_df.reindex(feature_cols)
    """