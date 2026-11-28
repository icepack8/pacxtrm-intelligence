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
    "giveaway", "pool", "hub", "kickstarter", "candybomb", "fee",
)


def _clean_url(url: str) -> str:
    """Buang parameter tracking utm_ agar link lebih rapi."""
    if "utm_" in url:
        return url.split("?")[0]
    return url


def _clean_gnews_title(title: str) -> str:
    """Buang nama media di belakang tanda ' - ' dari judul Google News."""
    if " - " in title:
        return title.rsplit(" - ", 1)[0].strip()
    return title.strip()


def fetch_rss_items(url: str, limit: int = 3, strip_source: bool = False) -> list[dict]:
    """Ambil berita dari RSS tanpa perlu library tambahan."""
    try:
        res = requests.get(url, headers=HEADERS, timeout=15)
        res.raise_for_status()
        root = ET.fromstring(res.content)
        items = []
        for item in root.findall(".//item")[:limit]:
            title = (item.findtext("title") or "").strip()
            link = _clean_url((item.findtext("link") or "").strip())
            if strip_source:
                title = _clean_gnews_title(title)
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


def _fetch_exchange_rss_fallback(exchange_label: str, custom_query: str, limit: int = 1) -> list[dict]:
    """Fallback RSS dengan query ketat khusus campaign/pengumuman resmi."""
    url = (
        "https://news.google.com/rss/search?"
        f"q={quote(custom_query)}"
        "&hl=en-US&gl=US&ceid=US:en"
    )
    items = fetch_rss_items(url, limit=limit, strip_source=True)
    return [
        {"exchange": exchange_label, "title": i["title"], "link": i["link"]}
        for i in items
    ]


def fetch_bybit_campaigns(limit: int = 1) -> list[dict]:
    url = "https://api.bybit.com/v5/announcements/index?locale=en-US&limit=10"
    try:
        res = requests.get(url, headers=HEADERS, timeout=10).json()
        rows = res.get("result", {}).get("list", [])
        items = [
            {"exchange": "🟠ByBit", "title": r["title"], "link": r["url"]}
            for r in rows
            if r.get("title") and r.get("url")
        ]
        if items:
            return _pick_campaigns(items, limit=limit)
    except Exception as e:
        print(f"[crypto_daily_report] Bybit error: {e}")

    query = (
        'site:announcements.bybit.com ("USDT" OR "prize pool" OR "campaign" OR "launchpool" OR "event") when:7d'
    )
    res = _fetch_exchange_rss_fallback("🟠ByBit", query, limit=limit)
    if res:
        return res
    return _fetch_exchange_rss_fallback(
        "🟠ByBit",
        'Bybit ("prize pool" OR "launchpool" OR "airdrop" OR "trading competition") -hack -lawsuit when:7d',
        limit=limit,
    )


def fetch_okx_campaigns(limit: int = 1) -> list[dict]:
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
    return _fetch_exchange_rss_fallback(
        "⚫OKX",
        'site:okx.com/help ("campaign" OR "USDT" OR "jumpstart" OR "reward") when:7d',
        limit=limit,
    )


def fetch_bitget_campaigns(limit: int = 1) -> list[dict]:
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
    return _fetch_exchange_rss_fallback(
        "🟢Bitget",
        'site:bitget.com/support/articles ("USDT" OR "launchpool" OR "candybomb" OR "campaign" OR "pool") -"How to" when:7d',
        limit=limit,
    )


def fetch_mexc_campaigns(limit: int = 1) -> list[dict]:
    return _fetch_exchange_rss_fallback(
        "🔵MEXC",
        'site:mexc.com/announcements ("USDT" OR "kickstarter" OR "launchpad" OR "airdrop" OR "event") -"Perpetual Contract" when:7d',
        limit=limit,
    )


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
    local_news = fetch_rss_items(LOCAL_ID_RSS, limit=3, strip_source=True)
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
