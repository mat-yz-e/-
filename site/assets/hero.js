// The home page's elastic network: KRAS (PDB 4OBE) C-alpha atoms joined by springs.
// Data comes from scripts/make_hero.py, embedded in the page as #enm-data.
// Motion: the lowest normal modes of the anisotropic network model, plus a slow turn.
// Pointer: pushes residues; the push spreads through the springs (Kirchhoff coupling) and decays.
(() => {
  const canvas = document.getElementById("enm");
  const dataEl = document.getElementById("enm-data");
  if (!canvas || !dataEl || !canvas.getContext) return;
  const D = JSON.parse(dataEl.textContent);
  const N = D.n, ctx = canvas.getContext("2d");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Springs: backbone (i, i+1) and contacts within 7.5 A
  const nbr = Array.from({ length: N }, () => []);
  for (let i = 0; i < N - 1; i++) { nbr[i].push(i + 1); nbr[i + 1].push(i); }
  const contacts = D.contacts;
  for (const [i, j] of contacts) { nbr[i].push(j); nbr[j].push(i); }
  let R = 0;
  for (const p of D.pos) R = Math.max(R, Math.hypot(p[0], p[1], p[2]));

  // Mobility colors from the page's CSS tokens
  let col = null, nodeRGB = [];
  const hex = (h) => { h = h.trim().replace("#", ""); const n = parseInt(h, 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
  const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  const rgba = (c, a) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a.toFixed(3)})`;
  function readColors() {
    const cs = getComputedStyle(document.documentElement);
    col = { rigid: hex(cs.getPropertyValue("--rigid")), mid: hex(cs.getPropertyValue("--mid")),
            mobile: hex(cs.getPropertyValue("--mobile")), text: hex(cs.getPropertyValue("--text")) };
    nodeRGB = D.mobility.map((m) => {
      const t = Math.pow(m, 0.7); // most residues are rigid; lift the mid range a little
      return t < 0.5 ? lerp(col.rigid, col.mid, t / 0.5) : lerp(col.mid, col.mobile, (t - 0.5) / 0.5);
    });
  }

  // Layout
  let W = 0, H = 0, cx = 0, cy = 0, scale = 1, narrow = false;
  function resize() {
    const r = canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = r.width; H = r.height;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    narrow = W < 820;
    cx = narrow ? W * 0.5 : W * 0.66;
    cy = narrow ? Math.min(H * 0.27, 200) : H * 0.47;
    scale = (narrow ? Math.min(W * 0.42, 165) : Math.min(W * 0.31, H * 0.44)) / R;
    if (!running) draw(t0);
  }

  // Normal-mode playback
  const modes = D.modes, PERIOD = 8; // seconds for the slowest mode
  const amp = modes.map((m) => 2.8 / m.freq); // switch II swings ~3-4 A, most residues well under 1 A; bonds stay under ~5.5 A
  const phase = modes.map((_, k) => k * 1.9);
  const S = new Float32Array(N * 3);          // screen x, y and depth
  const off = new Float32Array(N * 2);        // pointer-driven offsets (px)
  const vel = new Float32Array(N * 2);
  const order = Array.from({ length: N }, (_, i) => i);

  function project(t) {
    const th = 0.55 + (reduce ? 0 : t * 0.045), c = Math.cos(th), s = Math.sin(th);
    const tilt = -0.32, ct = Math.cos(tilt), st = Math.sin(tilt);
    const q = modes.map((m, k) => (reduce ? 0 : amp[k] * Math.sin((2 * Math.PI * m.freq * t) / PERIOD + phase[k])));
    for (let i = 0; i < N; i++) {
      let x = D.pos[i][0], y = D.pos[i][1], z = D.pos[i][2];
      for (let k = 0; k < modes.length; k++) {
        const v = modes[k].vec[i]; x += q[k] * v[0]; y += q[k] * v[1]; z += q[k] * v[2];
      }
      const x1 = x * c + z * s, z1 = -x * s + z * c;
      const y2 = y * ct - z1 * st, z2 = y * st + z1 * ct;
      S[3 * i] = cx + x1 * scale + off[2 * i];
      S[3 * i + 1] = cy - y2 * scale + off[2 * i + 1];
      S[3 * i + 2] = z2 / R; // -1 (far) .. 1 (near)
    }
  }

  // Pointer: push residues near the pointer in the direction it moves; springs spread the push
  let px = -1e9, py = -1e9, pvx = 0, pvy = 0, kick = 0;
  const pos = (e) => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  canvas.addEventListener("pointermove", (e) => {
    const [x, y] = pos(e);
    if (px > -1e8) { pvx += x - px; pvy += y - py; }
    px = x; py = y;
  });
  canvas.addEventListener("pointerdown", (e) => { [px, py] = pos(e); kick = 1; });
  canvas.addEventListener("pointerleave", () => { px = py = -1e9; pvx = pvy = 0; });

  const KA = 0.012, KS = 0.05, DAMP = 0.86, RADIUS = 120;
  function physics() {
    for (let i = 0; i < N; i++) {
      let fx = -KA * off[2 * i], fy = -KA * off[2 * i + 1];
      for (const j of nbr[i]) { fx += KS * (off[2 * j] - off[2 * i]); fy += KS * (off[2 * j + 1] - off[2 * i + 1]); }
      if (px > -1e8) {
        const dx = S[3 * i] - px, dy = S[3 * i + 1] - py, d = Math.hypot(dx, dy) + 1e-6;
        if (d < RADIUS) {
          const w = (1 - d / RADIUS) ** 2;
          fx += w * (0.3 * pvx + kick * 9 * dx / d);
          fy += w * (0.3 * pvy + kick * 9 * dy / d);
        }
      }
      vel[2 * i] = (vel[2 * i] + fx) * DAMP; vel[2 * i + 1] = (vel[2 * i + 1] + fy) * DAMP;
    }
    for (let i = 0; i < 2 * N; i++) off[i] += vel[i];
    pvx *= 0.5; pvy *= 0.5; kick = 0;
  }

  function draw(t) {
    project(t);
    ctx.clearRect(0, 0, W, H);
    ctx.globalAlpha = narrow ? 0.9 : 1;
    // springs
    ctx.lineWidth = 0.75;
    ctx.strokeStyle = rgba(col.text, 0.11);
    ctx.beginPath();
    for (const [i, j] of contacts) { ctx.moveTo(S[3 * i], S[3 * i + 1]); ctx.lineTo(S[3 * j], S[3 * j + 1]); }
    ctx.stroke();
    // stretched springs light up
    ctx.lineWidth = 1.1;
    for (const [i, j] of contacts) {
      const strain = Math.hypot(off[2 * i] - off[2 * j], off[2 * i + 1] - off[2 * j + 1]);
      if (strain > 1.5) {
        ctx.strokeStyle = rgba(col.mobile, Math.min(0.85, strain / 14));
        ctx.beginPath(); ctx.moveTo(S[3 * i], S[3 * i + 1]); ctx.lineTo(S[3 * j], S[3 * j + 1]); ctx.stroke();
      }
    }
    // backbone, colored by mobility
    ctx.lineCap = "round";
    for (let i = 0; i < N - 1; i++) {
      const dz = (S[3 * i + 2] + S[3 * i + 5]) / 2;
      ctx.lineWidth = 1.4 + 1.3 * (dz + 1) / 2;
      ctx.strokeStyle = rgba(lerp(nodeRGB[i], nodeRGB[i + 1], 0.5), 0.35 + 0.5 * (dz + 1) / 2);
      ctx.beginPath(); ctx.moveTo(S[3 * i], S[3 * i + 1]); ctx.lineTo(S[3 * i + 3], S[3 * i + 4]); ctx.stroke();
    }
    // residues, far to near
    order.sort((a, b) => S[3 * a + 2] - S[3 * b + 2]);
    for (const i of order) {
      const z = (S[3 * i + 2] + 1) / 2;
      ctx.fillStyle = rgba(nodeRGB[i], 0.45 + 0.55 * z);
      ctx.beginPath(); ctx.arc(S[3 * i], S[3 * i + 1], 1.7 + 2.2 * z, 0, 6.2832); ctx.fill();
    }
    ctx.globalAlpha = 1;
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
  new ResizeObserver(resize).observe(canvas);
  resize();
  new MutationObserver(() => { readColors(); if (!running) draw(t0); })
    .observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  new IntersectionObserver((es) => { visible = es[0].isIntersecting; setRunning(true); }).observe(canvas);
  document.addEventListener("visibilitychange", () => setRunning(true));
  setRunning(true);
})();
