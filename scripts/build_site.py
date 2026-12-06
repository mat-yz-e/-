#!/usr/bin/env python3
"""Build the lab website from lab.json and links.json into a folder (default: _site).

    python scripts/build_site.py [_site]

Pages: home, research, publications, people, library, 404. Everything is static HTML;
only the home animation and the library search use JavaScript. Edit lab.json to change
the lab's content; edit links.json (or use scripts/add.py) to change the library.
"""
import datetime, html, json, os, re, shutil, sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
NAV = [("research/", "Research"), ("publications/", "Publications"), ("people/", "People"), ("library/", "Library")]
TYPE_ONE = {"paper": "Paper", "repo": "Repository", "web": "Web page", "blog": "Blog post", "book": "Book",
            "course": "Course", "model": "Model", "demo": "Demo", "video": "Video", "profile": "Profile", "dataset": "Dataset"}
e = lambda s: html.escape(str(s or ""), quote=True)


def fmt_date(d):
    parts = d.split("-")
    if len(parts) == 3:
        return f"{int(parts[2])} {MONTHS[int(parts[1]) - 1]} {parts[0]}"
    if len(parts) == 2:
        return f"{MONTHS[int(parts[1]) - 1]} {parts[0]}"
    return d


def href(url, prefix):
    return url if re.match(r"^[a-z]+:", url) or url.startswith("#") else prefix + url


def sample_tag(item):
    return ' <span class="sample">sample</span>' if item.get("sample") else ""


def theme_link(theme, prefix):
    if theme.get("section"):
        return f"{prefix}library/#section=" + quote(theme["section"], safe="")
    h = "topics=" + quote("|".join(theme["topics"]), safe="") + "&theme=" + quote(theme["title"], safe="")
    return f"{prefix}library/#{h}"


def layout(lab, *, title, body, current="", prefix="", description=None, head="", scripts="", over=False, canonical=""):
    name = lab["name"]
    full_title = f"{title} | {name}" if title else f"{name}: {lab.get('descriptor', '')}".rstrip(": ")
    desc = description or lab.get("mission", "")
    here = ' aria-current="page"'
    nav = "".join(f'<a href="{prefix}{path}"{here if path == current else ""}>{label}</a>' for path, label in NAV)
    draft = ""
    if lab.get("draft"):
        draft = ('<div class="draft"><div class="wrap"><p><strong>Preview.</strong> This site shows sample content. '
                 'Replace it in lab.json, then set "draft" to false.</p></div></div>')
    c = lab.get("contact", {})
    contact = []
    if c.get("email"):
        contact.append(f'<a href="mailto:{e(c["email"])}">{e(c["email"])}</a>')
    if c.get("github"):
        contact.append(f'<a href="{e(c["github"])}">GitHub</a>')
    if c.get("location"):
        contact.append(e(c["location"]))
    favicon = ("data:image/svg+xml," + quote(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="#13213a"/>'
        '<path d="M7 22 L13 10 L20 17 L26 8" stroke="#5c86ff" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
        '<circle cx="7" cy="22" r="3" fill="#5c86ff"/><circle cx="13" cy="10" r="3" fill="#e7e2d4"/>'
        '<circle cx="20" cy="17" r="3" fill="#5c86ff"/><circle cx="26" cy="8" r="3.4" fill="#ffa93a"/></svg>'))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
{f'<link rel="canonical" href="{e(canonical)}">' if canonical else ''}
<link rel="icon" href="{favicon}">
<link rel="alternate" type="text/markdown" href="{prefix}llms.txt" title="Library for AI agents (llms.txt)">
<script>(function(){{var t;try{{t=localStorage.getItem("theme")}}catch(x){{}}if(t!=="light"&&t!=="dark")t=matchMedia("(prefers-color-scheme: light)").matches?"light":"dark";document.documentElement.dataset.theme=t}})();</script>
<link rel="preload" href="{prefix}assets/fonts/stix-two-text-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{prefix}assets/site.css">
{head}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{draft}
<header class="site-header{' over' if over else ''}">
 <div class="wrap">
  <a class="wordmark" href="{prefix or './'}"><b>{e(name)}</b><span>{e(lab.get('descriptor', ''))}</span></a>
  <nav class="nav" aria-label="Main">{nav}<button class="theme-toggle" type="button" id="theme-toggle" aria-label="Switch color theme"><svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true"><circle cx="10" cy="10" r="7.5" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M10 2.5a7.5 7.5 0 0 1 0 15z" fill="currentColor"/></svg></button></nav>
 </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
 <div class="wrap">
  <p><b>{e(name)}</b><br>{e(lab.get('descriptor', ''))}</p>
  <p>{' / '.join(contact)}<br>Built from lab.json and links.json. Type: STIX Two and Schibsted Grotesk.</p>
 </div>
