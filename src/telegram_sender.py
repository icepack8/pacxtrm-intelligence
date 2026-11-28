"""
telegram_sender.py
Sends a message to a Telegram chat via Bot API.
Splits long messages automatically (Telegram 4096 char limit).
"""

import os
import requests
from typing import Optional

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "")

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"
MAX_LEN = 4096


def _chunks(text: str, size: int = MAX_LEN) -> list:
    """Split text into chunks of at most `size` characters at newline boundaries."""
    parts = []
    while len(text) > size:
        split_at = text.rfind("\n", 0, size)
        if split_at == -1:
            split_at = size
        parts.append(text[:split_at])
        text = text[split_at:].lstrip("\n")
    parts.append(text)
    return parts


def send_message(
    text: str,
    bot_token: Optional[str] = None,
    chat_id: Optional[str] = None,
    parse_mode: Optional[str] = "Markdown",
) -> bool:
    """
    Send `text` to `chat_id` using the given bot token.
    Falls back to env vars if not provided.
    Returns True if all chunks sent successfully.
    """
    token = bot_token or TELEGRAM_BOT_TOKEN
    cid   = chat_id   or TELEGRAM_CHAT_ID

    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN secret is not set in GitHub repo settings")
    if not cid:
        raise ValueError("TELEGRAM_CHAT_ID secret is not set in GitHub repo settings")

    url     = TELEGRAM_API.format(token=token)
    success = True

    for chunk in _chunks(text):
        payload = {
            "chat_id":                  cid,
            "text":                     chunk,
            "disable_web_page_preview": True,
        }
        if parse_mode:
            payload["parse_mode"] = parse_mode
        try:
            resp = requests.post(url, json=payload, timeout=15)
            resp.raise_for_status()
            result = resp.json()
            if not result.get("ok"):
                print(f"[telegram] API error: {result}")
                success = False
        except Exception as e:
            print(f"[telegram] Send error: {e}")
            success = False

    return success
