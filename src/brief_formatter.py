"""
brief_formatter.py
Formats market data + headlines into the Vantage brief (Telegram Markdown).
"""

from datetime import datetime, timezone
from typing import Optional
from .market_data import get_mag7_top, get_sector_performance, MAG7, SECTOR_NAMES


def _fmt_price(val, decimals=2) -> str:
    if val is None:
        return "N/A"
    return f"{val:,.{decimals}f}"


def _fmt_pct(val) -> str:
    if val is None:
        return "N/A"
    sign = "+" if val >= 0 else ""
    return f"{sign}{val:.2f}%"


def _fmt_bp(val) -> str:
    if val is None:
        return "N/A"
    sign = "+" if val >= 0 else ""
    return f"{sign}{val:.1f} bp"


def _arrow(val) -> str:
    if val is None:
        return ""
    return "▲" if val >= 0 else "▼"


def _headline_block(articles: list, max_items: int = 10) -> str:
    if not articles:
        return "_No headlines available._\n"
    lines = []
    for a in articles[:max_items]:
        title  = a.get("title", "").strip().rstrip(".")
        url    = a.get("url", "")
        source = a.get("source", "")
        if url:
            lines.append(f"• {title}: [{source}]({url})")
        else:
            lines.append(f"• {title} — {source}")
    return "\n".join(lines)


def _equities_block(data: dict) -> str:
    d = data
    mag7_top = get_mag7_top(d)
    sectors  = get_sector_performance(d)
    best_s   = sectors[0]  if sectors else {}
    worst_s  = sectors[-1] if sectors else {}

    return (
        f"*— EQUITIES —*\n"
        f"S&P 500:   `{_fmt_price(d['SPX']['price'])}` {_arrow(d['SPX']['change_pct'])} `{_fmt_pct(d['SPX']['change_pct'])}`\n"
        f"Nasdaq:    `{_fmt_price(d['NDX']['price'])}` {_arrow(d['NDX']['change_pct'])} `{_fmt_pct(d['NDX']['change_pct'])}`\n"
        f"Dow Jones: `{_fmt_price(d['DJI']['price'])}` {_arrow(d['DJI']['change_pct'])} `{_fmt_pct(d['DJI']['change_pct'])}`\n"
        f"VIX:       `{_fmt_price(d['VIX']['price'])}` {_arrow(d['VIX']['change_pct'])} `{_fmt_pct(d['VIX']['change_pct'])}`\n"
        f"Best Sector:  {best_s.get('name','N/A')} `{_fmt_pct(best_s.get('change_pct'))}`\n"
        f"Worst Sector: {worst_s.get('name','N/A')} `{_fmt_pct(worst_s.get('change_pct'))}`\n"
        f"Top MAG7:  {mag7_top.get('ticker','N/A')} `{_fmt_pct(mag7_top.get('change_pct'))}`\n"
        f"Stoxx 600: `{_fmt_price(d['STOXX']['price'])}` {_arrow(d['STOXX']['change_pct'])} `{_fmt_pct(d['STOXX']['change_pct'])}`\n"
        f"Nikkei:    `{_fmt_price(d['NKY']['price'])}` {_arrow(d['NKY']['change_pct'])} `{_fmt_pct(d['NKY']['change_pct'])}`\n"
        f"HSCEI:     `{_fmt_price(d['HSCEI']['price'])}` {_arrow(d['HSCEI']['change_pct'])} `{_fmt_pct(d['HSCEI']['change_pct'])}`\n"
        f"KOSPI:     `{_fmt_price(d['KOSPI']['price'])}` {_arrow(d['KOSPI']['change_pct'])} `{_fmt_pct(d['KOSPI']['change_pct'])}`"
    )


def _futures_block(data: dict) -> str:
    d = data
    return (
        f"*— FUTURES —*\n"
        f"ES (S&P E-mini): `{_fmt_price(d['ES']['price'])}` {_arrow(d['ES']['change_pct'])} `{_fmt_pct(d['ES']['change_pct'])}`\n"
        f"NQ (Nasdaq E-mini): `{_fmt_price(d['NQ']['price'])}` {_arrow(d['NQ']['change_pct'])} `{_fmt_pct(d['NQ']['change_pct'])}`"
    )