</footer>
<script>(function(){{var b=document.getElementById("theme-toggle"),r=document.documentElement;function s(){{var l=r.dataset.theme==="light",t=l?"Switch to dark mode":"Switch to light mode";b.setAttribute("aria-label",t);b.title=t}}s();b.addEventListener("click",function(){{r.dataset.theme=r.dataset.theme==="light"?"dark":"light";try{{localStorage.setItem("theme",r.dataset.theme)}}catch(x){{}}s()}})}})();</script>
{scripts}
</body>
</html>
"""


def link_row(entry, prefix):
    title = e(entry["title"])
    a = f'<a href="{e(entry["url"])}" rel="noopener">{title}</a>' if entry["url"].startswith("https://") else title
    topics = ", ".join(e(t) for t in entry["topics"])
    return (f'<li><div class="when">{fmt_date(entry["added"])}</div><div><div class="title">{a}</div>'
            f'<div class="meta">{TYPE_ONE.get(entry["type"], e(entry["type"]))} / {topics}</div></div></li>')


def pub_row(p, prefix):
    links = "".join(f'<a href="{e(href(u, prefix))}">{e(label)}</a>' for label, u in (p.get("links") or {}).items())
    links = f'<div class="links">{links}</div>' if links else ""
    return (f'<li><div class="when"><b>{e(p.get("year"))}</b>{e(p.get("kind", ""))}</div><div>'
            f'<div class="title">{e(p["title"])}{sample_tag(p)}</div>'
            f'<div class="byline">{e(p.get("authors", ""))}. <em>{e(p.get("venue", ""))}</em></div>'
            f'{links}</div></li>')


def news_row(n):
    return (f'<li><div class="when">{fmt_date(n["date"])}</div><div><p style="margin:0">{e(n["text"])}{sample_tag(n)}</p></div></li>')


def initials(name):
    parts = [p for p in re.split(r"\s+", name.strip()) if p]
    return "".join(p[0] for p in parts[:2]).upper() or "?"


def main():
    out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "_site"))
    lab = json.load(open(os.path.join(ROOT, "lab.json"), encoding="utf-8"))
    links = json.load(open(os.path.join(ROOT, "links.json"), encoding="utf-8"))
    known = {t for ts in links["sections"].values() for t in ts}
    errors = []
    for t in lab.get("themes", []):  # a theme covers a whole library area ("section") or a list of topics
        if t.get("section"):
            if t["section"] in links["sections"]:
                t["topics"] = list(links["sections"][t["section"]])
            else:
                errors.append(f'theme "{t["title"]}": unknown library area "{t["section"]}"; areas: {", ".join(links["sections"])}')
                t["topics"] = []
    errors += [f'theme "{t["title"]}": unknown library topic "{x}"' for t in lab.get("themes", []) for x in t["topics"] if x not in known]
    for k in ("name", "mission", "themes", "people", "publications", "news"):
        if k not in lab:
            errors.append(f'lab.json is missing "{k}"')
    if errors:
        sys.exit("lab.json problems:\n  " + "\n  ".join(errors) + f"\nKnown topics: {', '.join(sorted(known))}")

    live = sorted((x for x in links["entries"] if x.get("status") != "dead"), key=lambda x: (x["added"], x["id"]), reverse=True)
    def in_theme(theme):
        ts = set(theme["topics"])
        return [x for x in live if ts & set(x["topics"])]
    site_url = lab.get("site_url", "")
    pubs = sorted(lab["publications"], key=lambda p: -int(p.get("year") or 0))
    news = sorted(lab["news"], key=lambda n: n["date"], reverse=True)
    first = min(x["added"] for x in links["entries"])

    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    def write(path, text):
        full = os.path.join(out, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, "w", encoding="utf-8").write(text)

    # Home: the hero is a map of the library (every link a dot, by topic and area of AI)
    sec_of = {t: s for s, ts in links["sections"].items() for t in ts}
    areas = [s for s in links["sections"] if s not in ("Learning Resources", "Off-topic & Misc")]
    labels = [next((t["title"] for t in lab["themes"] if t.get("section") == a), a) for a in areas]
    in_areas = [x for x in live if any(sec_of.get(t) in areas for t in x["topics"])]
    d0 = datetime.date.fromisoformat(min(x["added"] for x in in_areas))
    d1 = datetime.date.fromisoformat(max(x["added"] for x in in_areas))
    span = max(1, (d1 - d0).days)
    per_topic = {t: [] for a in areas for t in links["sections"][a]}
    for x in in_areas:  # newest first, so each topic keeps its newest links at its center
        primary = next(t for t in x["topics"] if sec_of.get(t) in areas)
        per_topic[primary].append(round((datetime.date.fromisoformat(x["added"]) - d0).days / span, 2))
    map_topics = [{"n": t, "a": areas.index(sec_of[t]), "f": f} for t, f in per_topic.items() if f]
    index = {t["n"]: i for i, t in enumerate(map_topics)}
    shared = {}
    for x in in_areas:
        ts = sorted({index[t] for t in x["topics"] if t in index})
        for i in range(len(ts)):
            for j in range(i + 1, len(ts)):
                shared[(ts[i], ts[j])] = shared.get((ts[i], ts[j]), 0) + 1
    map_data = {"areas": areas, "labels": labels, "topics": map_topics, "base": "library/",
                "bridges": [[i, j, w] for (i, j), w in sorted(shared.items())]}
    map_json = json.dumps(map_data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    n_dots = sum(len(t["f"]) for t in map_topics)
    themes_html = "".join(
        f'<li><h3>{e(t["title"])}</h3><p>{e(t["summary"])}</p>'
        f'<p class="count"><a href="{e(theme_link(t, ""))}">{len(in_theme(t))} links in the library</a></p></li>'
        for t in lab["themes"])
    home = f"""
