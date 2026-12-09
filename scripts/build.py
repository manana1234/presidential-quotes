#!/usr/bin/env python3
"""Generate QUOTES.md and posts/ from quotes.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUOTES = ROOT / "quotes.json"
MD = ROOT / "QUOTES.md"
POSTS_DIR = ROOT / "posts"
LIMIT = 280

ORDINALS = {
    "US President #22 and #24": "22nd and 24th",
    "US President #45 and #47": "45th and 47th",
}


def ordinal(n: int) -> str:
    if 10 <= n % 100 <= 20:
        suf = "th"
    else:
        suf = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def signoff(entry: dict) -> str:
    author = entry["author"]
    office = entry["office"]
    if office.startswith("US President #"):
        if office in ORDINALS:
            ord_ = ORDINALS[office]
        else:
            ord_ = ordinal(int(office.split("#", 1)[1]))
        return f"{author}, {ord_} President of the United States"
    if office == "President of the Confederate States":
        return "Jefferson Davis, President of the Confederate States"
    if office == "General, Confederate States Army":
        name = author
        if author == 'Thomas J. "Stonewall" Jackson':
            name = 'Thomas "Stonewall" Jackson'
        return f"{name}, General, Confederate States Army"
    raise ValueError(f"Unknown office: {office}")


def post_text(entry: dict) -> str:
    return f'</ "{entry["quote"]}"\n— {signoff(entry)} />'


def heading(entry: dict) -> str:
    office = entry["office"]
    if office.startswith("US President #"):
        return f'{entry["author"]} ({office})'
    return f'{entry["author"]} ({office})'


def main() -> None:
    data = json.loads(QUOTES.read_text(encoding="utf-8"))

    lines = ["# Quotes", ""]
    current = None
    for e in data:
        h = heading(e)
        if h != current:
            if current is not None:
                lines.append("")
            lines.append(f"## {h}")
            lines.append("")
            current = h
        src = e["source"]
        date = f" ({e['date']})" if e.get("date") else ""
        lines.append(f'- "{e["quote"]}" — [{src["title"]}]({src["url"]}){date}')
    lines.append("")
    MD.write_text("\n".join(lines), encoding="utf-8")

    POSTS_DIR.mkdir(exist_ok=True)
    posts = []
    skipped = []
    blocks = []
    for e in data:
        text = post_text(e)
        item = {
            "quote": e["quote"],
            "author": e["author"],
            "office": e["office"],
            "date": e.get("date"),
            "source": e["source"],
            "post": text,
            "characters": len(text),
        }
        if len(text) <= LIMIT:
            posts.append(item)
            blocks.append(text)
        else:
            skipped.append(item)

    (POSTS_DIR / "posts.txt").write_text("\n\n".join(blocks) + ("\n" if blocks else ""), encoding="utf-8")
    (POSTS_DIR / "posts.json").write_text(
        json.dumps(posts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (POSTS_DIR / "skipped.json").write_text(
        json.dumps(
            [
                {
                    "quote": s["quote"],
                    "author": s["author"],
                    "office": s["office"],
                    "characters": s["characters"],
                    "reason": f"post would be {s['characters']} characters (limit {LIMIT})",
                }
                for s in skipped
            ],
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"QUOTES.md: {len(data)} quotes")
    print(f"posts: {len(posts)} written, {len(skipped)} skipped (>{LIMIT} chars)")
    for s in skipped:
        print(f"  SKIP {s['characters']:3} {s['author']}: {s['quote'][:80]}")


if __name__ == "__main__":
    main()
