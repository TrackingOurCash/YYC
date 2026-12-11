"""Latest headlines from City Hall news sources, for the "City Hall news" panel.

LiveWire Calgary's headlines come from its RSS feed; The Sprawl has no feed,
so its newest stories and Sprawlcast episodes are read from its own pages.
Each headline also gets the preview picture its page offers (og:image).
X accounts can't be read without signing in, so the panel links to them
without previews.

Writes data/news/latest.json; scripts/build_news.py copies it to the site.
Usage: python collectors/news.py
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "news" / "latest.json"
USER_AGENT = "Mozilla/5.0 (compatible; YYC-spending-tracker; +https://github.com/TrackingOurCash/YYC)"
KEEP = 5  # headlines per source


def clean_url(url: str) -> str:
    """Drop tracking parameters such as utm_source."""
    p = urlsplit(url)
    query = "&".join(q for q in p.query.split("&") if q and not q.startswith("utm_"))
    return urlunsplit((p.scheme, p.netloc, p.path, query, ""))


def text_of(html: str, limit: int = 220) -> str:
    t = re.sub(r"\s+", " ", BeautifulSoup(html or "", "html.parser").get_text(" ")).strip()
    t = re.sub(r"\s*The post .* appeared first on .*$", "", t)
    return t if len(t) <= limit else t[: limit].rsplit(" ", 1)[0] + "…"


def livewire(s: requests.Session) -> list[dict]:
    r = s.get("https://livewirecalgary.com/feed/", timeout=60)
    r.raise_for_status()
    root = ElementTree.fromstring(r.content)
    out = []
    for item in root.iter("item"):
        date = item.findtext("pubDate")
        out.append({
            "title": (item.findtext("title") or "").strip(),
            "url": clean_url(item.findtext("link") or ""),
            "date": parsedate_to_datetime(date).date().isoformat() if date else None,
            "summary": text_of(item.findtext("description") or ""),
        })
    return [i for i in out if i["title"] and i["url"]][:KEEP]


def sprawl_page(s: requests.Session, url: str, kind: str) -> list[dict]:
    """Story cards on a Sprawl listing page: <article> with an h1 link, an h2
    standfirst and a <time> such as "Oct 10 2026"."""
    r = s.get(url, timeout=60)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    out = []
    for art in soup.find_all("article"):
        h = art.find(["h1", "h3"])
        a = h.find("a", href=True) if h else None
        if not a or not a.get_text(strip=True):
            continue
        sub = art.find("h2")
        when = art.find("time")
        date = None
        if when:
            raw = when.get("datetime") or when.get_text(" ", strip=True)
            for fmt in ("%b %d %Y", "%B %d %Y", "%Y-%m-%d"):
                try:
                    date = dt.datetime.strptime(raw[:10] if fmt == "%Y-%m-%d" else raw, fmt).date().isoformat()
                    break
                except ValueError:
                    pass
        out.append({"title": a.get_text(" ", strip=True), "url": clean_url(urljoin(url, a["href"])),
                    "date": date, "summary": sub.get_text(" ", strip=True) if sub else "", "kind": kind})
    seen, uniq = set(), []
    for i in out:
        if i["url"] not in seen:
            seen.add(i["url"])
            uniq.append(i)
    return uniq


def sprawl(s: requests.Session) -> list[dict]:
    items = sprawl_page(s, "https://www.sprawlcalgary.com/stories", "Story")
    items += sprawl_page(s, "https://www.sprawlcalgary.com/sprawlcast", "Sprawlcast")
    if not items:
        raise RuntimeError("no stories found on The Sprawl's pages; its layout may have changed")
    items.sort(key=lambda i: i["date"] or "", reverse=True)
    return items[:KEEP]


def add_images(s: requests.Session, items: list[dict]) -> None:
    """Each headline's preview picture: the og:image (or twitter:image) its
    page gives link previews. A page that can't be read just has none."""
    for it in items:
        if it.get("image"):
            continue
        try:
            r = s.get(it["url"], timeout=30)
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "html.parser")
            tag = (soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "twitter:image"})
                   or soup.find("meta", property="og:image:url"))
            if tag and tag.get("content", "").startswith(("https://", "//", "/")):
                it["image"] = urljoin(it["url"], tag["content"])
        except Exception:
            pass


def run() -> dict:
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    got, errors = {}, {}
    for key, fn in (("livewire", livewire), ("sprawl", sprawl)):
        try:
            got[key] = fn(s)
            if not got[key]:
                raise RuntimeError("no headlines found")
            # Reuse pictures already found for the same headline.
            known = {i["url"]: i.get("image") for i in old.get("sources", {}).get(key, []) if i.get("image")}
            for i in got[key]:
                if i["url"] in known:
                    i["image"] = known[i["url"]]
            add_images(s, got[key])
        except Exception as e:  # keep that source's last headlines
            errors[key] = f"{type(e).__name__}: {e}"
            got[key] = old.get("sources", {}).get(key, [])
    if len(errors) == 2:
        raise RuntimeError("; ".join(f"{k}: {v}" for k, v in errors.items()))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"read_on": dt.date.today().isoformat(), "sources": got}, indent=1, ensure_ascii=False) + "\n")
    for k, v in errors.items():
        print(f"::warning::{k}: {v} (kept its last headlines)")
    return {k: len(v) for k, v in got.items()}


if __name__ == "__main__":
    print(run())
    sys.exit(0)
