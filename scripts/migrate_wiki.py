#!/usr/bin/env python3
"""One-time migration: GitHub wiki pages -> links.json.

WARNING: links.json has been edited since the import (titles fixed, links merged, summaries
added). Re-running this script overwrites all of that; keep it only as a record of the import.

Usage:
    git clone https://github.com/mat-yz-e/-.wiki.git /tmp/wiki
    python scripts/migrate_wiki.py /tmp/wiki links.json [--dead dead_repos.txt]

Reads every page of the wiki, one entry per "> <br> Title </br> / > <br> URL </br>"
block, merges duplicate URLs, dates each link by the first wiki commit that
added it, and writes links.json plus MIGRATION_NOTES.md next to it.
"""
import collections, datetime, hashlib, json, os, re, subprocess, sys
from urllib.parse import urlparse

# ---------------------------------------------------------------- taxonomy
# wiki page file name (without .md)  ->  (clean topic name, section)
PAGES = {
    "AI-Related": ("CS & Theory", "Foundations & Methods"),
    "Causality": ("Causality", "Foundations & Methods"),
    "Complexity": ("CS & Theory", "Foundations & Methods"),
    "Deep-Learning": ("Deep Learning", "Foundations & Methods"),
    "Generalization": ("Generalization", "Foundations & Methods"),
    "Geometric": ("Geometric & Graph Learning", "Foundations & Methods"),
    "Machine-Learning": ("Machine Learning", "Foundations & Methods"),
    "Math": ("Math & Theorem Proving", "Foundations & Methods"),
    "Optimization": ("Optimization", "Foundations & Methods"),
    "Reinforcement-Learning": ("Reinforcement Learning", "Foundations & Methods"),
    "Representation-Learning": ("Deep Learning", "Foundations & Methods"),
    "3D": ("3D", "Models"),
    "Computer-Vision": ("Computer Vision", "Models"),
    "Embeddings": ("Embeddings", "Models"),
    "GenAI": ("GenAI (Image & Video)", "Models"),
    "Generative-Models": ("Generative Models", "Models"),
    "Image-&-Video-Editing": ("GenAI (Image & Video)", "Models"),
    "LLMs": ("LLMs", "Models"),
    "Multimodal": ("Multimodal", "Models"),
    "Reasoning": ("Reasoning", "Models"),
    "Speech": ("Speech", "Models"),
    "Tabular": ("Tabular", "Models"),
    "Time-Series": ("Time Series", "Models"),
    "Transformer": ("Transformer Architectures", "Models"),
    "Translation": ("Translation", "Models"),
    "Vision‐Language-Models": ("Vision-Language Models", "Models"),
    "World-Models": ("World Models", "Models"),
    "Data": ("Data", "Training & Inference"),
    "HPC": ("HPC & Kernels", "Training & Inference"),
    "Inference": ("Inference", "Training & Inference"),
    "Model-Training": ("Model Training", "Training & Inference"),
    "Neural---Compute": ("LLMs", "Models"),
    "Quantization": ("Quantization", "Training & Inference"),
    "Web‐ML": ("Web ML", "Training & Inference"),
    "AI-Software": ("AI Software", "Agents & Tools"),
    "Agents": ("Agents", "Agents & Tools"),
    "Computer-Use": ("Computer Use", "Agents & Tools"),
    "Document-Extraction": ("Document Extraction", "Agents & Tools"),
    "Knowledge-Graphs": ("Knowledge Graphs", "Agents & Tools"),
    "Planning": ("World Models", "Models"),
    "Prompt-Opt": ("Prompt Optimization", "Agents & Tools"),
    "RAG": ("RAG", "Agents & Tools"),
    "Search": ("Search", "Agents & Tools"),
    "Specification": ("Verification & Formal Methods", "Evaluation & Safety"),
    "Tools": ("Tools", "Agents & Tools"),
    "Benchmark-&-Evaluation": ("Benchmarks & Evaluation", "Evaluation & Safety"),
    "Human-&-AI": ("Human & AI", "Evaluation & Safety"),
    "Interpretability": ("Interpretability", "Evaluation & Safety"),
    "Probing": ("Interpretability", "Evaluation & Safety"),
    "Security-&-AI": ("Security", "Evaluation & Safety"),
    "Thrustworty-(--Hallucination‐free)": ("Trustworthiness & Hallucination", "Evaluation & Safety"),
    "Verification": ("Verification & Formal Methods", "Evaluation & Safety"),
    "Agriculture": ("Earth, Agriculture & Geo", "AI for Science"),
    "Biology": ("Biology", "AI for Science"),
    "CAD": ("Engineering & Dynamics", "AI for Science"),
    "Chemistry": ("Chemistry", "AI for Science"),
    "Drug-Discovery": ("Drug Discovery", "AI for Science"),
    "Engineering-&-Dynamics": ("Engineering & Dynamics", "AI for Science"),
    "Finance": ("Finance", "AI for Science"),
    "Fluid": ("PDEs & Simulation", "AI for Science"),
    "Geo-AI": ("Earth, Agriculture & Geo", "AI for Science"),
    "Healthcare": ("Healthcare", "AI for Science"),
    "Materials": ("Materials", "AI for Science"),
    "Molecular-Dynamics": ("Molecular Dynamics", "AI for Science"),
    "Neuroscience": ("Neuroscience", "AI for Science"),
    "PDE-&-Numerical-Simulation": ("PDEs & Simulation", "AI for Science"),
    "Physics": ("Physics", "AI for Science"),
    "Scientific": ("AI Scientists & Research Agents", "AI for Science"),
    "Control-&-Automation": ("Control", "Robotics & Embodied"),
    "Games": ("Games", "Robotics & Embodied"),
    "Robotics": ("Robotics", "Robotics & Embodied"),
    "VL-Action-Models": ("Vision-Language-Action Models", "Robotics & Embodied"),
    "Blogs": ("Blogs", "Learning Resources"),
    "Books": ("Books", "Learning Resources"),
    "Courses": ("Courses", "Learning Resources"),
    "Learning-Resources": ("Courses", "Learning Resources"),
    "Popular-Profiles": ("People & Profiles", "Learning Resources"),
    "Projects": ("Projects & Demos", "Learning Resources"),
    "Uncategorized": ("Uncategorized", "Off-topic & Misc"),
    "Non‐AI": ("Non-AI", "Off-topic & Misc"),
    "_Footer": ("Non-AI", "Off-topic & Misc"),
}
SECTION_ORDER = ["Foundations & Methods", "Models", "Training & Inference", "Agents & Tools",
                 "Evaluation & Safety", "AI for Science", "Robotics & Embodied",
                 "Learning Resources", "Off-topic & Misc"]

