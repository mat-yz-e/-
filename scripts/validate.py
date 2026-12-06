#!/usr/bin/env python3
"""Check links.json before it is built or merged.  Exit code 1 on any error.

    python scripts/validate.py [links.json]
"""
import json, os, re, sys
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TYPES = {"paper", "repo", "model", "dataset", "blog", "course", "book", "video", "demo", "profile", "web"}
REQUIRED = {"id": str, "title": str, "url": str, "type": str, "section": str, "topics": list, "added": str}
OPTIONAL = {"why": (str, type(None)), "summary": (str, type(None)), "status": str, "arxiv": str, "repo": str,
            "alt_urls": list, "note": str, "flags": list, "stars": int, "archived": bool, "last_push": str,
            "published": str}


def norm(u):
    p = urlparse(u.strip())
    host = p.netloc.lower().removeprefix("www.")
    path = p.path.rstrip("/")
    if host == "github.com":
        path = re.sub(r"\.git$", "", path).lower()
    m = re.search(r"(\d{4}\.\d{4,5})", path) if host == "arxiv.org" else None
    return f"arxiv.org/abs/{m.group(1)}" if m else f"{host}{path}" + (f"?{p.query}" if p.query and host != "github.com" else "")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "links.json")
    data = json.load(open(path, encoding="utf-8"))
    errors, warnings = [], []
    sections = data.get("sections")
    if not isinstance(sections, dict) or not isinstance(data.get("entries"), list):
        sys.exit("links.json needs a 'sections' object and an 'entries' list")
    topic_section = {t: s for s, ts in sections.items() for t in ts}
    ids, urls = {}, {}
    for i, e in enumerate(data["entries"]):
        where = f"entry {i} ({e.get('id', '?')})"
        for k, t in REQUIRED.items():
            if not isinstance(e.get(k), t) or (t is str and not e[k].strip()):
                errors.append(f"{where}: missing or empty '{k}'")
        for k, v in e.items():
            if k not in REQUIRED and k not in OPTIONAL:
                warnings.append(f"{where}: unknown field '{k}'")
            elif k in OPTIONAL and not isinstance(v, OPTIONAL[k]):
                errors.append(f"{where}: '{k}' has the wrong type")
        if errors and errors[-1].startswith(where):
            continue
        if e["id"] in ids:
            errors.append(f"{where}: duplicate id, also entry {ids[e['id']]}")
        ids[e["id"]] = i
        n = norm(e["url"])
        if n in urls:
            errors.append(f"{where}: duplicate URL, also {urls[n]} — add the topic to the existing entry instead")
        urls[n] = e["id"]
        if not e["url"].startswith("https://"):
            errors.append(f"{where}: url must start with https://")
        if e["type"] not in TYPES:
            errors.append(f"{where}: type '{e['type']}' not in {sorted(TYPES)}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", e["added"]):
            errors.append(f"{where}: added must be YYYY-MM-DD")
        if not e["topics"]:
            errors.append(f"{where}: needs at least one topic")
        for t in e["topics"]:
            if t not in topic_section:
                errors.append(f"{where}: topic '{t}' is not listed under any section in 'sections'")
        if e["topics"] and topic_section.get(e["topics"][0]) not in (None, e["section"]):
            errors.append(f"{where}: section '{e['section']}' does not match its first topic's section "
                          f"'{topic_section.get(e['topics'][0])}'")
        if re.search(r"</?\s*br|<\\|\]\(", e["title"]):
            errors.append(f"{where}: title contains markup: {e['title']!r}")
        if e.get("status", "ok") not in ("ok", "dead"):
            errors.append(f"{where}: status must be 'ok' or 'dead'")
        if "title_derived" in e.get("flags", []):
            warnings.append(f"{where}: title was derived from the URL, give it a real title")
    for w in warnings[:20]:
        print("warning:", w)
    if len(warnings) > 20:
        print(f"... and {len(warnings) - 20} more warnings")
    for x in errors:
        print("error:", x)
    print(f"{len(data['entries'])} entries, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
