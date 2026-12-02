# Signposts to Autonomous AGI

A referenced register of the evidence that frontier AI is approaching autonomous general intelligence, and of whether alignment, safety and governance are keeping pace. Status as of 2 December 2026.

**Live site:** https://joelfirenze.github.io/signposts-agi/

- 14 definitions of AGI compared, plus a working definition of *autonomous* AGI
- 18 capability signposts, each with a stated threshold and the latest dated reading
- 18 alignment, safety and governance signposts, each rated Improving / Mixed / Worsening
- 172 sources, every link checked

## How it is built

| File | Role |
|---|---|
| `template.html` | Page text. Cite sources with `[[cite:key]]` or `[[cite:key1,key2]]`. |
| `refs.json` | One entry per source: authors, date, title, venue, URL, type. |
| `style.css` | Styles, inlined at build time. |
| `build.py` | Numbers citations in order of first use, builds the reference list and tallies, and writes `index.html`. Fails if a citation has no matching source. |
| `check_links.py` | Fetches every reference URL and writes `link_report.tsv` (status code and page title). |

Rebuild and re-check after editing:

```bash
python3 build.py && python3 check_links.py
```

A few official sites block automated requests (HTTP 403/406). Those links were confirmed manually in a browser.

## Support

If this is useful, you can [buy me a coffee](https://buymeacoffee.com/joelfirenze).
