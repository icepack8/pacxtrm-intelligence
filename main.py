"""
main.py
Entry point for the Vantage Brief pipeline.

Usage:
  python main.py --brief morning    # Morning Pulse + Daily Crypto Report (1x sehari)
  python main.py --brief evening    # Evening Recap only
  python main.py --brief crypto     # Daily Crypto Report only
  python main.py --dry-run          # Print to stdout, don't send

Environment variables required:
  TELEGRAM_BOT_TOKEN   — your Telegram bot token (from @BotFather)
  TELEGRAM_CHAT_ID     — your Telegram user/chat ID
  NEWSAPI_KEY          — NewsAPI.org free tier key (optional, falls back to RSS)
"""

import argparse
import sys
from datetime import datetime, timezone

from src.market_data import fetch_all
from src.news_scraper import fetch_headlines
from src.brief_formatter import format_morning_pulse, format_evening_recap
from src.telegram_sender import send_message
from src.crypto_daily_report import build_crypto_daily_report


def run(brief_type: str, dry_run: bool = False):
    message = None
    crypto_report = None

    if brief_type in ("morning", "evening"):
        print("[vantage] Fetching market data...")
        data = fetch_all()

        hours = 14 if brief_type == "morning" else 12
        print(f"[vantage] Fetching headlines (last {hours}h)...")
        articles = fetch_headlines(hours=hours, max_results=20)
        print(f"[vantage] Got {len(articles)} headlines")

        ts = datetime.now(timezone.utc).strftime("%a %d %b %Y — %H:%M UTC")

        if brief_type == "morning":
            message = format_morning_pulse(data, articles, ts=ts)
        else:
            message = format_evening_recap(data, articles, ts=ts)

    # Kirim Daily Crypto Report 1x sehari (ubah "morning" ke "evening" jika mau dikirim malam saja)
    if brief_type in ("morning", "crypto"):
        print("[vantage] Building Daily Crypto Report...")
        crypto_report = build_crypto_daily_report()

    if dry_run:
        if message:
            print("\n" + "=" * 60)
            print(message)
            print("=" * 60)
        if crypto_report:
            print("\n" + "=" * 60)
            print(crypto_report)
            print("=" * 60)
        print("\n[dry-run] Message NOT sent.")
        return

    ok = True
    if message:
        print("[vantage] Sending market brief to Telegram...")
        ok = send_message(message)

    ok_crypto = True
    if crypto_report:
        print("[vantage] Sending Daily Crypto Report to Telegram...")
        ok_crypto = send_message(crypto_report, parse_mode=None)

    if ok and ok_crypto:
        print(f"[vantage] {brief_type.capitalize()} brief sent successfully.")
    else:
        print("[vantage] Failed to send one or more messages.")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Vantage Brief — automated market intelligence")
    parser.add_argument(
        "--brief",
        choices=["morning", "evening", "crypto"],
        default="morning",
        help="Which brief to run (default: morning)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print brief to stdout without sending",
    )
    args = parser.parse_args()
    run(brief_type=args.brief, dry_run=args.dry_run)
