#!/usr/bin/env python3
"""Build index.html from template.html + refs.json.

In the template, cite sources with [[cite:key]] or [[cite:key1,key2]].
References are numbered in order of first citation, and the numbered
list replaces the [[REFERENCES]] marker. The build fails if a cited key
is missing from refs.json, and warns about entries that are never cited.
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CITE = re.compile(r"\[\[cite:([a-z0-9_,\- ]+)\]\]")

TYPE_LABEL = {
    "paper": "Paper",
    "preprint": "Preprint",
    "report": "Report",
    "official": "Official",
    "law": "Law / policy",
    "data": "Data",
    "news": "News",
    "essay": "Essay",
}


def main() -> int:
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    refs = json.loads((ROOT / "refs.json").read_text(encoding="utf-8"))

    order: list[str] = []
    missing: set[str] = set()

    def number(key: str) -> int:
        if key not in refs:
            missing.add(key)
            return 0
        if key not in order:
            order.append(key)
        return order.index(key) + 1

    def replace(match: re.Match) -> str:
        keys = [k.strip() for k in match.group(1).split(",") if k.strip()]
        links = []
        for key in keys:
            n = number(key)
            r = refs.get(key, {})
            tip = html.escape(f"{r.get('authors', '')}, {r.get('title', '')} ({r.get('date', '')})", quote=True)
            links.append(f'<a href="#ref-{n}" data-tip="{tip}">{n}</a>')
        return '<sup class="cite">[' + ", ".join(links) + "]</sup>"

    body = CITE.sub(replace, template)

    if missing:
        print("Missing reference keys:", ", ".join(sorted(missing)), file=sys.stderr)
        return 1

    items = []
    for i, key in enumerate(order, 1):
        r = refs[key]
        kind = TYPE_LABEL.get(r.get("type", ""), r.get("type", ""))
        venue = f' <span class="ref-venue">{html.escape(r["venue"])}</span>.' if r.get("venue") else ""
        items.append(
            f'<li id="ref-{i}"><span class="ref-n">{i}</span>'
            f'<div class="ref-body"><span class="ref-authors">{html.escape(r["authors"])}</span> '
            f'({html.escape(r["date"])}). <span class="ref-title">{html.escape(r["title"])}</span>.{venue} '
            f'<a class="ref-url" href="{html.escape(r["url"], quote=True)}" target="_blank" rel="noopener">'
            f'{html.escape(display_url(r["url"]))}</a>'
            f' <span class="ref-kind">{html.escape(kind)}</span></div></li>'
        )
    tallies = {
        "CAP3": len(re.findall(r'class="sp" data-level="3"', body)),
        "CAP2": len(re.findall(r'class="sp" data-level="2"', body)),
        "CAP1": len(re.findall(r'class="sp" data-level="1"', body)),
        "CAP0": len(re.findall(r'class="sp" data-level="0"', body)),
        "SAFEGOOD": len(re.findall(r'class="sp" data-trend="good"', body)),
        "SAFEMIXED": len(re.findall(r'class="sp" data-trend="mixed"', body)),
        "SAFEBAD": len(re.findall(r'class="sp" data-trend="bad"', body)),
    }
    tallies["CAPTOTAL"] = sum(tallies[k] for k in ("CAP3", "CAP2", "CAP1", "CAP0"))
    tallies["SAFETOTAL"] = sum(tallies[k] for k in ("SAFEGOOD", "SAFEMIXED", "SAFEBAD"))
    for k, v in tallies.items():
        body = body.replace(f"[[{k}]]", str(v))
    print("Tallies:", tallies)
    body = body.replace("[[STYLE]]", (ROOT / "style.css").read_text(encoding="utf-8"))
    body = body.replace("[[REFERENCES]]", "\n".join(items))
    body = body.replace("[[REFCOUNT]]", str(len(order)))

    unused = sorted(set(refs) - set(order))
    if unused:
        print("Unused reference entries:", ", ".join(unused), file=sys.stderr)

    # artifact.html: fragment for the claude.ai artifact (its host adds the document skeleton).
    (ROOT / "artifact.html").write_text(body, encoding="utf-8")
    # index.html: standalone document for GitHub Pages.
    head, sep, rest = body.partition('<header class="hero">')
    head = head.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', "")
    page = (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        '<meta property="og:type" content="website">\n'
        '<meta property="og:title" content="Signposts to Autonomous AGI">\n'
        '<meta property="og:description" content="A referenced register of capability signposts toward autonomous AGI '
        'and of whether alignment, safety and governance are keeping pace.">\n'
        '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 32 32%27%3E'
        '%3Cpath d=%27M16 2 30 16 16 30 2 16Z%27 fill=%27%23f0b000%27/%3E%3C/svg%3E">\n'
        "<style>:root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);"
        "padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0}img{max-width:100%}"
        "[hidden]{display:none!important}</style>\n"
        + head.strip() + "\n</head>\n<body>\n" + sep + rest.strip() + "\n</body>\n</html>\n"
    )
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    print(f"Built index.html (standalone) and artifact.html with {len(order)} references.")
    return 0


def display_url(url: str) -> str:
    u = re.sub(r"^https?://(www\.)?", "", url).rstrip("/")
    return u if len(u) <= 70 else u[:67] + "…"


if __name__ == "__main__":
    sys.exit(main())