def _fx_block(data: dict) -> str:
    d = data
    return (
        f"*— FX —*\n"
        f"EUR/USD: `{_fmt_price(d['EURUSD']['price'], 4)}` {_arrow(d['EURUSD']['change_pct'])} `{_fmt_pct(d['EURUSD']['change_pct'])}`\n"
        f"DXY:     `{_fmt_price(d['DXY']['price'])}` {_arrow(d['DXY']['change_pct'])} `{_fmt_pct(d['DXY']['change_pct'])}`\n"
        f"USD/JPY: `{_fmt_price(d['USDJPY']['price'])}` {_arrow(d['USDJPY']['change_pct'])} `{_fmt_pct(d['USDJPY']['change_pct'])}`"
    )


def _rates_block(data: dict) -> str:
    d = data
    return (
        f"*— RATES —*\n"
        f"US 10Y:   `{_fmt_price(d['US10Y']['price'])}%` `{_fmt_bp(d['US10Y'].get('change_bp'))}`\n"
        f"US 2Y:    `{_fmt_price(d['US2Y']['price'])}%` `{_fmt_bp(d['US2Y'].get('change_bp'))}`\n"
        f"Bund 10Y: `{_fmt_price(d['BUND10Y']['price'])}%` `{_fmt_bp(d['BUND10Y'].get('change_bp'))}`"
    )


def _commodities_block(data: dict) -> str:
    d = data
    return (
        f"*— COMMODITIES —*\n"
        f"Gold:   `${_fmt_price(d['GOLD']['price'])}` {_arrow(d['GOLD']['change_pct'])} `{_fmt_pct(d['GOLD']['change_pct'])}`\n"
        f"Silver: `${_fmt_price(d['SILVER']['price'])}` {_arrow(d['SILVER']['change_pct'])} `{_fmt_pct(d['SILVER']['change_pct'])}`\n"
        f"WTI:    `${_fmt_price(d['WTI']['price'])}` {_arrow(d['WTI']['change_pct'])} `{_fmt_pct(d['WTI']['change_pct'])}`"
    )


def _crypto_block(data: dict) -> str:
    d = data
    return (
        f"*— CRYPTO —*\n"
        f"BTC: `${_fmt_price(d['BTC']['price'])}` {_arrow(d['BTC']['change_pct'])} `{_fmt_pct(d['BTC']['change_pct'])}`\n"
        f"ETH: `${_fmt_price(d['ETH']['price'])}` {_arrow(d['ETH']['change_pct'])} `{_fmt_pct(d['ETH']['change_pct'])}`"
    )


def format_morning_pulse(data: dict, articles: list, ts: Optional[str] = None) -> str:
    if ts is None:
        ts = datetime.now(timezone.utc).strftime("%a %d %b %Y — %H:%M UTC")

    sections = [
        f"🌅 *MORNING PULSE* — {ts}",
        "━━━━━━━━━━━━━━━━━━━━━━",
        "*📰 Top News*",
        _headline_block(articles),
        "━━━━━━━━━━━━━━━━━━━━━━",
        "*📊 Market Snapshot*",
        _equities_block(data),
        "",
        _futures_block(data),
        "",
        _fx_block(data),
        "",
        _rates_block(data),
        "",
        _commodities_block(data),
        "",
        _crypto_block(data),
    ]
    return "\n".join(sections)


def format_evening_recap(data: dict, articles: list, ts: Optional[str] = None) -> str:
    if ts is None:
        ts = datetime.now(timezone.utc).strftime("%a %d %b %Y — %H:%M UTC")

    sections = [
        f"🌙 *EVENING RECAP* — {ts}",
        "━━━━━━━━━━━━━━━━━━━━━━",
        "*📰 Top News*",
        _headline_block(articles),
        "━━━━━━━━━━━━━━━━━━━━━━",
        "*📊 Market Snapshot*",
        _equities_block(data),
        "",
        _futures_block(data),
        "",
        _fx_block(data),
        "",
        _rates_block(data),
        "",
        _commodities_block(data),
        "",
        _crypto_block(data),
    ]
    return "\n".join(sections)
