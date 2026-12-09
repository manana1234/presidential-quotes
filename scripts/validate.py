#!/usr/bin/env python3
"""Validate quotes.json and generated posts."""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
LIMIT = 280

POST_RE = re.compile(
    r'^</ "(?P<quote>.+)"\n— (?P<signoff>.+) />$',
    re.DOTALL,
)


def fail(errors, msg):
    errors.append(msg)


def main() -> int:
    errors = []
    data = json.loads((ROOT / "quotes.json").read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        print("quotes.json must be a non-empty array")
        return 1

    seen = set()
    for i, e in enumerate(data):
        where = f"quotes.json[{i}]"
        for key in ("quote", "author", "office", "source"):
            if key not in e or e[key] in (None, "", {}):
                fail(errors, f"{where}: missing {key}")
        src = e.get("source")
        url = src.get("url") if isinstance(src, dict) else None
        title = src.get("title") if isinstance(src, dict) else None
        if not title:
            fail(errors, f"{where}: missing source title")
        if not url or urlparse(url).scheme not in ("http", "https") or not urlparse(url).netloc:
            fail(errors, f"{where}: missing or invalid source URL")
        q = e.get("quote", "")
        if q.strip() != q:
            fail(errors, f"{where}: quote has leading/trailing whitespace")
        key = (e.get("author"), q)
        if key in seen:
            fail(errors, f"{where}: duplicate quote for {e.get('author')}")
        seen.add(key)
        office = e.get("office", "")
        if not (
            office.startswith("US President #")
            or office in ("President of the Confederate States", "General, Confederate States Army")
        ):
            fail(errors, f"{where}: unexpected office {office!r}")

    posts_path = ROOT / "posts" / "posts.json"
    if posts_path.exists():
        posts = json.loads(posts_path.read_text(encoding="utf-8"))
        quote_set = {(e["author"], e["quote"]) for e in data}
        for i, p in enumerate(posts):
            text = p.get("post", "")
            m = POST_RE.match(text)
            if not m:
                fail(errors, f"posts.json[{i}]: post does not match </ \"quote\"\\n— signoff /> format")
                continue
            if m.group("quote") != p.get("quote"):
                fail(errors, f"posts.json[{i}]: post quote differs from quote field")
            if len(text) > LIMIT:
                fail(errors, f"posts.json[{i}]: post is {len(text)} characters (limit {LIMIT})")
            if text.startswith(" ") or "\n " in text:
                fail(errors, f"posts.json[{i}]: unexpected indentation")
            if (p.get("author"), p.get("quote")) not in quote_set:
                fail(errors, f"posts.json[{i}]: post quote not found in quotes.json")
        txt = (ROOT / "posts" / "posts.txt").read_text(encoding="utf-8")
        blocks = [b for b in txt.strip("\n").split("\n\n")]
        if len(blocks) != len(posts):
            fail(errors, f"posts.txt has {len(blocks)} posts, posts.json has {len(posts)}")
        for b in blocks:
            if len(b) > LIMIT:
                fail(errors, "posts.txt contains a post over 280 characters")
            if not POST_RE.match(b):
                fail(errors, "posts.txt contains a post that does not match the format")

    if errors:
        print(f"FAILED: {len(errors)} problem(s)")
        for e in errors:
            print(" -", e)
        return 1
    print(f"OK: {len(data)} quotes validated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