# Hand corrections found while reviewing the wiki (keyed by normalized URL).
CORRECTIONS = {
    "github.com/gumyr/build123d": {"title": "build123d: Python parametric CAD (BREP) framework",
                                   "_was": "Parallel and High Performance Computing"},
    "github.com/google-ai-edge/litert": {"title": "LiteRT: Google's on-device runtime for high-performance ML & GenAI on edge platforms",
                                         "_was": "LiteLM Google's on-device runtime ..."},
    "nature.com/articles/s42256-025-01092-w": {"topics": ["Generalization"], "_why": "was Uncategorized"},
    "microsoft.github.io/aiforgoodlab": {"topics": ["Data"], "_why": "was Uncategorized"},
    "librom.net/ddps.html": {"title": "Data-Driven Physical Simulations (DDPS) seminars"},
    "github.com/modalities/modalities": {"topics": ["Model Training"],
                                         "_why": "training framework, was filed under Inference"},
    "github.com/lexsi-labs/tabtune": {"title": "TabTune - A Unified Library for Inference and Fine-Tuning Tabular Foundation Models",
                                      "_was": "Cursor for Minecraft (the Games entry of that name points to the TabTune URL; its real link is missing)",
                                      "drop_topics": ["Games"], "_why": "wrong URL on the Games page"},
    "github.com/github/spec-kit": {"drop_topics": ["Non-AI"], "_why": "spec-driven development for coding agents"},
}

