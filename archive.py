#!/usr/bin/env python3
"""
Private full-text archive for the AI news digest.

Every week this reads the 30 stories picked by the public AI-news site, saves the
full text of each article for personal reading, and writes one zip to archive/.

Keep this repository PRIVATE. The zips hold complete copies of other publishers'
articles, so they must not be put anywhere public.

    python archive.py                 # this week's stories
    python archive.py --week 2026-W49 # a specific week
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import trafilatura

PUBLIC_REPO = "danyilchukhrai/AI-news"
DIGEST_URL = os.environ.get("DIGEST_URL", "https://raw.githubusercontent.com/{repo}/main/digests/{week}.json")
USER_AGENT = "Mozilla/5.0 (compatible; AINewsArchive/1.0; personal reading archive)"
HERE = Path(__file__).resolve().parent


def week_key(d: datetime) -> str:
    year, week, _ = d.isocalendar()
    return f"{year}-W{week:02d}"


def get(url: str, accept: str = "text/html,application/xhtml+xml,*/*;q=0.8", timeout: int = 25) -> bytes:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept, "Accept-Language": "en-US,en;q=0.9"})
    with urlopen(req, timeout=timeout) as resp:
        return resp.read()


def load_digest(week: str | None) -> tuple[str, list[dict]]:
    """The week's stories from the public site. Without --week, use this week, else last week."""
    now = datetime.now(timezone.utc)
    weeks = [week] if week else [week_key(now), week_key(now - timedelta(days=7))]
    for w in weeks:
        try:
            data = get(DIGEST_URL.format(repo=PUBLIC_REPO, week=w), accept="application/json")
            return w, json.loads(data)
        except HTTPError as e:
            if e.code != 404:
                raise
    sys.exit(f"No digest found for {' or '.join(weeks)} in {PUBLIC_REPO}.")


def full_text(story: dict) -> tuple[str | None, str | None]:
    """(text, None) when the article was saved, (None, reason) when it wasn't."""
    url = story["url"]
    if "news.google." in url:
        return None, "This story came through Google News, which only gives a redirect link."
    try:
        page = get(url)
    except HTTPError as e:
        return None, f"The site refused the request (HTTP {e.code})."
    except Exception as e:
        return None, f"The page could not be loaded ({type(e).__name__})."
    text = trafilatura.extract(page, url=url, include_comments=False, include_tables=False, favor_precision=True)
    expected = story.get("words") or 0
    if not text or (expected and len(text.split()) < expected * 0.6):
        # Looks incomplete: try the more thorough mode and keep whichever finds more of the article.
        wider = trafilatura.extract(page, url=url, include_comments=False, include_tables=False, favor_recall=True)
        if wider and len(wider.split()) > len((text or "").split()):
            text = wider
    if not text or len(text.split()) < 40:
        return None, "No article text was found on the page. It may be behind a paywall."
    return text.strip(), None


def story_file(story: dict, text: str | None, reason: str | None) -> str:
    published = datetime.fromisoformat(story["published"])
    lines = [
        f"Title: {story['title']}",
        f"Link: {story['url']}",
        f"Source: {story['source']}",
        f"Published: {published:%b} {published.day}, {published.year}",
        f"Topic: {story.get('category', '')}",
    ]
    if story.get("words"):
        lines.append(f"Reading time: {max(1, round(story['words'] / 230))} min read")
    lines.append("")
    if text:
        expected = story.get("words") or 0
        if expected and len(text.split()) < expected * 0.6:
            lines.append("Note: this may be only part of the article. The site may show the rest to subscribers only.")
            lines.append("")
        lines += ["Full text:", "", text]
    else:
        lines += ["Full text:", "", f"Not available. {reason} Read it at the link above."]
    return "\n".join(lines) + "\n"


def write_zip(path: Path, week: str, files: list[tuple[str, str]]) -> None:
    year, num = week.split("-W")
    monday = datetime.fromisocalendar(int(year), int(num), 1)
    stamp = (monday.year, monday.month, monday.day, 0, 0, 0)  # fixed date: same content gives the same file
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with zipfile.ZipFile(tmp, "w") as z:
        for name, content in files:
            info = zipfile.ZipInfo(f"ai-news-{week}/{name}", date_time=stamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, content.encode("utf-8"))
    tmp.replace(path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Save the full text of the week's AI news stories as a zip.")
    ap.add_argument("--week", help="ISO week such as 2026-W49 (default: this week, else last week)")
    ap.add_argument("--out", default=str(HERE / "archive"), help="folder for the zips (default: archive/)")
    args = ap.parse_args(argv)
    if args.week and not re.fullmatch(r"\d{4}-W\d{2}", args.week):
        sys.exit(f"Week must look like 2026-W49, not {args.week!r}.")

    week, stories = load_digest(args.week)
    print(f"{len(stories)} stories for {week} from {PUBLIC_REPO}")
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(full_text, stories))

    files, saved = [], 0
    for n, (story, (text, reason)) in enumerate(zip(stories, results), 1):
        name = re.sub(r"[^a-z0-9]+", "-", story["title"].lower())[:60].strip("-") or "story"
        files.append((f"{n:02d}-{name}.txt", story_file(story, text, reason)))
        if text:
            saved += 1
            print(f"  saved  {len(text.split()):>5} words  {story['source']}: {story['title'][:70]}")
        else:
            print(f"  missed               {story['source']}: {story['title'][:70]} ({reason})")

    path = Path(args.out) / f"ai-news-{week}-full-text.zip"
    write_zip(path, week, files)
    print(f"\nFull text saved for {saved} of {len(stories)} articles.\nZip: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
