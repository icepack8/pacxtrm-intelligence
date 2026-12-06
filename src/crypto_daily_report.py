import html
import re
import time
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

# Daftar akun X terverifikasi
FOREIGN_EXCHANGES = [
    {"label": "🔵BingX",  "handle": "BingXOfficial"},
    {"label": "⚫OKX",    "handle": "okx"},
    {"label": "🟢Bitget", "handle": "bitget"},
    {"label": "🔷MEXC",   "handle": "MEXC_CST"},
]

LOCAL_ID_EXCHANGES = [
    {"label": "🟦Indodax", "handle": "indodax"},
    {"label": "🟨Triv",    "handle": "TrivExchange"},
    {"label": "🟪OSL",     "handle": "OSL_ID"},
    {"label": "⬜Pintu",   "handle": "PintuID"},
]

# Prioritas feed X gratis (FxTwitter utama + fallback mirror Nitter)
X_RSS_ENDPOINTS = [
    "https://fxtwitter.com/{handle}/feed.xml?count=10&safe=1",
    "https://nitter.kareem.one/{handle}/rss",
    "https://nitter.meowing.monster/{handle}/rss",
    "https://shitter.thepixora.com/{handle}/rss",
]

CAMPAIGN_KEYWORDS = (
    # English
    "usdt", "reward", "campaign", "prize", "event", "airdrop", "compete",
    "competition", "win", "bonus", "launchpool", "launchpad", "promo",
    "giveaway", "pool", "hub", "kickstarter", "candybomb", "listing",
    "new feature", "product", "update", "launch", "earn", "staking",
    # Indonesia
    "hadiah", "kompetisi", "fitur", "cashback", "undian", "bagi-bagi",
    "gratis", "diskon", "baru", "rilis", "trading", "koin baru", "token baru",
)


def _clean_url(url: str) -> str:
    """Buang parameter tracking utm_ agar link berita lebih rapi."""
    if "utm_" in url:
        return url.split("?")[0]
    return url


def _clean_gnews_title(title: str) -> str:
    """Buang nama media di belakang tanda ' - ' dari judul Google News."""
    if " - " in title:
        return title.rsplit(" - ", 1)[0].strip()
    return title.strip()


def _clean_tweet_text(raw: str, max_len: int = 160) -> str:
    """Bersihkan tag HTML, link mentah t.co, dan spasi berlebih dari isi tweet."""
    if not raw:
        return ""
    text = re.sub(r"<br\s*/?>", " ", raw, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_len:
        text = text[: max_len - 1].rsplit(" ", 1)[0] + "…"
    return text


def _normalize_x_url(url: str, handle: str) -> str:
    """Ubah link mirror (fxtwitter/nitter/twitter) menjadi link x.com bersih."""
    match = re.search(r"/([^/]+/status/\d+)", url)
    if match:
        return f"https://x.com/{match.group(1)}"
    return f"https://x.com/{handle}"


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


def fetch_x_latest_update(label: str, handle: str, limit: int = 1) -> list[dict]:
    """Ambil postingan campaign/update terbaru dari akun X via RSS gratis."""
    raw_posts = []

    for template in X_RSS_ENDPOINTS:
        feed_url = template.format(handle=handle)
        try:
            res = requests.get(feed_url, headers=HEADERS, timeout=12)
            if res.status_code != 200 or b"<item>" not in res.content:
                continue

            root = ET.fromstring(res.content)
            for item in root.findall(".//item")[:10]:
                raw_title = (item.findtext("title") or "").strip()
                raw_desc = (item.findtext("description") or "").strip()
                raw_link = (item.findtext("link") or item.findtext("guid") or "").strip()

                # Lewati retweet dan reply agar hanya ambil pengumuman asli akun
                lower_title = raw_title.lower()
                if (
                    lower_title.startswith("rt by ")
                    or lower_title.startswith("rt @")
                    or lower_title.startswith("r to @")
                    or lower_title.startswith("re @")
                ):
                    continue

                clean_title = _clean_tweet_text(raw_title)
                clean_desc = _clean_tweet_text(raw_desc)
                # Pilih deskripsi jika judul terlalu pendek / cuma nama akun
                text = clean_desc if (len(clean_title) < 25 and clean_desc) else (clean_title or clean_desc)

                if text and raw_link:
                    raw_posts.append({
                        "exchange": label,
                        "title": text,
                        "link": _normalize_x_url(raw_link, handle),
                    })

            if raw_posts:
                break
        except Exception as e:
            print(f"[crypto_daily_report] X feed error ({handle} via {feed_url}): {e}")

    if not raw_posts:
        return []

    # Prioritaskan tweet yang mengandung kata kunci campaign/product update
    prioritized = [
        p for p in raw_posts
        if any(kw in p["title"].lower() for kw in CAMPAIGN_KEYWORDS)
    ]
    selected = prioritized if prioritized else raw_posts
    return selected[:limit]


def fetch_exchange_group(exchanges: list[dict], per_exchange: int = 1) -> list[dict]:
    results = []
    for ex in exchanges:
        posts = fetch_x_latest_update(ex["label"], ex["handle"], limit=per_exchange)
        results.extend(posts)
        time.sleep(0.5)  # jeda singkat agar tidak kena rate-limit
    return results


def build_crypto_daily_report() -> str:
    today = datetime.now().strftime("%d %b %Y")
    global_news = fetch_rss_items(GLOBAL_RSS, limit=3)
    local_news = fetch_rss_items(LOCAL_ID_RSS, limit=3, strip_source=True)
    foreign_campaigns = fetch_exchange_group(FOREIGN_EXCHANGES, per_exchange=1)
    local_campaigns = fetch_exchange_group(LOCAL_ID_EXCHANGES, per_exchange=1)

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

    if foreign_campaigns or local_campaigns:
        if foreign_campaigns:
            lines.append("🌐 Global Exchanges")
            for c in foreign_campaigns:
                lines.append(f"👀 {c['exchange']}: {c['title']}\n{c['link']}\n")
        if local_campaigns:
            lines.append("🇮🇩 Local Exchanges Indonesia")
            for c in local_campaigns:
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
