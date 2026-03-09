"""
main.py
Entry point for the Vantage Brief pipeline.

Usage:
  python main.py --brief morning    # Morning Pulse
  python main.py --brief evening    # Evening Recap
  python main.py --dry-run          # Print to stdout, don't send

Environment variables required:
  TELEGRAM_BOT_TOKEN   — your Telegram bot token (from @BotFather)
  TELEGRAM_CHAT_ID     — your Telegram user/chat ID
  NEWSAPI_KEY          — NewsAPI.org free tier key (optional, falls back to Reuters RSS)
"""

import argparse
import sys
from datetime import datetime, timezone

from src.market_data import fetch_all
from src.news_scraper import fetch_headlines
from src.brief_formatter import format_morning_pulse, format_evening_recap
from src.telegram_sender import send_message


def run(brief_type: str, dry_run: bool = False):
    print(f"[vantage] Fetching market data...")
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

    if dry_run:
        print("\n" + "="*60)
        print(message)
        print("="*60)
        print("\n[dry-run] Message NOT sent.")
        return

    print("[vantage] Sending to Telegram...")
    ok = send_message(message)
    if ok:
        print(f"[vantage] {brief_type.capitalize()} brief sent successfully.")
    else:
        print(f"[vantage] Failed to send brief.")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Vantage Brief — automated market intelligence")
    parser.add_argument(
        "--brief",
        choices=["morning", "evening"],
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
