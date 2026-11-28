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

CAMPAIGN_KEYWORDS = (
    "usdt", "reward", "campaign", "prize", "event", "airdrop",
    "compete", "competition", "win", "bonus", "launchpool", "promo",
    "trade", "giveaway", "pool", "hub",
)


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


def _pick_campaigns(items: list[dict], limit: int = 1) -> list[dict]:
    """Prioritaskan judul yang mengandung kata kunci campaign/reward."""
    prioritized = [
        item for item in items
        if any(kw in item["title"].lower() for kw in CAMPAIGN_KEYWORDS)
    ]
    selected = prioritized if prioritized else items
    return selected[:limit]


def _fetch_exchange_rss_fallback(exchange_label: str, query_name: str, limit: int = 1) -> list[dict]:
    """Fallback RSS untuk exchange jika API publik diblokir/kosong."""
    url = (
        "https://news.google.com/rss/search?"
        f"q={quote(query_name)}+(campaign+OR+reward+OR+USDT+OR+airdrop+OR+launchpool+OR+event)+when:3d"
        "&hl=en-US&gl=US&ceid=US:en"
    )
    items = fetch_rss_items(url, limit=limit)
    return [
        {"exchange": exchange_label, "title": i["title"], "link": i["link"]}
        for i in items
    ]


def fetch_bybit_campaigns(limit: int = 1) -> list[dict]:
    """Ambil campaign/update resmi dari API Bybit v5."""
    url = "https://api.bybit.com/v5/announcements/index?locale=en-US&limit=10"
    try:
        res = requests.get(url, headers=HEADERS, timeout=10).json()
        rows = res.get("result", {}).get("list", [])
        items = [
            {"exchange": "🟠ByBit", "title": r["title"], "link": r["url"]}
            for r in rows
            if r.get("title") and r.get("url")
        ]
        return _pick_campaigns(items, limit=limit)
    except Exception as e:
        print(f"[crypto_daily_report] Bybit error: {e}")
        return _fetch_exchange_rss_fallback("🟠ByBit", "Bybit", limit=limit)


def fetch_okx_campaigns(limit: int = 1) -> list[dict]:
    """Ambil campaign/update resmi dari API OKX v5."""
    url = "https://www.okx.com/api/v5/support/announcements"
    try:
        res = requests.get(url, headers=HEADERS, timeout=10).json()
        data = res.get("data", [])
        details = data[0].get("details", []) if data else []
        items = [
            {"exchange": "⚫OKX", "title": r["title"], "link": r["url"]}
            for r in details
            if r.get("title") and r.get("url")
        ]
        picked = _pick_campaigns(items, limit=limit)
        if picked:
            return picked
    except Exception as e:
        print(f"[crypto_daily_report] OKX error: {e}")
    return _fetch_exchange_rss_fallback("⚫OKX", "OKX", limit=limit)


def fetch_bitget_campaigns(limit: int = 1) -> list[dict]:
    """Ambil campaign/update resmi dari API Bitget v2."""
    url = "https://api.bitget.com/api/v2/public/annoucements?language=en_US&annType=competitions"
    try:
        res = requests.get(url, headers=HEADERS, timeout=10).json()
        rows = res.get("data", [])
        items = [
            {"exchange": "🟢Bitget", "title": r["annTitle"], "link": r["annUrl"]}
            for r in rows
            if r.get("annTitle") and r.get("annUrl")
        ]
        picked = _pick_campaigns(items, limit=limit)
        if picked:
            return picked
    except Exception as e:
        print(f"[crypto_daily_report] Bitget error: {e}")
    return _fetch_exchange_rss_fallback("🟢Bitget", "Bitget", limit=limit)


def fetch_mexc_campaigns(limit: int = 1) -> list[dict]:
    """Ambil campaign/event MEXC via Google News RSS (bebas blokir Cloudflare)."""
    return _fetch_exchange_rss_fallback("🔵MEXC", "MEXC", limit=limit)


def fetch_all_competitor_campaigns() -> list[dict]:
    campaigns = []
    campaigns.extend(fetch_bybit_campaigns(limit=1))
    campaigns.extend(fetch_mexc_campaigns(limit=1))
    campaigns.extend(fetch_okx_campaigns(limit=1))
    campaigns.extend(fetch_bitget_campaigns(limit=1))
    return campaigns


def build_crypto_daily_report() -> str:
    today = datetime.now().strftime("%d %b %Y")
    global_news = fetch_rss_items(GLOBAL_RSS, limit=3)
    local_news = fetch_rss_items(LOCAL_ID_RSS, limit=3)
    campaigns = fetch_all_competitor_campaigns()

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
