// Library search over links.json. Same matching as scripts/query.py: case, hyphens and a
// plural "s" are ignored, and every word must match. State lives in the URL hash so searches
// can be shared: #q=..&section=..&topic=..&topics=A|B&type=..&since=..&sort=..&dead=1
(() => {
  const PAGE = 100;
  const $ = (id) => document.getElementById(id);
  const els = { q: $("q"), section: $("section"), topic: $("topic"), type: $("type"), since: $("since"),
                sort: $("sort"), dead: $("dead"), status: $("status"), results: $("results"), more: $("more") };
  let data = null, entries = [], shown = PAGE, current = [], topicSet = null, topicLabel = "", lastHash = "";

  const norm = (s) => (s || "").toLowerCase().replace(/[-_/.,:;()\[\]"']+/g, " ").split(/\s+/).filter(Boolean)
    .map((w) => (w.length > 3 && w.endsWith("s") && !w.endsWith("ss") ? w.slice(0, -1) : w)).join(" ");
  const TYPE_NAMES = { paper: "Papers", repo: "Repositories", web: "Web pages", blog: "Blog posts", book: "Books",
    course: "Courses", model: "Models", demo: "Demos", video: "Videos", profile: "Profiles", dataset: "Datasets" };
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const fmtDate = (d) => `${+d.slice(8, 10)} ${MONTHS[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`;

  function option(sel, value, label) {
    const o = document.createElement("option"); o.value = value; o.textContent = label; sel.appendChild(o);
  }
  function fillTopics() {
    const keep = els.topic.value;
    els.topic.length = 1;
    const counts = {};
    for (const e of entries) for (const t of e.topics) counts[t] = (counts[t] || 0) + 1;
    const sections = els.section.value ? [els.section.value] : Object.keys(data.sections);
    for (const s of sections) for (const t of data.sections[s] || []) if (counts[t]) option(els.topic, t, `${t} (${counts[t]})`);
    els.topic.value = [...els.topic.options].some((o) => o.value === keep) ? keep : "";
  }
  function readHash() {
    const p = new URLSearchParams(location.hash.slice(1));
    els.q.value = p.get("q") || "";
    for (const k of ["section", "type", "since", "sort"]) if (p.get(k)) els[k].value = p.get(k);
    fillTopics();
    if (p.get("topic")) els.topic.value = p.get("topic");
    els.dead.checked = p.get("dead") === "1";
    const many = (p.get("topics") || "").split("|").filter(Boolean);
    topicSet = many.length ? new Set(many) : null;
    topicLabel = p.get("theme") || many.join(", ");
  }
  function writeHash() {
    const p = new URLSearchParams();
    if (els.q.value.trim()) p.set("q", els.q.value.trim());
    for (const k of ["section", "topic", "type", "since"]) if (els[k].value) p.set(k, els[k].value);
    if (topicSet) { p.set("topics", [...topicSet].join("|")); if (topicLabel) p.set("theme", topicLabel); }
    if (els.sort.value !== "new") p.set("sort", els.sort.value);
    if (els.dead.checked) p.set("dead", "1");
    const h = p.toString();
    history.replaceState(null, "", h ? "#" + h : location.pathname + location.search);
    lastHash = location.hash;
  }

  function search() {
    const terms = els.q.value.split(/\s+/).map(norm).filter(Boolean);
    const cutoff = els.since.value ? new Date(Date.now() - els.since.value * 864e5).toISOString().slice(0, 10) : "";
    const out = [];
    for (const e of entries) {
      if (!els.dead.checked && e.status === "dead") continue;
      if (els.section.value && e.section !== els.section.value) continue;
      if (els.topic.value && !e.topics.includes(els.topic.value)) continue;
      if (topicSet && !e.topics.some((t) => topicSet.has(t))) continue;
      if (els.type.value && e.type !== els.type.value) continue;
      if (cutoff && e.added < cutoff) continue;
      let score = 0, all = true;
      for (const t of terms) {
        const a = e._title.includes(t), b = e._rest.includes(t);
        if (!a && !b) { all = false; break; }
        score += (a ? 3 : 0) + (b ? 1 : 0);
      }
      if (all) out.push([score, e]);
    }
    if (els.sort.value === "match" && terms.length) out.sort((a, b) => b[0] - a[0] || (a[1].added < b[1].added ? 1 : -1));
    else out.sort((a, b) => (a[1].added < b[1].added ? 1 : a[1].added > b[1].added ? -1 : 0));
    current = out.map((x) => x[1]);
    shown = PAGE;
    render();
    writeHash();
  }

  function render() {
    els.results.textContent = "";
    const frag = document.createDocumentFragment();
    for (const e of current.slice(0, shown)) {
      const li = document.createElement("li");
      const t = document.createElement("div"); t.className = "title";
      const a = document.createElement("a");
      a.textContent = e.title;  // external text: always as text, never as HTML
      if (/^https:\/\//.test(e.url)) { a.href = e.url; a.rel = "noopener noreferrer"; }
      t.appendChild(a); li.appendChild(t);
      const m = document.createElement("div"); m.className = "meta";
      const bits = [TYPE_NAMES[e.type] ? TYPE_NAMES[e.type].replace(/s$/, "").replace(/ie$/, "y") : e.type,
                    e.topics.join(", "), "added " + fmtDate(e.added)];
      if (e.stars != null) bits.push(`${e.stars.toLocaleString()} stars`);
      m.textContent = bits.join(" / ");
      if (e.status === "dead") { const s = document.createElement("span"); s.className = "dead"; s.textContent = " / link no longer works"; m.appendChild(s); }
      li.appendChild(m);
      const text = e.why || e.summary || e.note;
      if (text) { const p = document.createElement("p"); p.className = "summary"; p.textContent = text; li.appendChild(p); }
      frag.appendChild(li);
    }
    els.results.appendChild(frag);
    const n = current.length;
    els.status.textContent = n ? `${n.toLocaleString()} link${n === 1 ? "" : "s"}` + (n > shown ? `, showing the first ${shown}` : "")
                               : "No links match. Try fewer words, or clear a filter.";
    if (topicSet) {
      const b = document.createElement("button");
      b.type = "button"; b.textContent = "show all topics";
      b.addEventListener("click", () => { topicSet = null; topicLabel = ""; search(); });
      els.status.append(` in ${topicLabel}. `, b);
    }
    els.more.hidden = n <= shown;
  }

  fetch("../links.json").then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then((d) => {
    data = d;
    entries = d.entries.map((e) => Object.assign({}, e, {
      _title: norm(e.title),
      _rest: norm([e.why, e.summary, e.note, e.topics.join(" "), e.repo, e.url].filter(Boolean).join(" ")),
    }));
    for (const s of Object.keys(d.sections)) option(els.section, s, s);
    const types = {};
    for (const e of entries) if (e.status !== "dead") types[e.type] = (types[e.type] || 0) + 1;
    Object.entries(types).sort((a, b) => b[1] - a[1]).forEach(([t, n]) => option(els.type, t, `${TYPE_NAMES[t] || t} (${n})`));
    readHash();
    search();
  }).catch(() => {
    els.status.textContent = "The library could not be loaded. Reload the page; if it keeps failing, the links are also in links.json on GitHub.";
  });

  let timer;
  els.q.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(search, 120); });
  els.section.addEventListener("change", () => { fillTopics(); search(); });
  for (const k of ["topic", "type", "since", "sort", "dead"]) els[k].addEventListener("change", search);
  els.more.addEventListener("click", () => { shown += PAGE; render(); });
  window.addEventListener("hashchange", () => {
    if (!data || location.hash === lastHash) return;
    lastHash = location.hash; readHash(); search(); lastHash = location.hash;
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "/" && document.activeElement !== els.q) { ev.preventDefault(); els.q.focus(); }
  });
})();
