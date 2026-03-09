"""
news_scraper.py
Fetches top financial headlines from NewsAPI (primary) with
a Reuters RSS fallback. Returns a list of headline dicts.
"""

import os
import requests
from datetime import datetime, timedelta, timezone
from typing import Optional
import xml.etree.ElementTree as ET


NEWSAPI_KEY = os.getenv("NEWSAPI_KEY", "")

NEWSAPI_URL = "https://newsapi.org/v2/everything"
REUTERS_RSS = "https://feeds.reuters.com/reuters/businessNews"

# High-signal financial search terms
NEWSAPI_QUERY = (
    "Fed OR ECB OR inflation OR GDP OR CPI OR tariffs OR OPEC OR "
    "Ukraine OR Iran OR China Taiwan OR Nvidia OR Bitcoin OR treasury"
)

NEWSAPI_SOURCES = (
    "reuters,the-wall-street-journal,financial-times,"
    "bloomberg,axios,cnbc,the-economist"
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
                "from":     _hours_ago(hours),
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


def _fetch_reuters_rss(max_results: int = 15) -> list:
    """Fallback: parse Reuters RSS feed."""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; VantageBrief/1.0)"}
        resp = requests.get(REUTERS_RSS, headers=headers, timeout=15)
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
        items = root.findall(".//item")[:max_results]
        results = []
        for item in items:
            title = item.findtext("title", "").strip()
            link  = item.findtext("link", "").strip()
            desc  = item.findtext("description", "").strip()
            pub   = item.findtext("pubDate", "").strip()
            if title and link:
                results.append({
                    "title":       title,
                    "description": desc,
                    "url":         link,
                    "source":      "Reuters",
                    "published":   pub,
                })
        return results
    except Exception as e:
        print(f"[news_scraper] Reuters RSS error: {e}")
        return []


def fetch_headlines(hours: int = 12, max_results: int = 20) -> list:
    """
    Fetch headlines from the past `hours` hours.
    Uses NewsAPI if key is available, falls back to Reuters RSS.
    Returns list of { title, description, url, source, published }.
    """
    articles = _fetch_newsapi(hours=hours, max_results=max_results)
    if not articles:
        print("[news_scraper] Falling back to Reuters RSS")
        articles = _fetch_reuters_rss(max_results=max_results)
    return articles