URL_RE = re.compile(r"https?://[^\s<>\)\]\"']+")
MDLINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
TAG_RE = re.compile(r"<\s*/?\s*(br|vr)\s*/?\s*>|<\s*br\s*$|>\s*<\s*br\s*>", re.I)
JUNK = ["Article link copied!"]


def norm(u):
    u = u.strip().rstrip(".,;")
    p = urlparse(u)
    host = p.netloc.lower().removeprefix("www.")
    path = p.path.rstrip("/")
    if host == "github.com":
        path = re.sub(r"\.git$", "", path).lower()
    if host == "arxiv.org":
        m = re.search(r"(\d{4}\.\d{4,5})", path)
        if m:
            return f"arxiv.org/abs/{m.group(1)}"
    q = ("?" + p.query) if p.query and host not in ("github.com",) else ""
    return f"{host}{path}{q}"


BROKEN_TAG_RE = re.compile(r"\s*<\s*[\\/(]?\s*b[rv]?\s*Z?[>Z<]?\s*$|\s*</?\s*b[rv]?\s*[<Z]\s*$", re.I)


def clean_text(s):
    s = TAG_RE.sub(" ", s)
    s = BROKEN_TAG_RE.sub("", s.rstrip())  # typo'd closers: </b>  <\br>  <(br>  </br<  </brZ
    s = re.sub(r"^\s*>\s?", "", s)
    s = MDLINK_RE.sub(r"\1", s)
    for j in JUNK:
        s = s.replace(j, "")
    s = re.sub(r"\s+", " ", s).strip(" > ")
    return s


def derive_title(url):
    p = urlparse(url)
    host = p.netloc.lower().removeprefix("www.")
    parts = [x for x in p.path.split("/") if x]
    if host == "github.com" and len(parts) >= 2:
        return f"{parts[0]}/{parts[1]}"
    if host == "github.com" and parts:
        return f"GitHub: {parts[0]}"
    if parts:
        slug = re.sub(r"-p\d+$|\.html?$", "", parts[-1])
        slug = re.sub(r"[-_]+", " ", slug).strip()
        if slug and not re.fullmatch(r"[0-9a-zA-Z]{20,}", slug):
            return f"{slug[:1].upper()}{slug[1:]} ({host})"
    return host


def infer_type(url, topic):
    p = urlparse(url)
    host = p.netloc.lower().removeprefix("www.")
    path = p.path.lower()
    if topic == "Books":
        return "book"
    if topic == "Courses":
        return "course"
    if topic == "People & Profiles":
        return "profile"
    if host in ("arxiv.org", "openreview.net", "biorxiv.org", "chemrxiv.org", "pnas.org", "science.org",
                "pubs.acs.org", "journals.aps.org", "ieeexplore.ieee.org", "sciencedirect.com",
                "pubmed.ncbi.nlm.nih.gov", "nowpublishers.com", "dl.acm.org", "link.springer.com") \
            or (host == "nature.com" and "/articles/s" in path) or path.endswith(".pdf"):
        return "paper"
    if host == "github.com":
        return "repo" if len([x for x in path.split("/") if x]) >= 2 else "profile"
    if host == "huggingface.co":
        if path.startswith("/blog") or path.startswith("/learn"):
            return "blog"
        if path.startswith("/datasets"):
            return "dataset"
        if path.startswith("/spaces"):
            return "demo"
        if path.startswith("/papers"):
            return "paper"
        return "model"
    if host in ("youtube.com", "youtu.be"):
        return "video"
    if topic == "Blogs" or "blog" in host or "/blog" in path or "/posts/" in path or host.endswith("substack.com") \
            or host in ("medium.com", "lesswrong.com", "notion.site") or host.endswith(".notion.site"):
        return "blog"
    return "web"


