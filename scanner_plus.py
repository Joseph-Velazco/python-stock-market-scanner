import os
import json
from datetime import datetime

import yfinance as yf
import pandas as pd


# -----------------------
# SETTINGS
# -----------------------
TICKERS = ["TSLA", "NVDA", "SPY", "AVGO"]
PERIOD = "1y"
RSI_LIMIT = 70
USE_SMA200 = True
USE_VOLUME_FILTER = True

RESULTS_CSV = "scan_results.csv"
LEADERBOARD_CSV = "scan_leaderboard.csv"
DAILY_LOG_CSV = "daily_scan_log.csv"
STATE_JSON = "last_scan_state.json"


# -----------------------
# HELPERS
# -----------------------
def compute_rsi(close, length=14):
    delta = close.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    avg_gain = gain.rolling(length).mean()
    avg_loss = loss.rolling(length).mean()

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def safe_item(x):
    if x is None:
        return None

    if isinstance(x, pd.Series):
        if len(x) == 0:
            return None
        x = x.iloc[0]

    if pd.isna(x):
        return None

    try:
        return x.item()
    except Exception:
        return float(x)


def load_last_state():
    if os.path.exists(STATE_JSON):
        with open(STATE_JSON, "r") as f:
            return json.load(f)
    return {}


def save_state(state):
    with open(STATE_JSON, "w") as f:
        json.dump(state, f, indent=2)


def explain(sma20, sma50, rsi, sma200_ok, volume_ok):
    reasons = []

    reasons.append("Trend UP" if sma20 > sma50 else "Trend DOWN")
    reasons.append("RSI OK" if rsi < RSI_LIMIT else "RSI HIGH")

    if USE_SMA200:
        reasons.append("Above SMA200" if sma200_ok else "Below SMA200")

    if USE_VOLUME_FILTER:
        reasons.append("Volume OK" if volume_ok else "Volume LOW")

    return " | ".join(reasons)


# -----------------------
# SCAN ONE STOCK
# -----------------------
def scan_ticker(ticker):
    data = yf.download(ticker, period=PERIOD, progress=False)

    if data is None or data.empty:
        return None

    # Flatten columns if needed
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = [c[0] for c in data.columns]

    data["SMA_20"] = data["Close"].rolling(20).mean()
    data["SMA_50"] = data["Close"].rolling(50).mean()
    data["RSI"] = compute_rsi(data["Close"])

    if USE_SMA200:
        data["SMA_200"] = data["Close"].rolling(200).mean()

    data["VOL_AVG_20"] = data["Volume"].rolling(20).mean()

    latest = data.iloc[-1]

    close = safe_item(latest["Close"])
    sma20 = safe_item(latest["SMA_20"])
    sma50 = safe_item(latest["SMA_50"])
    rsi = safe_item(latest["RSI"])
    volume = safe_item(latest["Volume"])
    vol_avg = safe_item(latest["VOL_AVG_20"])

    if None in (close, sma20, sma50, rsi):
        return None

    sma200_val = None
    sma200_ok = True
    if USE_SMA200:
        sma200_val = safe_item(latest.get("SMA_200"))
        sma200_ok = sma200_val is not None and close > sma200_val

    volume_ok = True
    if USE_VOLUME_FILTER:
        volume_ok = volume is not None and vol_avg is not None and volume >= vol_avg

    buy = (sma20 > sma50) and (rsi < RSI_LIMIT)
    if USE_SMA200:
        buy = buy and sma200_ok
    if USE_VOLUME_FILTER:
        buy = buy and volume_ok

    status = "BUY" if buy else "NO BUY"
    strength = (sma20 - sma50) / sma50 if sma50 != 0 else 0

    return {
        "Ticker": ticker,
        "Close": round(close, 2),
        "SMA20": round(sma20, 2),
        "SMA50": round(sma50, 2),
        "RSI": round(rsi, 2),
        "SMA200": round(sma200_val, 2) if sma200_val else None,
        "Volume": int(volume) if volume else None,
        "VolAvg20": int(vol_avg) if vol_avg else None,
        "Status": status,
        "Strength": round(strength, 6),
        "Why": explain(sma20, sma50, rsi, sma200_ok, volume_ok),
    }


# -----------------------
# MAIN
# -----------------------
def main():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    last_state = load_last_state()
    new_state = {}

    results = []
    alerts = []

    for t in TICKERS:
        row = scan_ticker(t)
        if row is None:
            continue

        results.append(row)

        prev = last_state.get(t, {}).get("Status")
        curr = row["Status"]
        new_state[t] = {"Status": curr, "Time": now}

        if prev and prev != curr:
            alerts.append(f"{t}: {prev} → {curr}")

    if not results:
        print("No results (data unavailable).")
        return

    df = pd.DataFrame(results)

    df.to_csv(RESULTS_CSV, index=False)

    df["Rank"] = df["Status"].apply(lambda x: 0 if x == "BUY" else 1)
    df = df.sort_values(["Rank", "Strength"], ascending=[True, False]).drop(columns="Rank")
    df.to_csv(LEADERBOARD_CSV, index=False)

    log = df.copy()
    log.insert(0, "RunTime", now)
    log.to_csv(DAILY_LOG_CSV, mode="a", index=False, header=not os.path.exists(DAILY_LOG_CSV))

    print(f"\n=== SCAN RESULTS ({now}) ===")
    for _, r in df.iterrows():
        print(f"\n{r['Ticker']}")
        print(f"Close: {r['Close']}")
        print(f"SMA20: {r['SMA20']} | SMA50: {r['SMA50']} | RSI: {r['RSI']}")
        if USE_SMA200:
            print(f"SMA200: {r['SMA200']}")
        if USE_VOLUME_FILTER:
            print(f"Volume: {r['Volume']} | Avg20: {r['VolAvg20']}")
        print(f"STATUS: {r['Status']}")
        print(f"WHY: {r['Why']}")
        print(f"Strength: {r['Strength']}")

    print("\n=== ALERTS ===")
    print("\n".join(alerts) if alerts else "No status changes.")

    save_state(new_state)
    print("\nSaved files:")
    print(RESULTS_CSV, LEADERBOARD_CSV, DAILY_LOG_CSV)


if __name__ == "__main__":
    main()
