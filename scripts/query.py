#!/usr/bin/env python3
"""Search links.json.  Each argument is one search term (quote phrases).

    python scripts/query.py "flow matching" protein
    python scripts/query.py "world model" --type paper --since 2026-01
    python scripts/query.py --section "AI for Science" --since 2026-10      # newest in a section
    python scripts/query.py "molecular dynamics" --pack                      # starter pack by slot
    python scripts/query.py diffusion --json --limit 50                      # machine-readable

Ranking: entries matching more of the terms first, then title matches, then newest.
Reads ./links.json, or the file given with --file (a local path or an https URL).
"""
import argparse, json, os, re, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "https://raw.githubusercontent.com/mat-yz-e/-/main/links.json"
SLOTS = [  # starter-pack slots, in reading order; each link goes to the first slot it fits
    ("Orient (books, courses, surveys, explainers)", lambda e: e["type"] in ("book", "course", "video", "blog")
        or re.search(r"\b(survey|review|tutorial|introduction to|primer|handbook|playbook|lecture|explained)\b", e["title"], re.I)),
    ("Benchmarks & datasets", lambda e: e["type"] == "dataset" or re.search(r"bench|leaderboard|dataset|arena", e["title"], re.I)),
    ("Core papers", lambda e: e["type"] == "paper"),
    ("Code, models & tools", lambda e: e["type"] in ("repo", "model", "demo")),
    ("Other (project pages, articles)", lambda e: True),
]


def load(src):
    if src.startswith("https://"):
        with urllib.request.urlopen(src, timeout=30) as r:
            return json.load(r)
    return json.load(open(src, encoding="utf-8"))


def score(e, terms):
    title = normalize(e["title"])
    rest = normalize(" ".join(filter(None, [e.get("why"), e.get("summary"), e.get("note"), " ".join(e["topics"]),
                                            e.get("repo"), e["url"]])))
    matched = [t for t in terms if t in title or t in rest]
    return len(matched), sum(3 * title.count(t) + rest.count(t) for t in terms)


def normalize(text):
    """Lowercase, treat - _ / . as spaces, and drop a plural 's' so that
    'Flow-Matching', 'flow matching' and 'world models' / 'world model' match."""
    words = re.sub(r"[-_/.,:;()\[\]\"']+", " ", (text or "").lower()).split()
    return " ".join(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in words)


def fmt(e):
    extra = e.get("why") or e.get("summary") or ""
    extra = (" — " + extra[:160]) if extra else ""
    dead = " [DEAD]" if e.get("status") == "dead" else ""
    return f"- [{e['title']}]({e['url']}) · {e['type']} · {e['added']} · {', '.join(e['topics'])}{dead}{extra}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("terms", nargs="*")
    ap.add_argument("--section"), ap.add_argument("--topic"), ap.add_argument("--type")
    ap.add_argument("--since", help="YYYY-MM or YYYY-MM-DD")
    ap.add_argument("--limit", type=int, default=25)
    ap.add_argument("--any", action="store_true", help="match any term (default: all terms)")
    ap.add_argument("--pack", action="store_true", help="group results into starter-pack slots")
    ap.add_argument("--include-dead", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--file", default=None)
    a = ap.parse_intermixed_args()
    src = a.file or (os.path.join(ROOT, "links.json") if os.path.exists(os.path.join(ROOT, "links.json")) else RAW)
    entries = load(src)["entries"]
    terms = [normalize(t) for t in a.terms if normalize(t)]
    hits = []
    for e in entries:
        if e.get("status") == "dead" and not a.include_dead:
            continue
        if a.section and a.section.lower() != e["section"].lower():
            continue
        if a.topic and a.topic.lower() not in (t.lower() for t in e["topics"]):
            continue
        if a.type and e["type"] not in a.type.split(","):
            continue
        if a.since and e["added"] < a.since:
            continue
        n, s = score(e, terms) if terms else (0, 0)
        if terms and (n == 0 or (not a.any and n < len(terms))):
            continue
        hits.append((n, s, e["added"], e))
    hits.sort(key=lambda h: (h[0], h[1], h[2]), reverse=True)
    if a.json:
        json.dump([h[3] for h in hits[: a.limit]], sys.stdout, ensure_ascii=False, indent=1)
        print()
        return
    if not hits:
        print("No matches. Try fewer terms, --any, or a broader --section.")
        return
    if a.pack:
        groups = {name: [] for name, _ in SLOTS}
        for h in hits:
            groups[next(name for name, test in SLOTS if test(h[3]))].append(h[3])
        cap = max(4, a.limit // 3)
        for name, _ in SLOTS:
            group = groups[name]
            print(f"## {name}" + ("" if group else "\n(nothing in the index; search outside it)"))
            for e in group[:cap]:
                print(fmt(e))
            if len(group) > cap:
                print(f"(+{len(group) - cap} more; raise --limit to see them)")
            print()
        return
    print(f"{len(hits)} matches" + (f", showing {a.limit}" if len(hits) > a.limit else ""))
    for h in hits[: a.limit]:
        print(fmt(h[3]))


if __name__ == "__main__":
    main()