def make_id(nurl):
    m = re.fullmatch(r"arxiv\.org/abs/(\d{4}\.\d{4,5})", nurl)
    if m:
        return f"arxiv:{m.group(1)}"
    m = re.fullmatch(r"github\.com/([^/]+/[^/]+)", nurl)
    if m:
        return f"gh:{m.group(1)}"
    return "url:" + hashlib.sha1(nurl.encode()).hexdigest()[:10]


def first_seen_dates(wiki_dir):
    """Earliest commit date in which each normalized URL appears on an added line."""
    out = subprocess.run(["git", "-C", wiki_dir, "log", "--reverse", "-p", "--no-color",
                          "--format=@@COMMIT %ad", "--date=short"],
                         capture_output=True, text=True, check=True).stdout
    seen, date = {}, None
    for line in out.splitlines():
        if line.startswith("@@COMMIT "):
            date = line[9:].strip()
        elif line.startswith("+") and not line.startswith("+++"):
            for u in URL_RE.findall(line):
                seen.setdefault(norm(u), date)
    return seen


def parse_page(text):
    """Yield dicts {title, url, alt_urls, note} from one wiki page."""
    blocks, cur = [], []
    for raw in text.splitlines():
        if raw.strip() in ("", ">"):
            if cur:
                blocks.append(cur)
                cur = []
        else:
            cur.append(raw)
    if cur:
        blocks.append(cur)
    entries = []
    for block in blocks:
        title_parts, urls, alt = [], [], []
        def flush():
            if urls:
                entries.append({"title": " — ".join(t for t in title_parts if t), "url": urls[0],
                                "alt_urls": urls[1:] + alt, "note": None})
        for raw in block:
            for _, u in MDLINK_RE.findall(raw):
                alt.append(u)
            line = clean_text(raw)
            if not line:
                continue
            if re.fullmatch(r"https?://\S+", line):
                u = line.rstrip(".,")
                if u.endswith(")") and u.count("(") < u.count(")"):
                    u = u[:-1]
                urls.append(u)
            elif title_parts and not urls and not raw.lstrip().startswith(">"):
                title_parts[-1] += " " + line  # wrapped continuation of the same title line
            elif urls:  # text after a URL: a note on this entry, or the start of a new one
                if line.lower().startswith(("dependencies", "note", "see also")):
                    pass  # handled below as note
                else:
                    flush()
                    title_parts, urls, alt = [line], [], []
                    continue
                flush()
                entries[-1]["note"] = line
                title_parts, urls, alt = [], [], []
            else:
                title_parts.append(line)
        flush()
    return entries


