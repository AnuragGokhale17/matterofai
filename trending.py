"""
trending.py — Fetch trending AI topics from multiple sources.
Injects real-time context into the LLM prompt so posts cover
what's actually happening in AI right now.
"""

import re
import json
import xml.etree.ElementTree as ET
from urllib.request import urlopen, Request
from urllib.error import URLError
from datetime import datetime


# ── Sources ──────────────────────────────────────────────────

def fetch_google_news_ai() -> list[dict]:
    """Parse Google News RSS for AI/ML headlines."""
    url = "https://news.google.com/rss/search?q=artificial+intelligence+OR+machine+learning&hl=en-US&gl=US&ceid=US:en"
    try:
        req = Request(url, headers={"User-Agent": "matterofai-bot/1.0"})
        with urlopen(req, timeout=10) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        items = []
        for item in root.findall(".//item")[:10]:
            title = item.findtext("title", "")
            # Google News appends " - Source" — strip it
            title = re.sub(r"\s*-\s*[^-]+$", "", title).strip()
            pub_date = item.findtext("pubDate", "")
            items.append({"title": title, "source": "Google News", "date": pub_date})
        return items
    except Exception as e:
        print(f"  ⚠️  Google News fetch failed: {e}")
        return []


def fetch_reddit_ai() -> list[dict]:
    """Top posts from r/MachineLearning and r/artificial (Atom RSS feed to bypass JSON 403s)."""
    subreddits = ["MachineLearning", "artificial"]
    items = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    
    for sub in subreddits:
        url = f"https://www.reddit.com/r/{sub}/hot.rss"
        try:
            req = Request(url, headers=headers)
            with urlopen(req, timeout=10) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            
            # Find all entry elements
            entries = root.findall(".//atom:entry", namespaces=ns)
            for entry in entries:
                title_el = entry.find("atom:title", namespaces=ns)
                title = title_el.text if title_el is not None else ""
                
                # Filter out pin threads / sticky threads like self-promotion
                if not title or "Self-Promotion" in title or "Monthly Discussion" in title:
                    continue
                    
                items.append({
                    "title": title,
                    "source": f"r/{sub}",
                    "score": 100,  # Default dummy score
                    "date": ""
                })
        except Exception as e:
            print(f"  ⚠️  Reddit r/{sub} fetch failed: {e}")
            
    return items


def fetch_hackernews_ai() -> list[dict]:
    """HN Algolia API — search for recent AI stories."""
    url = "https://hn.algolia.com/api/v1/search?query=AI+machine+learning&tags=story&hitsPerPage=8"
    try:
        req = Request(url, headers={"User-Agent": "matterofai-bot/1.0"})
        with urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
        items = []
        for hit in data.get("hits", []):
            items.append({
                "title": hit.get("title", ""),
                "source": "Hacker News",
                "score": hit.get("points", 0),
                "date": hit.get("created_at", "")
            })
        return items
    except Exception as e:
        print(f"  ⚠️  Hacker News fetch failed: {e}")
        return []


# ── Aggregator ───────────────────────────────────────────────

def _deduplicate(items: list[dict]) -> list[dict]:
    """Remove near-duplicate titles using simple word overlap."""
    seen_keys = set()
    unique = []
    for item in items:
        # Normalize: lowercase, strip non-alpha
        key_words = set(re.sub(r"[^a-z0-9\s]", "", item["title"].lower()).split())
        # Check overlap with already-seen titles
        is_dup = False
        for seen in seen_keys:
            overlap = len(key_words & seen) / max(len(key_words | seen), 1)
            if overlap > 0.6:
                is_dup = True
                break
        if not is_dup and len(key_words) > 2:
            seen_keys.add(frozenset(key_words))
            unique.append(item)
    return unique


def get_trending_context(max_topics: int = 8) -> str:
    """
    Aggregates trending AI topics from all sources.
    Returns a formatted string ready to inject into the LLM prompt.
    Returns empty string if all sources fail.
    """
    print("🔍 Fetching trending AI topics...")
    
    all_items = []
    all_items.extend(fetch_google_news_ai())
    all_items.extend(fetch_reddit_ai())
    all_items.extend(fetch_hackernews_ai())
    
    if not all_items:
        print("  ⚠️  No trending topics fetched (all sources failed)")
        return ""
    
    # Deduplicate
    unique = _deduplicate(all_items)[:max_topics]
    
    if not unique:
        return ""
    
    # Format for LLM
    today = datetime.now().strftime("%B %d, %Y")
    lines = [f"TRENDING AI TOPICS RIGHT NOW ({today}):"]
    for i, item in enumerate(unique, 1):
        source_tag = f" [{item['source']}]" if item.get("source") else ""
        lines.append(f"{i}. {item['title']}{source_tag}")
    
    context = "\n".join(lines)
    print(f"  ✅ Found {len(unique)} trending topics")
    return context


# ── Quick test ───────────────────────────────────────────────

if __name__ == "__main__":
    ctx = get_trending_context()
    if ctx:
        print("\n" + ctx)
    else:
        print("\n❌ No trending data available")
