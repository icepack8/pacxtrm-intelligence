import xml.etree.ElementTree as ET
from datetime import datetime
from urllib.parse import quote
import requests

GLOBAL_RSS = "https://cointelegraph.com/rss"
LOCAL_ID_RSS = (
    "https://news.google.com/rss/search?"
    "q=kripto+OR+OJK+kripto+OR+pajak+kripto+when:1d&hl=id&gl=ID&ceid=ID:id"
)

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; PacxtrmBot/1.0)"}


def fetch_rss_items(url: str, limit: int = 3) -> list[dict]:
    """Ambil berita dari RSS tanpa perlu library tambahan."""
    try:
        res = requests.get(url, headers=HEADERS, timeout=15)
        res.raise_for_status()
        root = ET.fromstring(res.content)
        items = []
        for item in root.findall(".//item")[:limit]:
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            # Bersihkan suffix nama media di Google News jika perlu
            if title and link:
                items.append({"title": title, "link": link})
        return items
    except Exception as e:
        print(f"[crypto_daily_report] RSS error ({url}): {e}")
        return []


def translate_id_to_en(text: str) -> str:
    """Terjemahan ringan ID -> EN via Google Translate endpoint gratis."""
    try:
        url = (
            "https://translate.googleapis.com/translate_a/single"
            f"?client=gtx&sl=id&tl=en&dt=t&q={quote(text)}"
        )
        res = requests.get(url, headers=HEADERS, timeout=10)
        res.raise_for_status()
        data = res.json()
        return "".join(chunk[0] for chunk in data[0] if chunk[0])
    except Exception:
        return ""


def fetch_bybit_campaigns(limit: int = 1) -> list[dict]:
    """Ambil update/campaign terbaru dari API resmi Bybit."""
    url = "https://api.bybit.com/v5/announcements/index?locale=en-US&limit=5"
    try:
        res = requests.get(url, headers=HEADERS, timeout=10).json()
        rows = res.get("result", {}).get("list", [])[:limit]
        return [
            {"exchange": "🟠ByBit", "title": r["title"], "link": r["url"]}
            for r in rows
            if r.get("title") and r.get("url")
        ]
    except Exception:
        return []


def build_crypto_daily_report() -> str:
    today = datetime.now().strftime("%d %b %Y")
    global_news = fetch_rss_items(GLOBAL_RSS, limit=3)
    local_news = fetch_rss_items(LOCAL_ID_RSS, limit=3)
    campaigns = fetch_bybit_campaigns(limit=2)

    lines = [
        "Daily Report",
        f"Date: {today}",
        "",
        "⸻",
        "",
        "1️⃣ Global Crypto News 🌍",
    ]

    if global_news:
        for item in global_news:
            lines.append(f"🔸 {item['title']}\n{item['link']}")
    else:
        lines.append("🔸 N/A")

    lines += ["⸻", "2️⃣ Local Crypto News Indonesia 🇮🇩"]
    if local_news:
        for item in local_news:
            en_title = translate_id_to_en(item["title"])
            if en_title:
                lines.append(f"🔸 {item['title']}\n({en_title})\n{item['link']}")
            else:
                lines.append(f"🔸 {item['title']}\n{item['link']}")
    else:
        lines.append("🔸 N/A")

    lines += [
        "⸻",
        "3️⃣ Discussion in Community",
        "🔸 Users are actively discussing BTC & several altcoin price movement",
        "",
        "⸻",
        "4️⃣ Competitor Campaigns / Product Update",
        "",
    ]

    if campaigns:
        for c in campaigns:
            lines.append(f"👀 {c['exchange']}: {c['title']}\n{c['link']}\n")
    else:
        lines.append("🔸 N/A")

    lines += [
        "⸻",
        "5️⃣ Binance Product Feedback",
        "🔸 N/A",
        "",
        "⸻",
        "6️⃣ Binance Community Feedback",
        "🔸 N/A",
        "",
        "⸻",
        "7️⃣ Crypto Community Discussion",
        "🔸 N/A",
        "⸻",
        "8️⃣ Social Trend (TikTok, Twitter,… etc.)",
        "🔸 N/A",
    ]

    return "\n".join(lines)
