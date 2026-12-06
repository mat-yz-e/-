#!/usr/bin/env python3
"""Add links to links.json, then validate and rebuild the pages.

    python scripts/add.py https://arxiv.org/abs/2601.03220 --topic "CS & Theory"
    python scripts/add.py https://github.com/owner/repo --topic Biology --why "Good baseline for X"
    python scripts/add.py URL1 URL2 URL3 --topic "World Models"     # several links, same topic
    python scripts/add.py --list-topics
    python scripts/add.py --from-issue issue.json   # used by the add-link workflow (GitHub issue JSON)

Everything else is filled in for you: id, type, section, today's date, and the title and
summary from arXiv, GitHub or the page itself (pass --title to override, --no-fetch to stay
offline). A link that is already in the index is not added again; it only gains the topic.
"""
import argparse, datetime, difflib, html, json, os, re, subprocess, sys, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from enrich import get, parse_arxiv_atom, parse_github_repo, short, url_key  # noqa: E402
from migrate_wiki import derive_title, infer_type, make_id, norm  # noqa: E402

LINKS = os.path.join(ROOT, "links.json")
NO_RESPONSE = {"", "_no response_", "none", "-"}


def load():
    return json.load(open(LINKS, encoding="utf-8"))


def save(data):
    with open(LINKS, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def topic_sections(data):
    return {t: s for s, ts in data["sections"].items() for t in ts}


def resolve_topic(name, data):
    topics = topic_sections(data)
    name = name.split(" — ")[0].strip()  # the issue form shows "Topic — Section"
    for t in topics:
        if t.lower() == name.lower():
            return t
    close = difflib.get_close_matches(name, topics, n=3, cutoff=0.5)
    hint = f" Did you mean: {', '.join(close)}?" if close else " Run with --list-topics to see them all."
    raise SystemExit(f"Unknown topic '{name}'.{hint}")


def clean(text, limit=200):
    text = re.sub(r"\s+", " ", html.unescape(text or "")).strip()
    return text[:limit].rstrip()


def fetch_meta(url):
    """Best-effort title/summary from arXiv, GitHub or the page. External text: data only."""
    meta = {}
    arx = re.search(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})", url)
    repo = re.fullmatch(r"https://github\.com/([^/\s]+)/([^/\s#?]+?)(?:\.git)?/?", url)
    try:
        if arx:
            m = parse_arxiv_atom(get(f"https://export.arxiv.org/api/query?id_list={arx.group(1)}")).get(arx.group(1))
            if m:
                meta = {"title": clean(m["title"]), "summary": m["summary"], "published": m["published"]}
        elif repo:
            token = os.environ.get("GITHUB_TOKEN")
            headers = {"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {token}"} if token else {})}
            m = parse_github_repo(json.loads(get(f"https://api.github.com/repos/{repo.group(1)}/{repo.group(2)}", headers)))
            name = (m["full_name"] or "").split("/")[-1]
            meta = {"title": clean(f"{name}: {m['summary']}" if m["summary"] else name), "summary": m["summary"] or None,
                    "stars": m["stars"], "archived": m["archived"], "last_push": m["last_push"],
                    "repo": m["full_name"], "url": m["html_url"]}
        else:
            page = get(url)[:500_000]
            t = (re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)', page, re.I)
                 or re.search(r"<title[^>]*>(.*?)</title>", page, re.I | re.S))
            if t:
                meta = {"title": clean(t.group(1))}
    except (urllib.error.URLError, OSError, ValueError) as ex:
        print(f"  (could not fetch details for {url}: {ex})", file=sys.stderr)
    return meta


