"""
market_data.py
Fetches live prices and changes for all assets in the Vantage brief.
Uses yfinance. No API key required.
"""

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional


TICKERS = {
    # Equities
    "SPX":    "^GSPC",
    "NDX":    "^NDX",
    "DJI":    "^DJI",
    "VIX":    "^VIX",
    "STOXX":  "^STOXX",
    "NKY":    "^N225",
    "HSCEI":  "^HSCE",
    "KOSPI":  "^KS11",
    # Futures
    "ES":     "ES=F",
    "NQ":     "NQ=F",
    # FX
    "EURUSD": "EURUSD=X",
    "DXY":    "DX-Y.NYB",
    "USDJPY": "JPY=X",
    # Rates (yields as %)
    "US10Y":  "^TNX",
    "US2Y":   "^IRX",
    "BUND10Y": "^EXXY",   # may be unavailable — handled gracefully
    # Commodities
    "GOLD":   "GC=F",
    "SILVER": "SI=F",
    "WTI":    "CL=F",
    # Crypto
    "BTC":    "BTC-USD",
    "ETH":    "ETH-USD",
    # MAG7
    "AAPL":   "AAPL",
    "MSFT":   "MSFT",
    "NVDA":   "NVDA",
    "GOOGL":  "GOOGL",
    "AMZN":   "AMZN",
    "META":   "META",
    "TSLA":   "TSLA",
    # Sectors (SPDR ETFs)
    "XLE":    "XLE",
    "XLK":    "XLK",
    "XLF":    "XLF",
    "XLV":    "XLV",
    "XLI":    "XLI",
    "XLY":    "XLY",
    "XLP":    "XLP",
    "XLB":    "XLB",
    "XLU":    "XLU",
    "XLRE":   "XLRE",
    "XLC":    "XLC",
}

SECTOR_NAMES = {
    "XLE":  "Energy",
    "XLK":  "Technology",
    "XLF":  "Financials",
    "XLV":  "Health Care",
    "XLI":  "Industrials",
    "XLY":  "Consumer Discretionary",
    "XLP":  "Consumer Staples",
    "XLB":  "Materials",
    "XLU":  "Utilities",
    "XLRE": "Real Estate",
    "XLC":  "Communication Services",
}

MAG7 = ["AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA"]


def _pct_change(current: float, prev: float) -> Optional[float]:
    if prev and prev != 0:
        return ((current - prev) / abs(prev)) * 100
    return None


def _bp_change(current: float, prev: float) -> Optional[float]:
    """Basis point change for yields."""
    if prev is not None and current is not None:
        return round((current - prev) * 100, 1)
    return None


def fetch_all() -> dict:
    """
    Fetch all tickers and return a dict of:
      { "SPX": {"price": 5123.45, "change_pct": 0.45, "prev_close": 5100.0}, ... }
    Returns N/A sentinel for any failed fetch.
    """
    all_yf = list(set(TICKERS.values()))
    raw = yf.download(
        tickers=all_yf,
        period="5d",
        interval="1d",
        auto_adjust=True,
        progress=False,
        threads=True,
    )

    results = {}
    close = raw["Close"] if "Close" in raw else raw

    for label, yf_ticker in TICKERS.items():
        try:
            if yf_ticker not in close.columns:
                results[label] = {"price": None, "change_pct": None, "prev_close": None}
                continue
            series = close[yf_ticker].dropna()
            if len(series) < 2:
                results[label] = {"price": None, "change_pct": None, "prev_close": None}
                continue
            current = float(series.iloc[-1])
            prev    = float(series.iloc[-2])
            results[label] = {
                "price":      round(current, 4 if "USD" in yf_ticker or yf_ticker.startswith("JP") else 2),
                "change_pct": round(_pct_change(current, prev), 2),
                "prev_close": round(prev, 2),
            }
        except Exception:
            results[label] = {"price": None, "change_pct": None, "prev_close": None}

    # Compute basis point changes for rates
    for rate_label in ["US10Y", "US2Y", "BUND10Y"]:
        r = results.get(rate_label, {})
        if r.get("price") is not None and r.get("prev_close") is not None:
            r["change_bp"] = _bp_change(r["price"], r["prev_close"])
        else:
            r["change_bp"] = None

    return results


def get_mag7_top(data: dict) -> dict:
    """Return the top MAG7 performer."""
    best = max(MAG7, key=lambda t: data.get(t, {}).get("change_pct") or -999)
    return {"ticker": best, **data.get(best, {})}


def get_sector_performance(data: dict) -> list:
    """Return sectors sorted best → worst by daily % change."""
    sectors = []
    for etf, name in SECTOR_NAMES.items():
        pct = data.get(etf, {}).get("change_pct")
        sectors.append({"etf": etf, "name": name, "change_pct": pct})
    sectors.sort(key=lambda x: x["change_pct"] if x["change_pct"] is not None else -999, reverse=True)
    return sectors
