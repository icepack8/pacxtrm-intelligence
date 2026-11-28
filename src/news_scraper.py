"""
news_scraper.py
Fetches top financial & crypto headlines from NewsAPI (primary) with
reliable multi-source RSS fallback (CNBC, Google News, Cointelegraph).
Returns a list of headline dicts.
"""

import os
import requests
from datetime import datetime, timedelta, timezone
import xml.etree.ElementTree as ET


NEWSAPI_KEY = os.getenv("NEWSAPI_KEY", "")

NEWSAPI_URL = "https://newsapi.org/v2/everything"

FALLBACK_RSS_FEEDS = [
    ("CNBC", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114"),
    ("Cointelegraph", "https://cointelegraph.com/rss"),
    ("Google News", "https://news.google.com/rss/search?q=Fed+OR+Nvidia+OR+Bitcoin+OR+markets+when:1d&hl=en-US&gl=US&ceid=US:en"),
]

# High-signal financial search terms
NEWSAPI_QUERY = (
    "Fed OR ECB OR inflation OR GDP OR CPI OR tariffs OR OPEC OR "
    "Ukraine OR Iran OR China Taiwan OR Nvidia OR Bitcoin OR treasury"
)


def _hours_ago(hours: int) -> str:
    dt = datetime.now(timezone.utc) - timedelta(hours=hours)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _fetch_newsapi(hours: int = 12, max_results: int = 20) -> list:
    """Fetch from NewsAPI. Requires NEWSAPI_KEY env var."""
    if not NEWSAPI_KEY:
        return []
    try:
        resp = requests.get(
            NEWSAPI_URL,
            params={
                "q":        NEWSAPI_QUERY,
                "from":     _hours_ago(max(hours, 24)),
                "sortBy":   "relevancy",
                "pageSize": max_results,
                "language": "en",
                "apiKey":   NEWSAPI_KEY,
            },
            timeout=15,
        )
        resp.raise_for_status()
        articles = resp.json().get("articles", [])
        return [
            {
                "title":       a.get("title", ""),
                "description": a.get("description", ""),
                "url":         a.get("url", ""),
                "source":      a.get("source", {}).get("name", ""),
                "published":   a.get("publishedAt", ""),
            }
            for a in articles
            if a.get("title") and "[Removed]" not in a.get("title", "")
        ]
    except Exception as e:
        print(f"[news_scraper] NewsAPI error: {e}")
        return []


def _fetch_fallback_rss(max_results: int = 15) -> list:
    """Fallback: parse active financial & crypto RSS feeds."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; VantageBrief/1.0)"}
    results = []
    per_feed = max(3, max_results // len(FALLBACK_RSS_FEEDS))

    for source_name, feed_url in FALLBACK_RSS_FEEDS:
        try:
            resp = requests.get(feed_url, headers=headers, timeout=15)
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
            items = root.findall(".//item")[:per_feed]
            for item in items:
                title = (item.findtext("title") or "").strip()
                link  = (item.findtext("link") or "").strip()
                desc  = (item.findtext("description") or "").strip()
                pub   = (item.findtext("pubDate") or "").strip()
                if title and link:
                    results.append({
                        "title":       title,
                        "description": desc,
                        "url":         link,
                        "source":      source_name,
                        "published":   pub,
                    })
        except Exception as e:
            print(f"[news_scraper] RSS error ({source_name}): {e}")

    return results[:max_results]


def fetch_headlines(hours: int = 12, max_results: int = 20) -> list:
    """
    Fetch headlines from the past `hours` hours.
    Uses NewsAPI if key is available, falls back to active RSS feeds.
    Returns list of { title, description, url, source, published }.
    """
    articles = _fetch_newsapi(hours=hours, max_results=max_results)
    if not articles:
        print("[news_scraper] Falling back to CNBC / Cointelegraph / Google News RSS")
        articles = _fetch_fallback_rss(max_results=max_results)
    return articles