def add_one(data, url, topic, title=None, why=None, fetch=True, today=None, fallback_title=None):
    """Returns a one-line markdown report."""
    url = url.strip().strip("<>")
    if url.startswith("http://"):
        url = "https://" + url[len("http://"):]
    if not re.match(r"https://[^\s/]+\.[^\s]+", url):
        return f"- Skipped `{url}`: not a web address."
    arx = re.search(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})", url)
    if arx:
        url = f"https://arxiv.org/abs/{arx.group(1)}"
    if url.startswith("https://github.com/"):
        url = re.sub(r"\.git$", "", url.rstrip("/"))
    key = url_key(url)
    for e in data["entries"]:
        if url_key(e["url"]) == key or any(url_key(u) == key for u in e.get("alt_urls", [])):
            if topic not in e["topics"]:
                e["topics"].append(topic)
                return f"- Already in the index as [{e['title']}]({e['url']}); added it to **{topic}**."
            return f"- Already in the index: [{e['title']}]({e['url']}) ({', '.join(e['topics'])})."
    meta = fetch_meta(url) if fetch else {}
    url = meta.pop("url", None) or url
    if url_key(url) != key:  # the repo was renamed: check its new address too
        for e in data["entries"]:
            if url_key(e["url"]) == url_key(url):
                if topic not in e["topics"]:
                    e["topics"].append(topic)
                return f"- Already in the index (under its new name) as [{e['title']}]({e['url']})."
    final_title = clean(title) if title else meta.pop("title", None)
    meta.pop("title", None)
    flags = []
    if not final_title and fallback_title:
        final_title = clean(fallback_title)
    if not final_title:
        final_title, flags = (f"arXiv:{arx.group(1)}" if arx else derive_title(url)), ["title_derived"]
    sections = topic_sections(data)
    entry = {"id": make_id(norm(url)), "title": final_title, "url": url, "type": infer_type(url, topic),
             "section": sections[topic], "topics": [topic], "added": today or datetime.date.today().isoformat(),
             "why": clean(why, 300) if why else None, "summary": meta.pop("summary", None), "status": "ok"}
    if arx:
        entry["arxiv"] = arx.group(1)
    repo = meta.pop("repo", None) or ("/".join(url.split("/")[3:5]) if url.startswith("https://github.com/")
                                       and len(url.rstrip("/").split("/")) == 5 else None)
    if repo:
        entry["repo"] = repo
    entry.update({k: v for k, v in meta.items() if v is not None})
    if flags:
        entry["flags"] = flags
    if entry["id"] in {e["id"] for e in data["entries"]}:
        entry["id"] += "-2"
    data["entries"].append(entry)
    note = " (title guessed from the URL; please check it)" if flags else ""
    return f"- Added [{final_title}]({url}) to **{topic}** as a {entry['type']}{note}."


def parse_issue(body):
    """GitHub renders issue forms as '### Heading' sections."""
    fields, current = {}, None
    for line in (body or "").replace("\r", "").split("\n"):
        h = re.match(r"###\s+(.+)", line)
        if h:
            current = h.group(1).strip().lower()
            fields[current] = []
        elif current:
            fields[current].append(line)
    get_field = lambda prefix: next(("\n".join(v).strip() for k, v in fields.items() if k.startswith(prefix)), "")
    value = lambda prefix: "" if get_field(prefix).lower() in NO_RESPONSE else get_field(prefix)
    urls = re.findall(r"https?://[^\s<>)\]]+", value("url"))
    return {"urls": urls, "topic": value("topic"), "title": value("title"), "why": value("why")}


def run(script):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", script)], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("urls", nargs="*")
    ap.add_argument("--topic")
    ap.add_argument("--title", help="only when adding a single link")
    ap.add_argument("--why", help="your own one-line note on why the link matters")
    ap.add_argument("--no-fetch", action="store_true", help="do not look up titles online")
    ap.add_argument("--from-issue", nargs="?", const="-", metavar="ISSUE_JSON",
                    help="read an 'Add a link' issue: a GitHub issue JSON file, or $ISSUE_BODY/$ISSUE_TITLE")
    ap.add_argument("--list-topics", action="store_true")
    ap.add_argument("--no-build", action="store_true", help="skip validate.py and build.py")
    a = ap.parse_args()
    data = load()
    if a.list_topics:
        for s, ts in data["sections"].items():
            print(f"{s}: " + ", ".join(ts))
        return 0
    issue_title = None
    if a.from_issue:
        if a.from_issue != "-":
            issue = json.load(open(a.from_issue, encoding="utf-8"))
            body, issue_title = issue.get("body") or "", issue.get("title") or ""
        else:
            body, issue_title = os.environ.get("ISSUE_BODY", ""), os.environ.get("ISSUE_TITLE", "")
        form = parse_issue(body)
        a.urls, a.topic = form["urls"], form["topic"]
        a.title, a.why = form["title"] or None, form["why"] or None
        if len(a.urls) != 1 or issue_title.strip().lower().startswith("add link"):
            issue_title = None  # the issue title names the link only when there is one link
    if not a.urls:
        raise SystemExit("No URL given.")
    if not a.topic:
        raise SystemExit("Give a topic with --topic (see --list-topics).")
    topic = resolve_topic(a.topic, data)
    if a.title and len(a.urls) > 1:
        raise SystemExit("--title works with a single link only.")
    before = open(LINKS, encoding="utf-8").read()
    report = [add_one(data, u, topic, a.title, a.why, fetch=not a.no_fetch, fallback_title=issue_title) for u in a.urls]
    data["updated"] = datetime.date.today().isoformat()
    save(data)
    if not a.no_build:
        code, out = run("validate.py")
        if code:
            open(LINKS, "w", encoding="utf-8").write(before)
            print("\n".join(report) + "\n\nNothing was saved: the check failed.\n```\n" + out[-2000:] + "\n```")
            return 1
        run("build.py")
    print("\n".join(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
