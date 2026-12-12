"""Free trend feeds, collected and filtered by plain Python (no AI tokens).

Google Trends RSS (several countries), Google News RSS (Thai, niche queries) and the most-read
Thai Wikipedia pages are fetched, de-duplicated and scored against the channel's niche words.
Only the top items go to a free AI (llm.py) to turn into story ideas.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, timedelta

TRENDS_GEOS = ["TH", "US", "GB", "JP", "KR", "IN"]
NEWS_QUERIES = ["ผี", "เรื่องลึกลับ", "ตำนาน", "อาถรรพ์"]
# Words that make a topic useful for psychological horror / mystery / Thai-folklore stories.
NICHE_WORDS = [
    "ผี", "วิญญาณ", "ลึกลับ", "ลี้ลับ", "หลอน", "อาถรรพ์", "ตำนาน", "พญานาค", "นาค", "ปริศนา", "คำสาป",
    "สยอง", "ฆาตกรรม", "หายตัว", "ศพ", "วัด", "พระ", "บุญ", "กรรม", "ความเชื่อ", "ไสยศาสตร์", "ของขลัง",
    "ghost", "haunted", "mystery", "legend", "curse", "unsolved", "disappear", "paranormal", "horror",
    "ufo", "alien", "cult", "folklore", "myth", "true crime", "murder", "creepy", "conspiracy",
]
UA = {"User-Agent": "storyforge/1.0 (trend research)"}


def _get(url: str, opener=None, timeout=60) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with (opener or urllib.request.urlopen)(req, timeout=timeout) as resp:
        return resp.read()


def _rss_items(xml: bytes) -> list[dict]:
    root = ET.fromstring(xml)
    out = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        traffic = next((c.text for c in item if c.tag.endswith("approx_traffic")), None)
        news = [c.findtext("{*}news_item_title") or "" for c in item if c.tag.endswith("news_item")]
        out.append({"title": title, "link": item.findtext("link") or "", "traffic": traffic,
                    "context": " / ".join(n for n in news if n)[:300]})
    return out


def google_trends(geo: str, opener=None) -> list[dict]:
    items = _rss_items(_get(f"https://trends.google.com/trending/rss?geo={geo}", opener))
    return [{**i, "source": f"google-trends-{geo}"} for i in items]


def google_news(query: str, opener=None) -> list[dict]:
    q = urllib.parse.quote(f"{query} when:7d")
    items = _rss_items(_get(f"https://news.google.com/rss/search?q={q}&hl=th&gl=TH&ceid=TH:th", opener))
    return [{**i, "source": f"google-news:{query}"} for i in items]


def wikipedia_top(day: date | None = None, opener=None) -> list[dict]:
    day = day or date.today() - timedelta(days=2)  # Wikimedia publishes a day's counts with a delay
    url = f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/th.wikipedia/all-access/{day:%Y/%m/%d}"
    data = json.loads(_get(url, opener))
    out = []
    for a in (data.get("items") or [{}])[0].get("articles", [])[:200]:
        title = a["article"].replace("_", " ")
        if ":" in title or title in ("หน้าหลัก",):
            continue
        out.append({"title": title, "link": f"https://th.wikipedia.org/wiki/{urllib.parse.quote(a['article'])}",
                    "traffic": str(a.get("views")), "context": "", "source": "wikipedia-th"})
    return out


def niche_score(item: dict) -> int:
    text = f"{item['title']} {item.get('context', '')}".lower()
    return sum(1 for w in NICHE_WORDS if w in text)


def _key(title: str) -> str:
    return re.sub(r"[\W_]+", "", title.lower())[:40]


def collect(opener=None) -> dict:
    """Fetch every feed; a failing feed is recorded and skipped."""
    items, errors = [], []
    jobs = [(f"google-trends-{g}", lambda g=g: google_trends(g, opener)) for g in TRENDS_GEOS]
    jobs += [(f"google-news:{q}", lambda q=q: google_news(q, opener)) for q in NEWS_QUERIES]
    jobs += [("wikipedia-th", lambda: wikipedia_top(opener=opener))]
    for name, job in jobs:
        try:
            items += job()
        except (urllib.error.URLError, TimeoutError, OSError, ET.ParseError, ValueError, KeyError) as e:
            errors.append(f"{name}: {type(e).__name__}")
    seen, unique = set(), []
    for i in items:
        k = _key(i["title"])
        if k and k not in seen:
            seen.add(k)
            unique.append({**i, "score": niche_score(i)})
    unique.sort(key=lambda i: (-i["score"], i["source"]))
    return {"collected": len(items), "unique": len(unique), "errors": errors, "items": unique}


IDEAS_SYSTEM = ("You are the head of development at a Thai YouTube Shorts studio that makes interactive, "
                "audience-voted psychological horror, mystery and Thai-folklore story series. You turn real "
                "trending topics into ORIGINAL fictional series ideas: never retell a real crime, never use real "
                "people, never copy a copyrighted story, and treat religion respectfully.")


def ideas_prompt(items: list[dict], existing_titles: list[str]) -> str:
    lines = "\n".join(f"- [{i['source']}] {i['title']}" + (f" — {i['context']}" if i.get("context") else "")
              for i in items)
    return (f"Trending topics this week:\n{lines}\n\nExisting series (do not repeat): {', '.join(existing_titles)}\n\n"
            "Propose 10 new series ideas inspired by these trends. Reply as JSON: "
            '{"ideas": [{"title": "...", "logline_th": "one Thai paragraph", "inspired_by": "which trend", '
            '"why_now": "why viewers want this now", "hook_th": "the first spoken line in Thai"}]}')


def validate_ideas(result) -> list[str]:
    ideas = result.get("ideas") if isinstance(result, dict) else None
    if not isinstance(ideas, list) or len(ideas) < 5:
        return ["expected at least 5 ideas"]
    bad = [i for i in ideas if not isinstance(i, dict) or not i.get("title") or not i.get("logline_th")]
    return ["ideas need title and logline_th"] if bad else []
