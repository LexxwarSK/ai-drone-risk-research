"""Download market data (Yahoo Finance) and US fundamentals (SEC EDGAR).

Usage:
    python -m src.fetch_data           # live data
    python -m src.fetch_data --demo    # synthetic data, for testing without internet
"""
import argparse
import re
import sys

import numpy as np
import pandas as pd
import requests

from config import (BENCHMARKS, DATA_DIR, FX_TICKER, SEC_CIK, SEC_USER_AGENT,
                    START_DATE, STOCKS)

ALL_TICKERS = list(STOCKS) + list(BENCHMARKS) + [FX_TICKER]
DEMO_FLAG = DATA_DIR / "DEMO_DATA"


def fetch_prices(start: str = START_DATE) -> tuple[pd.DataFrame, pd.DataFrame]:
    import yfinance as yf

    raw = yf.download(ALL_TICKERS, start=start, auto_adjust=True, progress=False)
    if raw.empty:
        raise RuntimeError("Yahoo Finance returned no data. Check the internet connection.")
    prices = raw["Close"].dropna(how="all")
    volumes = raw["Volume"].drop(columns=list(BENCHMARKS) + [FX_TICKER], errors="ignore")
    return prices, volumes


def fetch_sec_quarterly_revenue(ticker: str, cik: int) -> pd.DataFrame:
    """Quarterly revenue from the SEC 'companyfacts' XBRL API."""
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
    resp = requests.get(url, headers={"User-Agent": SEC_USER_AGENT}, timeout=30)
    resp.raise_for_status()
    gaap = resp.json()["facts"]["us-gaap"]
    tags = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"]
    rows = []
    for tag in tags:
        for fact in gaap.get(tag, {}).get("units", {}).get("USD", []):
            frame = fact.get("frame", "")
            if re.fullmatch(r"CY\d{4}Q\d", frame):  # single-quarter values only
                rows.append({"ticker": ticker, "quarter": frame, "end": fact["end"],
                             "revenue_m": fact["val"] / 1e6, "tag": tag, "form": fact.get("form")})
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    # keep one value per quarter, preferring the first tag in `tags`
    df["tag_rank"] = df["tag"].map({t: i for i, t in enumerate(tags)})
    df = df.sort_values(["quarter", "tag_rank"]).drop_duplicates("quarter").drop(columns="tag_rank")
    return df.sort_values("end").reset_index(drop=True)


def check_data_quality(prices: pd.DataFrame, threshold: float = 0.5) -> pd.DataFrame:
    """Flag daily moves above `threshold` - often splits, reverse splits or bad ticks."""
    rets = prices.pct_change(fill_method=None)
    flags = rets.where(rets.abs() > threshold).stack().dropna().reset_index()
    flags.columns = ["date", "ticker", "daily_return"]
    return flags


def make_demo_data(start: str = START_DATE, seed: int = 7) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Correlated synthetic prices so the whole pipeline can run offline."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start, pd.Timestamp.today().normalize())
    n = len(dates)
    vols = {"AVAV": 0.55, "KTOS": 0.60, "PARRO.PA": 0.50, "ALDRV.PA": 0.90,
            "^GSPC": 0.17, "^STOXX": 0.15, FX_TICKER: 0.07}
    betas = {"AVAV": 1.4, "KTOS": 1.6, "PARRO.PA": 0.8, "ALDRV.PA": 0.9, "^GSPC": 1.0, "^STOXX": 0.8, FX_TICKER: 0.0}
    start_px = {"AVAV": 150, "KTOS": 20, "PARRO.PA": 3, "ALDRV.PA": 1.5,
                "^GSPC": 4000, "^STOXX": 450, FX_TICKER: 1.07}
    market = rng.standard_t(df=4, size=n) * 0.17 / np.sqrt(252) / np.sqrt(2)
    prices, volumes = {}, {}
    for t in ALL_TICKERS:
        idio_vol = np.sqrt(max(vols[t] ** 2 - (betas[t] * 0.17) ** 2, 0.0004)) / np.sqrt(252)
        r = betas[t] * market + rng.standard_t(df=4, size=n) * idio_vol / np.sqrt(2)
        prices[t] = start_px[t] * np.exp(np.cumsum(r))
        if t in STOCKS:
            volumes[t] = rng.lognormal(mean=12 if STOCKS[t]["region"] == "US" else 10, sigma=0.5, size=n)
    prices = pd.DataFrame(prices, index=dates)
    volumes = pd.DataFrame(volumes, index=dates)
    fundamentals = pd.DataFrame({
        "ticker": ["AVAV"] * 4 + ["KTOS"] * 4,
        "quarter": ["CY2025Q4", "CY2026Q1", "CY2026Q2", "CY2026Q3"] * 2,
        "end": ["2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30"] * 2,
        "revenue_m": [408, 642, 481, 550, 380, 420, 459, 472],
        "tag": "DEMO", "form": "DEMO",
    })
    return prices, volumes, fundamentals


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="generate synthetic data instead of downloading")
    args = parser.parse_args()
    DATA_DIR.mkdir(exist_ok=True)

    if args.demo:
        prices, volumes, fundamentals = make_demo_data()
        DEMO_FLAG.write_text("Synthetic demo data - do not use for conclusions.\n")
        print("DEMO mode: synthetic data written.")
    else:
        prices, volumes = fetch_prices()
        frames = []
        for ticker, cik in SEC_CIK.items():
            try:
                frames.append(fetch_sec_quarterly_revenue(ticker, cik))
            except Exception as exc:  # keep going if SEC is unreachable
                print(f"Warning: SEC data for {ticker} failed: {exc}", file=sys.stderr)
        fundamentals = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        DEMO_FLAG.unlink(missing_ok=True)

    prices.to_csv(DATA_DIR / "prices.csv")
    volumes.to_csv(DATA_DIR / "volumes.csv")
    fundamentals.to_csv(DATA_DIR / "fundamentals_us.csv", index=False)

    flags = check_data_quality(prices)
    flags.to_csv(DATA_DIR / "data_quality_flags.csv", index=False)
    print(f"Prices: {prices.shape[0]} days x {prices.shape[1]} series, "
          f"{prices.index.min():%Y-%m-%d} to {prices.index.max():%Y-%m-%d}")
    print(f"US fundamentals rows: {len(fundamentals)}")
    if len(flags):
        print(f"Data-quality flags (|daily move| > 50%): {len(flags)} - review data/data_quality_flags.csv")


if __name__ == "__main__":
    main()
