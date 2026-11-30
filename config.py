label_col = "label_5d"
data_path = "data/data.parquet"

MODEL_FEATURES = [
    # 3 feature stable
    "close_ma5", #ic stable, 
    "hlrange_returns_day",
    # đại diện các nhóm trùng lặp, chờ stage 3
    "signal_norm",
    # feature đứng riêng
    #"return_ma_volatility_20day",
    "return_volume_ratio_5day",
    #"adx",
    "adx_pos",
]