<script>if(/^#(q|section|topic|topics|type|since|sort|dead)=/.test(location.hash))location.replace("library/"+location.hash);</script>
<section class="hero" aria-labelledby="lab-name">
 <canvas id="map" role="img" aria-label="A map of our library: {n_dots:,} links in {len(map_topics)} topics across {len(areas)} areas of AI, colored by when each was added."></canvas>
 <div class="wrap hero-inner">
  <h1 id="lab-name">{e(lab["name"])}</h1>
  <p class="descriptor">{e(lab.get("descriptor", ""))}</p>
  <p class="mission">{e(lab["mission"])}</p>
  <div class="actions"><a class="button primary" href="library/">Search the library</a><a class="button quiet" href="research/">Read about our research</a></div>
 </div>
 <div class="figure-note">
  <p>Our library as a map. Each dot is one of the {n_dots:,} papers, repositories and tools we have collected, grouped by
  topic and by area of AI; lines join topics that share links. Color shows when we added each one.
  Point at a topic to see its name, and select it to open it.</p>
  <div class="legend" aria-hidden="true"><span>{fmt_date(d0.isoformat()[:7])}</span><i></i><span>{fmt_date(d1.isoformat()[:7])}</span></div>
 </div>
</section>
<div class="wrap">
 <section class="section" aria-labelledby="h-research"><h2 id="h-research"><a href="research/">Research</a></h2>
  <ul class="themes">{themes_html}</ul></section>
 <section class="section" aria-labelledby="h-work"><h2 id="h-work"><a href="publications/">Selected work</a></h2>
  <div><ul class="rows">{"".join(pub_row(p, "") for p in pubs[:3])}</ul>
  <p class="more"><a href="publications/">All publications and software</a></p></div></section>
 <section class="section" aria-labelledby="h-library"><h2 id="h-library"><a href="library/">New in the library</a></h2>
  <div><p class="lede">Papers, repositories, courses and tools we read and use, {len(live):,} so far, collected since {fmt_date(first[:7])}.</p>
  <ul class="rows">{"".join(link_row(x, "") for x in live[:6])}</ul>
  <p class="more"><a href="library/">Search all {len(live):,} links</a></p></div></section>
 <section class="section" aria-labelledby="h-news"><h2 id="h-news">News</h2>
  <ul class="rows">{"".join(news_row(n) for n in news[:4])}</ul></section>
 <section class="section about" aria-labelledby="h-about"><h2 id="h-about">About</h2>
  <div><p>{e(lab.get("about", ""))}</p><p><a href="people/">Meet the people</a></p></div></section>
</div>
<script type="application/json" id="map-data">{map_json}</script>"""
    write("index.html", layout(lab, title="", body=home, over=True, canonical=site_url,
                               scripts='<script src="assets/hero.js" defer></script>'))

    # Research
    p = "../"
    blocks = []
    for t in lab["themes"]:
        items = in_theme(t)
        blocks.append(f"""<section class="section"><h2>{e(t["title"])}</h2><div>
  <p class="lede" style="color:var(--text)">{e(t["summary"])}</p>
  <ul class="rows">{"".join(link_row(x, p) for x in items[:5])}</ul>
  <p class="more"><a href="{e(theme_link(t, p))}">All {len(items)} links on {e(t["title"].lower())}</a></p></div></section>""")
    body = f"""<div class="wrap"><div class="page-title"><h1>Research</h1><p>{e(lab["mission"])}</p></div>{"".join(blocks)}</div>"""
    write("research/index.html", layout(lab, title="Research", body=body, current="research/", prefix=p,
                                        canonical=site_url + "research/"))

    # Publications
    body = f"""<div class="wrap"><div class="page-title"><h1>Publications and software</h1>
<p>Papers, preprints and the tools we share.</p></div>
<section class="section"><h2>All work</h2><ul class="rows">{"".join(pub_row(x, p) for x in pubs)}</ul></section></div>"""
    write("publications/index.html", layout(lab, title="Publications", body=body, current="publications/", prefix=p,
                                            canonical=site_url + "publications/"))

    # People
    cards = []
    for person in lab["people"]:
        pic = (f'<img src="{e(href(person["photo"], p))}" alt="">' if person.get("photo")
               else f'<div class="monogram" aria-hidden="true">{e(initials(person["name"]))}</div>')
        plinks = "".join(f'<a href="{e(u)}">{e(k)}</a>' for k, u in (person.get("links") or {}).items())
        plinks = f'<div class="links">{plinks}</div>' if plinks else ""
        cards.append(f'<li>{pic}<h3>{e(person["name"])}{sample_tag(person)}</h3><p class="role">{e(person.get("role", ""))}</p>'
                     f'<p>{e(person.get("bio", ""))}</p>{plinks}</li>')
    body = f"""<div class="wrap"><div class="page-title"><h1>People</h1></div>
<section class="section"><h2>Team</h2><ul class="people">{"".join(cards)}</ul></section></div>"""
    write("people/index.html", layout(lab, title="People", body=body, current="people/", prefix=p,
                                      canonical=site_url + "people/"))

    # Library
    lib = open(os.path.join(SITE, "library.html"), encoding="utf-8").read()
    lib = lib.replace("{{count}}", f"{len(live):,}").replace("{{since}}", fmt_date(first[:7]))
    write("library/index.html", layout(lab, title="Library", body=lib, current="library/", prefix=p,
                                       description=f"Search {len(live):,} curated, dated links across all areas of AI research.",
                                       canonical=site_url + "library/", scripts=f'<script src="{p}assets/library.js" defer></script>'))

    # 404 (served for any missing path, so it uses absolute links)
    base = lab.get("base_path", "/")
    body = f"""<div class="wrap"><div class="page-title"><h1>Page not found</h1>
<p>Nothing lives at this address. Go to the <a href="{e(base)}">home page</a> or <a href="{e(base)}library/">search the library</a>.</p></div></div>"""
    write("404.html", layout(lab, title="Page not found", body=body, prefix=base))

    # Assets and data files
    shutil.copytree(os.path.join(SITE, "assets"), os.path.join(out, "assets"))
    for f in ("links.json", "llms.txt", "llms-full.txt", "README.md", "AGENTS.md", ".nojekyll"):
        if os.path.exists(os.path.join(ROOT, f)):
            shutil.copy2(os.path.join(ROOT, f), os.path.join(out, f))
    shutil.copytree(os.path.join(ROOT, "topics"), os.path.join(out, "topics"))
    if site_url:
        pages = ["", "research/", "publications/", "people/", "library/"]
        today = datetime.date.today().isoformat()
        write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
              + "".join(f"<url><loc>{e(site_url + x)}</loc><lastmod>{today}</lastmod></url>\n" for x in pages) + "</urlset>\n")
    n_files = sum(len(fs) for _, _, fs in os.walk(out))
    print(f"site built in {os.path.relpath(out, ROOT)}: {n_files} files, {len(lab['themes'])} themes, "
          f"{len(lab['people'])} people, {len(pubs)} publications, {len(live)} library links"
          + (" (draft: sample-content banner on)" if lab.get("draft") else ""))


if __name__ == "__main__":
    main()
