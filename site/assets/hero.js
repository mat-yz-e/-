// Home page: a living map of the library. Every dot is one link (a paper, repository, course
// or tool). Dots gather into topics, topics into the seven areas of AI. Color shows when a link
// was added, blue for the oldest and amber for the newest; each topic keeps its newest links at
// its center. Lines join topics that share links. Data is embedded as #map-data by build_site.py.
(() => {
  const canvas = document.getElementById("map");
  const el = document.getElementById("map-data");
  if (!canvas || !el || !canvas.getContext) return;
  const M = JSON.parse(el.textContent);
  const ctx = canvas.getContext("2d");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const T = M.topics, nT = T.length, nA = M.areas.length;
  const nD = T.reduce((n, t) => n + t.f.length, 0);
  const GOLDEN = Math.PI * (3 - Math.sqrt(5));

  // Colors from the page's tokens
  let col = null, dotFill = [], dotDim = [];
  const hex = (h) => { h = h.trim().replace("#", ""); const n = parseInt(h, 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
  const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  const rgba = (c, a) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
  function readColors() {
    const cs = getComputedStyle(document.documentElement);
    const v = (n) => hex(cs.getPropertyValue(n));
    col = { cool: v("--cool"), mid: v("--mid"), warm: v("--warm"), text: v("--text"), ink: v("--ink"), muted: v("--muted"), link: v("--link") };
    dotFill = []; dotDim = [];
    for (const t of T) for (const f of t.f) {
      const c = f < 0.5 ? lerp(col.cool, col.mid, f / 0.5) : lerp(col.mid, col.warm, (f - 0.5) / 0.5);
      dotFill.push(rgba(c, 0.95)); dotDim.push(rgba(c, 0.3));
    }
  }

  // Layout: area anchors on an ellipse, topics pulled to their area, kept apart, inside the frame
  let W = 0, H = 0, narrow = false, cx = 0, cy = 0, mw = 0, mh = 0, s = 1;
  const FX = new Float32Array(nT), FY = new Float32Array(nT), RR = new Float32Array(nT);
  let areaLabels = [];
  function layout() {
    const r = canvas.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = r.width; H = r.height;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    narrow = W < 820;
    if (narrow) { mw = W * 0.94; mh = Math.min(420, H * 0.54); cx = W / 2; cy = mh / 2 + 14; }
    else {        // keep clear of the header above and the caption below
      const top = 96, bottom = H - 200;
      mw = Math.min(W * 0.54, 860); mh = Math.max(320, bottom - top);
      cx = W - mw / 2 - Math.max(24, W * 0.035); cy = top + mh / 2;
    }
    s = Math.sqrt((0.2 * mw * mh) / (Math.PI * nD));
    for (let i = 0; i < nT; i++) RR[i] = s * Math.sqrt(T[i].f.length) + 1.5;
    const ax = [], ay = [];
    for (let a = 0; a < nA; a++) {
      const th = -Math.PI / 2 + ((a + 0.5) * 2 * Math.PI) / nA;
      ax.push(cx + mw * 0.34 * Math.cos(th)); ay.push(cy + mh * 0.33 * Math.sin(th));
    }
    let seed = 11;
    const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < nT; i++) { FX[i] = ax[T[i].a] + (rnd() - 0.5) * 40; FY[i] = ay[T[i].a] + (rnd() - 0.5) * 40; }
    const PAD = narrow ? 3 : 5;
    for (let it = 0; it < 360; it++) {
      const k = 0.035 * (1 - it / 360) + 0.006;
      for (let i = 0; i < nT; i++) { FX[i] += (ax[T[i].a] - FX[i]) * k; FY[i] += (ay[T[i].a] - FY[i]) * k; }
      for (const [i, j] of M.bridges) {
        const dx = FX[j] - FX[i], dy = FY[j] - FY[i], d = Math.hypot(dx, dy) || 1;
        const f = ((d - (RR[i] + RR[j] + PAD * 6)) / d) * 0.004;
        FX[i] += dx * f; FY[i] += dy * f; FX[j] -= dx * f; FY[j] -= dy * f;
      }
      for (let i = 0; i < nT; i++) for (let j = i + 1; j < nT; j++) {
        // more room between areas than inside one, so each area reads as its own island
        const dx = FX[j] - FX[i], dy = FY[j] - FY[i], d = Math.hypot(dx, dy) || 0.01;
        const m = RR[i] + RR[j] + (T[i].a === T[j].a ? PAD : PAD * 5);
        if (d < m) { const p = ((m - d) / d) * 0.5; FX[i] -= dx * p; FY[i] -= dy * p; FX[j] += dx * p; FY[j] += dy * p; }
      }
      for (let i = 0; i < nT; i++) {
        FX[i] = Math.min(cx + mw / 2 - RR[i], Math.max(cx - mw / 2 + RR[i], FX[i]));
        FY[i] = Math.min(cy + mh / 2 - RR[i], Math.max(cy - mh / 2 + RR[i] + 18, FY[i]));
      }
    }
    areaLabels = [];
    for (let a = 0; a < nA; a++) {
      let top = 1e9, sx = 0, n = 0;
      for (let i = 0; i < nT; i++) if (T[i].a === a) { top = Math.min(top, FY[i] - RR[i]); sx += FX[i]; n++; }
      if (n) areaLabels.push([sx / n, top - 7, M.labels[a]]);
    }
    if (!running) draw(t0);
  }

  // Pointer: dots part around it; pointing at a topic names it; selecting it opens the topic
  const offX = new Float32Array(nD), offY = new Float32Array(nD), DX = new Float32Array(nD), DY = new Float32Array(nD);
  let px = -1e9, py = -1e9, hover = -1, lastType = "mouse";
  const pos = (e) => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const topicAt = (x, y) => { for (let i = 0; i < nT; i++) if (Math.hypot(x - FX[i], y - FY[i]) <= RR[i] + 4) return i; return -1; };
  canvas.addEventListener("pointerdown", (e) => { lastType = e.pointerType; });
  canvas.addEventListener("pointermove", (e) => {
    [px, py] = pos(e);
    if (e.pointerType !== "touch") { hover = topicAt(px, py); canvas.style.cursor = hover >= 0 ? "pointer" : "default"; }
    if (!running) draw(t0);
  });
  canvas.addEventListener("pointerleave", () => { px = py = -1e9; hover = -1; canvas.style.cursor = "default"; if (!running) draw(t0); });
  canvas.addEventListener("click", (e) => {
    const [x, y] = pos(e), i = topicAt(x, y);
    if (i < 0) { hover = -1; if (!running) draw(t0); return; }
    if (lastType === "touch" && hover !== i) { hover = i; if (!running) draw(t0); return; } // first tap names it
    window.location.href = M.base + "#topic=" + encodeURIComponent(T[i].n);
  });

  function physics() {
    const RAD = narrow ? 50 : 70;
    for (let d = 0; d < nD; d++) {
      offX[d] *= 0.9; offY[d] *= 0.9;
      if (px > -1e8) {
        const dx = DX[d] - px, dy = DY[d] - py, dist = Math.hypot(dx, dy) + 1e-3;
        if (dist < RAD) { const w = (1 - dist / RAD) ** 2 * 2.4; offX[d] += (dx / dist) * w; offY[d] += (dy / dist) * w; }
      }
    }
  }

  const ease = (x) => 1 - Math.pow(1 - x, 3);
  function draw(t) {
    if (!col) return;
    const e = reduce ? 1 : ease(Math.min(1, t / 1.6));
    ctx.clearRect(0, 0, W, H);
    const at = (i) => [cx + (FX[i] - cx) * e, cy + (FY[i] - cy) * e];
    // links shared between topics
    for (const [i, j] of M.bridges) {
      const on = hover === i || hover === j;
      const [x1, y1] = at(i), [x2, y2] = at(j);
      ctx.strokeStyle = on ? rgba(col.link, 0.85) : rgba(col.text, 0.14 * e);
      ctx.lineWidth = on ? 1.5 : 1;
      ctx.beginPath(); ctx.moveTo(x1, y1);
      ctx.quadraticCurveTo((x1 + x2) / 2, (y1 + y2) / 2 - Math.hypot(x2 - x1, y2 - y1) * 0.18, x2, y2);
      ctx.stroke();
    }
    // dots, newest at each topic's center
    const dr = Math.max(1.05, s * 0.5) * (0.35 + 0.65 * e);
    let d = 0;
    for (let i = 0; i < nT; i++) {
      const [x0, y0] = at(i), k = T[i].f.length, R = (RR[i] - 1.5) * e;
      const rot = reduce ? 0 : t * 0.05 * (i % 2 ? 1 : -1) * (14 / (RR[i] + 14));
      const dim = hover >= 0 && hover !== i;
      for (let j = 0; j < k; j++, d++) {
        const rho = R * Math.sqrt((j + 0.5) / k), th = j * GOLDEN + rot;
        const x = x0 + rho * Math.cos(th) + offX[d], y = y0 + rho * Math.sin(th) + offY[d];
        DX[d] = x; DY[d] = y;
        ctx.fillStyle = dim ? dotDim[d] : dotFill[d];
        ctx.beginPath(); ctx.arc(x, y, dr, 0, 6.2832); ctx.fill();
      }
    }
    // area names
    ctx.textAlign = "center"; ctx.lineJoin = "round";
    ctx.font = `italic 400 ${narrow ? 12.5 : 15}px "STIX Two Text", Georgia, serif`;
    ctx.globalAlpha = e;
    const placed = [];  // step a name up when it would run into one already drawn
    for (const [x, y, txt] of [...areaLabels].sort((a, b) => b[1] - a[1])) {
      const X = cx + (x - cx) * e, w = ctx.measureText(txt).width + 10, h = narrow ? 15 : 18;
      let Y = cy + (y - cy) * e;
      for (let guard = 0; guard < 6 && placed.some(([px2, py2, pw]) => Math.abs(px2 - X) < (pw + w) / 2 && Math.abs(py2 - Y) < h); guard++) Y -= h;
      placed.push([X, Y, w]);
      ctx.strokeStyle = rgba(col.ink, 0.92); ctx.lineWidth = 5; ctx.strokeText(txt, X, Y);
      ctx.fillStyle = rgba(col.muted, 1); ctx.fillText(txt, X, Y);
    }
    ctx.globalAlpha = 1;
    // the topic under the pointer
    if (hover >= 0) {
      const [x, y] = at(hover), k = T[hover].f.length;
      ctx.strokeStyle = rgba(col.link, 0.95); ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.arc(x, y, RR[hover] + 3, 0, 6.2832); ctx.stroke();
      const label = `${T[hover].n}, ${k} link${k === 1 ? "" : "s"}`;
      ctx.font = `600 ${narrow ? 13 : 14}px "Schibsted Grotesk", system-ui, sans-serif`;
      const ly = Math.max(16, y - RR[hover] - 10);
      ctx.strokeStyle = rgba(col.ink, 0.95); ctx.lineWidth = 6; ctx.strokeText(label, x, ly);
      ctx.fillStyle = rgba(col.text, 1); ctx.fillText(label, x, ly);
    }
  }

  let running = false, visible = true, start = performance.now(), t0 = 0, raf = 0;
  function loop(now) {
    t0 = (now - start) / 1000;
    physics(); draw(t0);
    raf = requestAnimationFrame(loop);
  }
  function setRunning(on) {
    on = on && !reduce && visible && !document.hidden;
    if (on && !running) { running = true; raf = requestAnimationFrame(loop); }
    if (!on && running) { running = false; cancelAnimationFrame(raf); }
  }

  readColors();
  new ResizeObserver(layout).observe(canvas);
  layout();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { if (!running) draw(t0); });
  new MutationObserver(() => { readColors(); if (!running) draw(t0); })
    .observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  new IntersectionObserver((es) => { visible = es[0].isIntersecting; setRunning(true); }).observe(canvas);
  document.addEventListener("visibilitychange", () => setRunning(true));
  setRunning(true);
})();