def main():
    wiki_dir, out_path = sys.argv[1], sys.argv[2]
    dead = set()
    if "--dead" in sys.argv:
        dead = {l.split()[0].lower() for l in open(sys.argv[sys.argv.index("--dead") + 1]) if l.strip()}
    dates = first_seen_dates(wiki_dir)
    today = datetime.date.today().isoformat()
    merged, order = {}, []
    notes = collections.defaultdict(list)
    for fn in sorted(os.listdir(wiki_dir)):
        if not fn.endswith(".md") or fn == "Home.md":
            continue
        page = fn[:-3]
        if page not in PAGES:
            notes["unmapped pages"].append(page)
            continue
        topic, _ = PAGES[page]
        for e in parse_page(open(os.path.join(wiki_dir, fn), encoding="utf-8").read()):
            n = norm(e["url"])
            if n in merged:
                m = merged[n]
                where = "same page" if topic in m["topics"] else "another page"
                notes[f"duplicates merged ({where})"].append(f"{m['title'] or e['url']}  [{page}]")
                if topic not in m["topics"]:
                    m["topics"].append(topic)
                if not m["title"] and e["title"]:
                    m["title"] = e["title"]
                continue
            merged[n] = {"_n": n, "title": e["title"], "url": e["url"], "alt_urls": e["alt_urls"],
                         "note": e["note"], "topics": [topic], "_page": page}
            order.append(n)
    entries = []
    for n in order:
        m = merged[n]
        c = CORRECTIONS.get(n, {})
        flags = []
        if c.get("title"):
            notes["titles corrected"].append(f"{c['title']}  (was: {c.get('_was', m['title'])})")
            m["title"] = c["title"]
        if c.get("topics"):
            notes["moved to a better topic"].append(f"{m['title']} -> {c['topics']} ({c.get('_why', '')})")
            m["topics"] = c["topics"]
        for t in c.get("drop_topics", []):
            if t in m["topics"] and len(m["topics"]) > 1:
                m["topics"].remove(t)
                notes["moved to a better topic"].append(f"{m['title']}: removed from {t} ({c.get('_why', '')})")
        if not m["title"]:
            m["title"] = derive_title(m["url"])
            flags.append("title_derived")
            notes["titles derived from the URL (please replace)"].append(f"{m['title']}  {m['url']}")
        repo = None
        mm = re.fullmatch(r"github\.com/([^/]+)/([^/]+)", n)
        if mm:
            repo = urlparse(m["url"]).path.strip("/").split("/")[:2]
            repo = "/".join(repo).removesuffix(".git")
        arx = re.fullmatch(r"arxiv\.org/abs/(\d{4}\.\d{4,5})", n)
        status = "dead" if repo and repo.lower() in dead else "ok"
        if status == "dead":
            notes["dead links (repo deleted or private)"].append(f"{m['title']}  {m['url']}")
        primary_topic = m["topics"][0]
        section = next(s for p, (t, s) in PAGES.items() if t == primary_topic)
        e = {
            "id": make_id(n),
            "title": m["title"],
            "url": m["url"],
            "type": infer_type(m["url"], primary_topic),
            "section": section,
            "topics": m["topics"],
            "added": dates.get(n, today),
            "why": None,
            "summary": None,
            "status": status,
        }
        if arx:
            e["arxiv"] = arx.group(1)
        if repo:
            e["repo"] = repo
        if m["alt_urls"]:
            e["alt_urls"] = m["alt_urls"]
        if m["note"]:
            e["note"] = m["note"]
        if flags:
            e["flags"] = flags
        entries.append(e)
    # resolve id collisions (e.g. two hash ids, unlikely)
    seen = collections.Counter()
    for e in entries:
        seen[e["id"]] += 1
        if seen[e["id"]] > 1:
            e["id"] += f"-{seen[e['id']]}"
    topics_by_section = collections.OrderedDict((s, []) for s in SECTION_ORDER)
    for t, s in PAGES.values():
        if t not in topics_by_section[s]:
            topics_by_section[s].append(t)
    used = {t for e in entries for t in e["topics"]}
    for s in topics_by_section:
        topics_by_section[s] = sorted((t for t in topics_by_section[s] if t in used), key=str.lower)
    doc = {
        "schema_version": 1,
        "title": "AI Research & Development Links",
        "source": "https://github.com/mat-yz-e/-/wiki",
        "updated": today,
        "sections": topics_by_section,
        "entries": entries,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    # migration notes
    lines = ["# Migration notes", "",
             f"Migrated {len(entries)} unique links from {len(set(m['_page'] for m in merged.values()))} wiki pages "
             f"into `links.json` on {today}. Review the items below once; after that, `links.json` is the source of truth.", ""]
    for k in sorted(notes):
        lines += [f"## {k[:1].upper()}{k[1:]} ({len(notes[k])})", ""] + [f"- {x}" for x in notes[k]] + [""]
    with open(os.path.join(os.path.dirname(os.path.abspath(out_path)), "MIGRATION_NOTES.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"wrote {len(entries)} entries; " + "; ".join(f"{k}: {len(v)}" for k, v in sorted(notes.items())))


if __name__ == "__main__":
    main()
