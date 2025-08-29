import pandas as pd

def preprocess_data(df: pd.DataFrame) -> pd.DataFrame:
    """Performs basic preprocessing on the raw data."""
    if df.empty:
        return pd.DataFrame()

    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date")
    df = df.sort_index()

    # Fill missing values if any (e.g., with forward fill or interpolation)
    df = df.ffill()
    df = df.bfill()

    return df

if __name__ == "__main__":
    # Example Usage
    data = {
        "date": pd.to_datetime(["2023-01-01", "2023-01-02", "2023-01-03", "2023-01-05"]),
        "symbol": ["BTC", "BTC", "BTC", "BTC"],
        "close_price": [100, 101, 102, 104],
        "volume": [1000, 1010, 1020, 1040]
    }
    df = pd.DataFrame(data)
    processed_df = preprocess_data(df)
    print(processed_df.head())


