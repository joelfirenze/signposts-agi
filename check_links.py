#!/usr/bin/env python3
"""Check every URL in refs.json: HTTP status, final URL and page <title>.

Usage: python3 check_links.py [key ...]
Writes link_report.tsv next to this script.
"""
import concurrent.futures as cf
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
TITLE = re.compile(rb"<title[^>]*>(.*?)</title>", re.I | re.S)


def check(key: str, url: str) -> tuple[str, str, str, str]:
    try:
        out = subprocess.run(
            ["curl", "-sSL", "--max-time", "25", "-A", UA,
             "-H", "Accept: text/html,application/xhtml+xml,application/pdf;q=0.9,*/*;q=0.8",
             "-H", "Accept-Language: en-US,en;q=0.9",
             "-w", "\n__META__%{http_code} %{url_effective} %{content_type}", url],
            capture_output=True, timeout=40)
        raw = out.stdout
        body, _, meta = raw.rpartition(b"\n__META__")
        parts = meta.decode(errors="replace").split(" ", 2)
        code = parts[0] if parts else "?"
        final = parts[1] if len(parts) > 1 else ""
        ctype = parts[2] if len(parts) > 2 else ""
        if "pdf" in ctype.lower() or body[:5] == b"%PDF-":
            title = "[PDF]"
        else:
            m = TITLE.search(body[:400000])
            title = html.unescape(m.group(1).decode("utf-8", "replace")).strip() if m else ""
            title = re.sub(r"\s+", " ", title)[:140]
        return key, code, final, title
    except Exception as exc:  # noqa: BLE001
        return key, "ERR", "", str(exc)[:100]


def main() -> int:
    refs = json.loads((ROOT / "refs.json").read_text(encoding="utf-8"))
    keys = sys.argv[1:] or list(refs)
    rows = []
    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        futs = [pool.submit(check, k, refs[k]["url"]) for k in keys]
        for f in cf.as_completed(futs):
            rows.append(f.result())
    rows.sort(key=lambda r: keys.index(r[0]))
    lines = ["key\tstatus\tfinal_url\tpage_title"]
    for key, code, final, title in rows:
        lines.append(f"{key}\t{code}\t{final}\t{title}")
        flag = "" if code.startswith("2") else "  <-- CHECK"
        print(f"{code:>4}  {key:<28} {title[:80]}{flag}")
    (ROOT / "link_report.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    bad = [r for r in rows if not r[1].startswith("2")]
    print(f"\n{len(rows) - len(bad)}/{len(rows)} returned 2xx")
    return 0


if __name__ == "__main__":
    sys.exit(main())
