(() => {
  var U = (t, e) => Math.hypot(t[0] - e[0], t[1] - e[1]);
  var G = (t, e) => t[0] * e[0] + t[1] * e[1] + t[2] * e[2];
  var N = (t) => {
      let e = Math.hypot(t[0], t[1], t[2]) || 1;
      return [t[0] / e, t[1] / e, t[2] / e];
    };
  var Q = 180 / Math.PI;
  function Ie(t = Math.random) {
    let e = t(),
      n = t(),
      s = t(),
      o = [
        Math.sqrt(1 - e) * Math.sin(2 * Math.PI * n),
        Math.sqrt(1 - e) * Math.cos(2 * Math.PI * n),
        Math.sqrt(e) * Math.sin(2 * Math.PI * s),
        Math.sqrt(e) * Math.cos(2 * Math.PI * s),
      ],
      [a, f, l, i] = o;
    return [
      [1 - 2 * (f * f + l * l), 2 * (a * f - l * i), 2 * (a * l + f * i)],
      [2 * (a * f + l * i), 1 - 2 * (a * a + l * l), 2 * (f * l - a * i)],
      [2 * (a * l - f * i), 2 * (f * l + a * i), 1 - 2 * (a * a + f * f)],
    ];
  }
  function re(t) {
    let e = t >>> 0;
    return () => {
      (e |= 0), (e = (e + 1831565813) | 0);
      let n = Math.imul(e ^ (e >>> 15), 1 | e);
      return (n = (n + Math.imul(n ^ (n >>> 7), 61 | n)) ^ n), ((n ^ (n >>> 14)) >>> 0) / 4294967296;
    };
  }
  function H(t) {
    let e = 0,
      n = 0;
    for (; e === 0; ) e = t();
    for (; n === 0; ) n = t();
    return Math.sqrt(-2 * Math.log(e)) * Math.cos(2 * Math.PI * n);
  }
  var ot = [1, 2, 4],
    wn = [
      [0, 1, 2],
      [0, 2, 1],
      [1, 0, 2],
      [1, 2, 0],
      [2, 0, 1],
      [2, 1, 0],
    ],
    De = [],
    kn = (t) => (t[0] > t[1]) + (t[0] > t[2]) + (t[1] > t[2]);
  for (let t of wn)
    for (let e = 0; e < 8; e++) {
      let n = (e & 1) + ((e >> 1) & 1) + ((e >> 2) & 1);
      (kn(t) + n) % 2 ||
        De.push((s) => {
          let o = 0;
          for (let a = 0; a < 3; a++) s & ot[a] && (o |= ot[t[a]]);
          return o ^ e;
        });
    }
  var ct = [];
  for (let t = 0; t < 8; t++)
    for (let e = 0; e < 3; e++) {
      let n = t ^ ot[e];
      n > t && ct.push([t, n, e]);
    }
  var K = [];
  for (let t = 0; t < 3; t++)
    for (let e of [0, 1]) {
      let n = [0, 1, 2].filter((o) => o !== t),
        s = e ? ot[t] : 0;
      K.push({ axis: t, side: e, v: [s, s | ot[n[0]], s | ot[n[0]] | ot[n[1]], s | ot[n[1]]] });
    }
  var xt = (t) => [(t & 1) - 0.5, ((t >> 1) & 1) - 0.5, ((t >> 2) & 1) - 0.5];
  function ce(t, e = {}) {
    let n = e.page || { w: 1600, h: 1e3 };
    for (let s = 0; s < 400; s++) {
      let o = e.f ?? 900 + t() * 2100,
        a = e.c ?? [n.w / 2 + H(t) * 40, n.h / 2 + H(t) * 30],
        f = e.R ?? Ie(t),
        l = e.D ?? [1, 1, 1],
        i = e.sizePx ?? 230 + t() * 200,
        h = e.at ?? [n.w * (0.25 + 0.5 * t()), n.h * (0.28 + 0.44 * t())],
        u = (o / i) * 1,
        x = [((h[0] - a[0]) / o) * u, ((h[1] - a[1]) / o) * u, u],
        b = [...Array(8)].map((m, r) => {
          let v = xt(r);
          return [0, 1, 2].map(
            ($) => f[$][0] * v[0] * l[0] + f[$][1] * v[1] * l[1] + f[$][2] * v[2] * l[2] + x[$],
          );
        });
      if (b.some((m) => m[2] < 0.2 * u)) continue;
      let c = b.map((m) => [a[0] + (o * m[0]) / m[2], a[1] + (o * m[1]) / m[2]]),
        p = K.map((m) => {
          let r = [0, 1, 2].map(($) => f[$][m.axis] * (m.side ? 1 : -1)),
            v = [0, 1, 2].map(($) => m.v.reduce((S, R) => S + b[R][$], 0) / 4);
          return G(r, N(v));
        }),
        k = p.filter((m) => m < 0).length,
        L = e.faces ?? 3;
      if (
        k !== L ||
        p.some((m) => Math.abs(m) < (e.minTilt ?? 0.12)) ||
        c.some((m) => m[0] < 40 || m[0] > n.w - 40 || m[1] < 40 || m[1] > n.h - 40)
      )
        continue;
      let C = 1 / 0;
      for (let m = 0; m < 8; m++) for (let r = m + 1; r < 8; r++) C = Math.min(C, U(c[m], c[r]));
      if (C < 0.12 * i) continue;
      let g = !1;
      for (let [m, r, v] of ct)
        for (let [$, S, R] of ct) {
          if (v !== R || m >= $) continue;
          let d = [c[r][0] - c[m][0], c[r][1] - c[m][1]],
            y = Math.hypot(...d) || 1,
            E = (P) => Math.abs((P[0] - c[m][0]) * d[1] - (P[1] - c[m][1]) * d[0]) / y;
          Math.max(E(c[$]), E(c[S])) < 0.05 * i && (g = !0);
        }
      if (g && !e.allowAccidental) continue;
      let w = 0;
      for (let m of b) w = Math.max(w, (Math.atan(Math.hypot(m[0], m[1]) / m[2]) * 180) / Math.PI);
      if (!(e.maxCone && w > e.maxCone) && !(e.minCone && w < e.minCone))
        return { f: o, c: a, R: f, D: l, T: x, X: b, P: c, faceVis: p.map((m) => m < 0), cone: w, page: n };
    }
    return null;
  }
  function Ne(t) {
    return ct.map(([e, n, s]) => {
      let a = K.map((f, l) => ({ F: f, i: l }))
        .filter(({ F: f }) => f.v.includes(e) && f.v.includes(n))
        .some(({ i: f }) => t.faceVis[f]);
      return { a: e, b: n, k: s, visible: a };
    });
  }
  function _e(t, e, n, s = {}) {
    let o = {
        hidden: "omit",
        endJ: 1.6,
        bow: 0.007,
        jitter: 0.45,
        over: [-0.03, 0.1],
        retrace: 0.12,
        corners: 0.25,
        hooks: 0.15,
        ...s,
      },
      a = [],
      f = Math.hypot(
        Math.max(...t.map((c) => c[0])) - Math.min(...t.map((c) => c[0])),
        Math.max(...t.map((c) => c[1])) - Math.min(...t.map((c) => c[1])),
      ),
      l = t.map((c) => [c[0] + H(n) * o.endJ, c[1] + H(n) * o.endJ]),
      i = (c, p, k = {}) => {
        let L = U(c, p),
          C = [(p[0] - c[0]) / L, (p[1] - c[1]) / L],
          g = [-C[1], C[0]],
          w = k.noOverStart ? 0 : (o.over[0] + n() * (o.over[1] - o.over[0])) * L,
          m = k.noOverEnd ? 0 : (o.over[0] + n() * (o.over[1] - o.over[0])) * L,
          r = H(n) * o.bow * L,
          v = H(n) * o.bow * 0.4 * L,
          $ = n() * 6,
          S = [],
          R = 3,
          d = Math.max(2, Math.round((L + w + m) / R));
        for (let y = 0; y <= d; y++) {
          let E = -w / L + ((y / d) * (L + w + m)) / L,
            P = Math.min(1, Math.max(0, E)),
            z = r * 4 * P * (1 - P) + v * Math.sin($ + P * 9) * P * (1 - P) + H(n) * o.jitter;
          S.push([c[0] + C[0] * L * E + g[0] * z, c[1] + C[1] * L * E + g[1] * z]);
        }
        return S;
      },
      h = (c) => {
        if (n() > o.hooks) return c;
        let p = c[c.length - 1],
          k = c[c.length - 2],
          L = [p[0] - k[0], p[1] - k[1]],
          C = Math.hypot(...L) || 1,
          g = (n() < 0.5 ? 1 : -1) * (1.6 + n()),
          w = 4 + n() * 5,
          m = Math.cos(g),
          r = Math.sin(g),
          v = [(L[0] * m - L[1] * r) / C, (L[0] * r + L[1] * m) / C];
        return [...c, [p[0] + v[0] * w * 0.5, p[1] + v[1] * w * 0.5], [p[0] + v[0] * w, p[1] + v[1] * w]];
      },
      u = e.filter((c) => c.visible || o.hidden === "solid"),
      x = o.hidden === "dashed" ? e.filter((c) => !c.visible) : [],
      b = new Set();
    for (let c of u) {
      if (b.has(c) || n() > o.corners) continue;
      let p = u.find(
        (m) => m !== c && !b.has(m) && (m.a === c.b || m.b === c.b || m.a === c.a || m.b === c.a),
      );
      if (!p) continue;
      let k = [c.a, c.b].find((m) => m === p.a || m === p.b),
        L = c.a === k ? c.b : c.a,
        C = p.a === k ? p.b : p.a,
        g = i(l[L], l[k], { noOverEnd: !0 }),
        w = i(l[k], l[C], { noOverStart: !0 });
      a.push({ pts: h([...g, ...w.slice(1)]) }), b.add(c), b.add(p);
    }
    for (let c of u) {
      if (b.has(c)) continue;
      let [p, k] = n() < 0.5 ? [c.a, c.b] : [c.b, c.a];
      a.push({ pts: h(i(l[p], l[k])) }),
        n() < o.retrace &&
          a.push({ pts: i([l[p][0] + H(n), l[p][1] + H(n)], [l[k][0] + H(n), l[k][1] + H(n)]) });
    }
    for (let c of x) {
      let p = l[c.a],
        k = l[c.b],
        L = U(p, k),
        C = 9 + n() * 6,
        g = 6 + n() * 4;
      for (let w = 0; w < L; w += C + g) {
        let m = Math.min(L, w + C);
        if (m - w < 3) break;
        let r = [p[0] + ((k[0] - p[0]) * w) / L, p[1] + ((k[1] - p[1]) * w) / L],
          v = [p[0] + ((k[0] - p[0]) * m) / L, p[1] + ((k[1] - p[1]) * m) / L];
        a.push({ pts: [r, [(r[0] + v[0]) / 2 + H(n) * 0.3, (r[1] + v[1]) / 2 + H(n) * 0.3], v], hidden: !0 });
      }
    }
    return { strokes: a, J: l, size: f };
  }
  var Sn = { step: 2, rmsAbs: 1.25, rmsRel: 0.016, minSeg: 7 };
  var It = [1, 2, 4],
    W = [
      "оранжевые",
      "синие",
      "розовые",
    ],
    Pn = [
      "оранжевых",
      "синих",
      "розовых",
    ];
  var en = [],
    Dn = [
      [0, 1, 2],
      [0, 2, 1],
      [1, 0, 2],
      [1, 2, 0],
      [2, 0, 1],
      [2, 1, 0],
    ];
  for (let t of Dn)
    for (let e = 0; e < 8; e++)
      en.push((n) => {
        let s = 0;
        for (let o = 0; o < 3; o++) n & (1 << o) && (s |= 1 << t[o]);
        return s ^ e;
      });
  var F = { w: 1600, h: 1e3 },
    qn = Math.hypot(F.w, F.h),
    D = (t) => document.getElementById(t),
    Y = D("cv"),
    A = Y.getContext("2d"),
    sn = [
      "оранжевые",
      "синие",
      "розовые",
    ],
    Et = (t, e = 1) => String(Math.round(t * 10 ** e) / 10 ** e).replace(".", ","),
    de = (t) =>
      String(t).replace(/[&<>"]/g, (e) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[e]),
    M = {
      mode: "free",
      target: "cube",
      tool: "pen",
      strokes: [],
      store: { free: [], face: [] },
      layers: { fam: !0, rays: !0, horizon: !1, answer: !1, mine: !0, guide: !0, pcheck: !1 },
      view: { s: 1, ox: 0, oy: 0, a: 0 },
      rot: 0,
      ref: { on: !1, seed: 1, big: !1 },
      result: null,
      stale: !1,
      sel: 0,
      hl: null,
      face: null,
      hint: 0,
      underlay: null,
      underlayA: 0.5,
      underlayRect: null,
      example: !1,
      undo: [],
      redo: [],
      busy: !1,
    },
    ln = "perspective-checker.v1";
  function qt() {
    try {
      localStorage.setItem(
        ln,
        JSON.stringify({
          free: M.mode === "free" ? M.strokes : M.store.free,
          target: M.target,
          layers: M.layers,
          example: M.example,
          rot: M.rot,
          ref: M.ref,
        }),
      );
    } catch {}
  }
  function On() {
    try {
      let t = JSON.parse(localStorage.getItem(ln) || "null");
      if (t)
        return (
          (M.store.free = t.free || []),
          (M.target = t.target || "cube"),
          Object.assign(M.layers, t.layers || {}),
          (M.example = !!t.example),
          (M.rot = ((t.rot | 0) % 4 + 4) % 4),
          t.ref && (M.ref = { on: !!t.ref.on, seed: refSeedOf(t.ref.seed), big: !!t.ref.big }),
          (M.view.a = (M.rot * Math.PI) / 2),
          !0
        );
    } catch {}
    return !1;
  }
  var V = {};
  function ve() {
    let t = (e) => getComputedStyle(document.documentElement).getPropertyValue(e).trim();
    V = {
      desk: t("--desk"),
      paper: t("--paper"),
      ink: t("--ink"),
      muted: t("--muted"),
      faint: t("--faint"),
      line: t("--line"),
      surface: t("--surface"),
      fam: [t("--fam0"), t("--fam1"), t("--fam2")],
      answer: t("--answer"),
      warn: t("--warn"),
      horizon: t("--horizon"),
      sev: [t("--sev0"), t("--sev1"), t("--sev2"), t("--sev3")],
      mono: t("--mono"),
      font: t("--font"),
    };
  }
  // Вид: экран = o + s·R(a)·лист, где R(a) — поворот листа (R / Shift+R, шаг 90°).
  var rotV = (d, a = M.view.a) => {
      let c = Math.cos(a),
        n = Math.sin(a);
      return [c * d[0] - n * d[1], n * d[0] + c * d[1]];
    },
    Rv = (d) => rotV(d),
    J = (t) => {
      let r = rotV(t);
      return [M.view.ox + M.view.s * r[0], M.view.oy + M.view.s * r[1]];
    },
    toPage = (v, t) => rotV([(t[0] - v.ox) / v.s, (t[1] - v.oy) / v.s], -(v.a || 0)),
    Tt = (t) => toPage(M.view, t),
    tt = 0,
    rt = 0,
    jt = 1;
  function ye() {
    let t = Y.getBoundingClientRect();
    jt = window.devicePixelRatio || 1;
    let e = !tt;
    (tt = t.width),
      (rt = t.height),
      (Y.width = Math.round(tt * jt)),
      (Y.height = Math.round(rt * jt)),
      e ? we() : O();
  }
  function fn(t, e, n, s, o = 24) {
    let ang = M.view.a || 0,
      cs = [
        [t, e],
        [n, e],
        [n, s],
        [t, s],
      ].map((q) => rotV(q, ang)),
      bw = Math.max(...cs.map((q) => q[0])) - Math.min(...cs.map((q) => q[0])) || 1,
      bh = Math.max(...cs.map((q) => q[1])) - Math.min(...cs.map((q) => q[1])) || 1,
      a = Math.max(0.03, Math.min(12, Math.min((tt - 2 * o) / bw, (rt - 2 * o) / bh))),
      c = rotV([(t + n) / 2, (e + s) / 2], ang);
    (M.view = { s: a, ox: tt / 2 - a * c[0], oy: rt / 2 - a * c[1], a: ang }), O();
  }
  function we() {
    fn(0, 0, F.w, F.h);
  }
  function hn() {
    let t = [
      [0, 0],
      [F.w, F.h],
    ];
    for (let s of M.result?.boxes || [])
      for (let o of s.vps)
        o && o.pt && Math.hypot(o.pt[0] - F.w / 2, o.pt[1] - F.h / 2) < 9 * F.w && t.push(o.pt);
    if (M.mode === "face" && M.face && M.hint) for (let s of M.face.vps) s && t.push(s);
    let e = t.map((s) => s[0]),
      n = t.map((s) => s[1]);
    fn(Math.min(...e), Math.min(...n), Math.max(...e), Math.max(...n), 40);
  }
  function Fn(t, e) {
    let n = rotV(Tt(t)),
      s = Math.max(0.03, Math.min(12, M.view.s * e));
    (M.view = { s, ox: t[0] - s * n[0], oy: t[1] - s * n[1], a: M.view.a }), O();
  }
  // Поворот листа на 90° вокруг центра экрана с короткой анимацией.
  var rotAnim = 0;
  function rotateSheet(dir) {
    let c = [tt / 2, rt / 2],
      P = Tt(c),
      a0 = M.view.a,
      target = ((M.rot + dir) * Math.PI) / 2,
      t0 = performance.now(),
      dur = matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 170;
    (M.rot = (((M.rot + dir) % 4) + 4) % 4), qt(), cancelAnimationFrame(rotAnim);
    let step = (now) => {
      let k = dur ? Math.min(1, (now - t0) / dur) : 1,
        e = 1 - (1 - k) ** 3,
        a = a0 + (target - a0) * e,
        r = rotV(P, a);
      (M.view = { ...M.view, a, ox: c[0] - M.view.s * r[0], oy: c[1] - M.view.s * r[1] }), O();
      if (k < 1) rotAnim = requestAnimationFrame(step);
      else {
        let n = ((M.rot * Math.PI) / 2) % (2 * Math.PI),
          r2 = rotV(P, n);
        M.view = { ...M.view, a: n, ox: c[0] - M.view.s * r2[0], oy: c[1] - M.view.s * r2[1] };
        let lab = D("rotLabel");
        lab && (lab.textContent = M.rot ? `${M.rot * 90}°` : ""), O();
      }
    };
    rotAnim = requestAnimationFrame(step);
  }
  // ---------- Образец для срисовки ----------
  // Случайный куб (или коробка в режиме «Коробка») по номеру seed. Только картинка:
  // в анализе рисунка не участвует.
  function refSeedOf(v) {
    let n = Math.floor(Math.abs(+v));
    return Number.isFinite(n) && n >= 1 ? Math.min(n, 999999) : 1;
  }
  var refCache = null;
  function refBox() {
    let key = M.ref.seed + ":" + M.target;
    if (refCache && refCache.key === key) return refCache.B;
    let B = null;
    for (let k = 0; k < 50 && !B; k++) {
      let r = re(M.ref.seed * 7349 + k * 104729 + 11),
        D = [1, 1, 1];
      if (M.target === "box") {
        D = [0, 1, 2].map(() => Math.exp((r() - 0.5) * 1.3));
        let g = Math.cbrt(D[0] * D[1] * D[2]);
        D = D.map((x) => x / g);
      }
      B = ce(r, { page: F, D, maxCone: 28, minTilt: 0.18 });
    }
    return (refCache = { key, B }), B;
  }
  function drawRef() {
    let box = D("ref");
    if (box.hidden) return;
    let cv = D("refCv"),
      w = cv.clientWidth,
      h = cv.clientHeight,
      dpr = window.devicePixelRatio || 1;
    if (!w || !h) return;
    (cv.width = Math.round(w * dpr)), (cv.height = Math.round(h * dpr));
    let g = cv.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0), g.clearRect(0, 0, w, h);
    let B = refBox();
    if (!B) return;
    let xs = B.P.map((p) => p[0]),
      ys = B.P.map((p) => p[1]),
      x0 = Math.min(...xs),
      y0 = Math.min(...ys),
      bw = Math.max(...xs) - x0 || 1,
      bh = Math.max(...ys) - y0 || 1,
      pad = Math.max(10, 0.1 * Math.min(w, h)),
      s = Math.min((w - 2 * pad) / bw, (h - 2 * pad) / bh),
      ox = (w - s * bw) / 2 - s * x0,
      oy = (h - s * bh) / 2 - s * y0,
      P = B.P.map((p) => [ox + s * p[0], oy + s * p[1]]);
    (g.lineCap = "round"), (g.lineJoin = "round");
    for (let hidden of [!0, !1])
      for (let e of Ne(B)) {
        if (e.visible === hidden) continue;
        (g.strokeStyle = hidden ? V.faint : V.ink),
          (g.lineWidth = hidden ? 1 : M.ref.big ? 2 : 1.6),
          g.setLineDash(hidden ? [4, 4] : []),
          g.beginPath(),
          g.moveTo(P[e.a][0], P[e.a][1]),
          g.lineTo(P[e.b][0], P[e.b][1]),
          g.stroke();
      }
    g.setLineDash([]);
  }
  function refSync() {
    let box = D("ref");
    (box.hidden = !M.ref.on),
      box.classList.toggle("big", !!M.ref.big),
      D("stage").classList.toggle("has-ref", !!M.ref.on),
      D("refToggle").setAttribute("aria-pressed", !!M.ref.on),
      document.activeElement !== D("refSeed") && (D("refSeed").value = M.ref.seed),
      (D("refKind").textContent = M.target === "box" ? "· коробка" : "· куб"),
      drawRef();
  }
  function refSet(seed) {
    (M.ref.seed = refSeedOf(seed)), qt(), refSync();
  }
  // ---------- Журнал прогресса ----------
  // Записи: рисунок (векторная миниатюра), правильный куб, балл и замечания. Хранятся в браузере;
  // в опубликованной версии — ещё и в личном хранилище страницы (видно только этому человеку).
  var JKEY = "perspective-checker.journal.v1",
    jr = { entries: [], col: null, store: "local", answer: !0, filter: "all", lastKey: null };
  var jrValid = (e) => e && typeof e.id == "string" && typeof e.t == "number" && Array.isArray(e.s) && typeof e.score == "number";
  function jrLoadLocal() {
    try {
      let a = JSON.parse(localStorage.getItem(JKEY) || "[]");
      return Array.isArray(a) ? a.filter(jrValid) : [];
    } catch {
      return [];
    }
  }
  function jrSaveLocal() {
    try {
      return localStorage.setItem(JKEY, JSON.stringify(jr.entries)), !0;
    } catch {
      return !1;
    }
  }
  function jrMerge(list) {
    let m = new Map(jr.entries.map((e) => [e.id, e]));
    for (let e of list) jrValid(e) && !m.has(e.id) && m.set(e.id, e);
    jr.entries = [...m.values()].sort((a, b) => b.t - a.t).slice(0, 1e3);
  }
  var withTimeout = (p, ms) => Promise.race([p, new Promise((_, rej) => setTimeout(() => rej({ code: "timeout" }), ms))]);
  async function jrConnect() {
    let c = window.claude;
    if (!c || typeof c.use != "function") return;
    try {
      let [db, user] = await Promise.all([c.use("db"), c.use("user")]);
      if (!db || !user) return;
      let uid = await user.id();
      if (!uid) return;
      let col = db.doc("data/users/" + uid + "/journal").collection("entries"),
        snap = await withTimeout(col.orderBy("t", "desc").limit(1e3).get(), 1e4),
        remote = snap.docs.map((d) => d.data()).filter(jrValid),
        ids = new Set(remote.map((e) => e.id)),
        localOnly = jr.entries.filter((e) => !ids.has(e.id));
      (jr.col = col), (jr.store = "cloud"), jrMerge(remote), jrSaveLocal();
      for (let e of localOnly)
        try {
          await col.doc(e.id).set(e);
        } catch (err) {
          if (err && err.code === "invalid_argument") {
            (jr.col = null), (jr.store = "local");
            break;
          }
        }
      jrRender();
    } catch {}
  }
  // упрощение штриха (Рамер — Дуглас — Пекер), координаты с точностью 0,1
  function jrSimplify(pts, tol) {
    if (pts.length < 3) return pts;
    let keep = new Uint8Array(pts.length),
      st = [[0, pts.length - 1]];
    (keep[0] = 1), (keep[pts.length - 1] = 1);
    for (; st.length; ) {
      let [a, b] = st.pop(),
        A = pts[a],
        B = pts[b],
        dx = B[0] - A[0],
        dy = B[1] - A[1],
        L = Math.hypot(dx, dy) || 1,
        best = -1,
        bd = tol;
      for (let i = a + 1; i < b; i++) {
        let d = Math.abs((pts[i][0] - A[0]) * dy - (pts[i][1] - A[1]) * dx) / L;
        d > bd && ((bd = d), (best = i));
      }
      best > 0 && ((keep[best] = 1), st.push([a, best], [best, b]));
    }
    return pts.filter((_, i) => keep[i]);
  }
  var faceGrade = (u) => (u >= 90 ? "почти точно" : u >= 70 ? "близко" : u >= 45 ? "есть расхождения" : "далеко от ответа");
  // что можно сохранить прямо сейчас
  function jrCurrent() {
    let r = M.result;
    if (!r || M.stale || M.busy || !r.boxes.length) return null;
    let b = r.boxes[M.sel] || r.boxes[0],
      face = M.mode === "face" && M.face,
      score,
      grade,
      parts;
    if (face) {
      if (!r.truth || (r.truth.nNew || 0) < 3) return null;
      (score = faceScore(r.truth.rms / (b.diag.scale || 1))), (grade = faceGrade(score));
      parts = [{ k: "corners", n: "Углы в среднем от правильных, пикс.", v: Math.round(r.truth.rms) }];
    } else {
      if (!b.diag.score) return null;
      (score = b.diag.score.total), (grade = b.diag.score.grade), (parts = b.diag.score.parts.map((q) => ({ k: q.key, n: q.name, v: q.val })));
    }
    let s = M.strokes
        .filter((q) => q.pts.length > 1)
        .map((q) => ({ h: q.hidden ? 1 : 0, g: q.given ? 1 : 0, p: jrSimplify(q.pts, 1).flatMap((p) => [Math.round(p[0] * 10) / 10, Math.round(p[1] * 10) / 10]) })),
      fit = face ? M.face.B : M.target === "cube" ? b.fits.cube : b.fits.box,
      ans = fit && fit.P ? fit.P.flatMap((p) => [Math.round(p[0] * 10) / 10, Math.round(p[1] * 10) / 10]) : null;
    return {
      key: JSON.stringify(s) + M.mode + M.target,
      entry: {
        v: 1,
        mode: face ? "face" : "free",
        target: face ? "cube" : M.target,
        score,
        grade,
        parts,
        issues: b.diag.issues.filter((q) => q.sev >= 1).slice(0, 4).map((q) => ({ sev: q.sev, title: q.title })),
        seed: M.ref.on ? M.ref.seed : null,
        rot: M.rot,
        s,
        ans,
      },
    };
  }
  function jrNote(t) {
    D("jNote").textContent = t;
  }
  function jrUpdateActions() {
    let c = jrCurrent(),
      btn = D("saveJ");
    (btn.disabled = !c || c.key === jr.lastKey),
      (btn.textContent = c && c.key === jr.lastKey ? "Уже в журнале" : "В журнал"),
      (D("recalc").disabled = !M.strokes.some((q) => !q.given));
  }
  async function jrAdd() {
    let c = jrCurrent();
    if (!c || c.key === jr.lastKey) return;
    let t = Date.now(),
      e = { id: "j" + t + "-" + Math.random().toString(36).slice(2, 7), t, ...c.entry };
    jr.entries.unshift(e), (jr.lastKey = c.key);
    let okLocal = jrSaveLocal(),
      where = okLocal ? "в браузере" : "";
    if (jr.col)
      try {
        await jr.col.doc(e.id).set(e), (where = "в личном хранилище");
      } catch (err) {
        err && err.code === "quota_exceeded" && (where = (where ? where + "; " : "") + "хранилище страницы заполнено — скачай журнал и удали старые записи");
      }
    jrNote(where ? `Сохранено (${where}): ${e.score} — запись ${jr.entries.length}` : "Не удалось сохранить: браузер не даёт места. Скачай журнал."), jrRender(), jrUpdateActions();
  }
  async function jrDelete(id) {
    (jr.entries = jr.entries.filter((e) => e.id !== id)), jrSaveLocal();
    if (jr.col)
      try {
        await jr.col.doc(id).delete();
      } catch {}
    (jr.lastKey = null), jrRender(), jrUpdateActions();
  }
  function jrPts(e) {
    let un = (a) => {
        let o = [];
        for (let i = 0; i + 1 < a.length; i += 2) o.push([a[i], a[i + 1]]);
        return o;
      },
      rot = (p) => rotV(p, ((e.rot || 0) * Math.PI) / 2);
    return { strokes: e.s.map((q) => ({ h: q.h, g: q.g, p: un(q.p).map(rot) })), ans: e.ans ? un(e.ans).map(rot) : null };
  }
  function jrThumb(e) {
    let { strokes, ans } = jrPts(e),
      all = strokes.flatMap((q) => q.p).concat(jr.answer && ans ? ans : []);
    if (!all.length) return "";
    let W = 320,
      H = 200,
      xs = all.map((p) => p[0]),
      ys = all.map((p) => p[1]),
      x0 = Math.min(...xs),
      y0 = Math.min(...ys),
      bw = Math.max(...xs) - x0 || 1,
      bh = Math.max(...ys) - y0 || 1,
      k = Math.min((W - 24) / bw, (H - 24) / bh),
      ox = (W - k * bw) / 2 - k * x0,
      oy = (H - k * bh) / 2 - k * y0,
      f = (p) => `${(ox + k * p[0]).toFixed(1)},${(oy + k * p[1]).toFixed(1)}`,
      out = "";
    if (jr.answer && ans)
      for (let [a, b] of ct) out += `<line x1="${f(ans[a]).split(",")[0]}" y1="${f(ans[a]).split(",")[1]}" x2="${f(ans[b]).split(",")[0]}" y2="${f(ans[b]).split(",")[1]}" stroke="var(--answer)" stroke-width="1.3" opacity=".6"/>`;
    for (let q of strokes)
      out += `<polyline points="${q.p.map(f).join(" ")}" fill="none" stroke="var(--ink)" stroke-width="${q.g ? 2.4 : 1.6}" stroke-linecap="round" stroke-linejoin="round"${q.h ? ' stroke-dasharray="5 4"' : ""}/>`;
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Миниатюра рисунка">${out}</svg>`;
  }
  function jrStats(list) {
    if (!list.length) return '<p class="jempty" style="margin:0">Записей пока нет. Нарисуй куб и нажми «В журнал» над отчётом.</p>';
    let last = list.slice(0, 10),
      avg = Math.round(last.reduce((g, e) => g + e.score, 0) / last.length),
      hi = last.filter((e) => e.score >= 90).length,
      lo = last.filter((e) => e.score < 75).length,
      goal = last.length >= 10 && hi >= 8 && lo === 0,
      best = Math.max(...list.map((e) => e.score));
    return `<div class="big">Последние ${last.length}: средний балл ${avg} · 90 и выше — ${hi} из ${last.length} · ниже 75 — ${lo}</div>
      <div>Всего записей: ${list.length} · лучший балл: ${best}</div>
      <div class="${goal ? "goal" : "notyet"}">${goal ? "✓ Стабильно: 8 из 10 последних на 90+ и ни одного ниже 75 — можно двигаться дальше." : `Цель: 8 из 10 последних на 90+ и ни одного ниже 75${last.length < 10 ? ` (нужно ещё ${10 - last.length} ${10 - last.length === 1 ? "запись" : 10 - last.length < 5 ? "записи" : "записей"})` : ""}.`}</div>`;
  }
  function jrRender() {
    D("jCount").textContent = jr.entries.length ? String(jr.entries.length) : "";
    let dlg = D("journal");
    if (!dlg.open) return;
    let list = jr.entries.filter((e) => jr.filter === "all" || e.mode === jr.filter);
    (D("jStore").textContent = jr.store === "cloud" ? "хранится в личном хранилище страницы и в браузере" : "хранится в этом браузере — скачивай журнал, чтобы не потерять"),
      (D("jStats").innerHTML = jrStats(list)),
      document.querySelectorAll(".jtools .seg button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.f === jr.filter));
    let fmt = (t) => {
      try {
        return new Date(t).toLocaleString("ru-RU", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
      } catch {
        return "";
      }
    };
    D("jGrid").innerHTML = list.length
      ? list
          .map(
            (e) => `<article class="jcard"><div class="jthumb">${jrThumb(e)}</div>
      <div class="jmeta"><b class="jscore" style="color:${Gt(e.score)}">${e.score}</b><span class="jgrade">${de(Yn(e.grade || ""))}</span><span class="jsub">${fmt(e.t)} · ${e.mode === "face" ? "по грани" : e.target === "box" ? "коробка" : "куб"}${e.seed ? " · образец " + e.seed : ""}</span></div>
      ${e.issues && e.issues.length ? `<ul class="jissues">${e.issues.map((q) => `<li>${de(q.title)}</li>`).join("")}</ul>` : '<ul class="jissues"><li style="list-style:none">без замечаний</li></ul>'}
      <div class="jbtns">${e.mode === "free" ? `<button data-act="load" data-id="${e.id}" title="Вернуть этот рисунок на лист (текущий можно вернуть через ⌘Z)">На лист</button>` : ""}<button class="del" data-act="del" data-id="${e.id}" aria-label="Удалить запись">Удалить</button></div></article>`,
          )
          .join("")
      : '<p class="jempty">Нет записей в этом разделе.</p>';
  }
  function jrLoadToSheet(id) {
    let e = jr.entries.find((q) => q.id === id);
    if (!e || e.mode !== "free") return;
    M.mode !== "free" && $e("free", !0), Qt();
    let un = (a) => {
      let o = [];
      for (let i = 0; i + 1 < a.length; i += 2) o.push([a[i], a[i + 1]]);
      return o;
    };
    (M.strokes = e.s.filter((q) => !q.g).map((q) => ({ pts: un(q.p), hidden: !!q.h }))), (M.target = e.target || "cube"), Ot(), D("journal").close(), Bt();
  }
  async function jrExport() {
    let data = JSON.stringify({ app: "perspective-checker", version: 1, exported: new Date().toISOString(), entries: jr.entries }, null, 1),
      name = "zhurnal-perspektiva-" + new Date().toISOString().slice(0, 10) + ".json",
      c = window.claude;
    try {
      let dl = c && typeof c.use == "function" ? await withTimeout(c.use("downloads"), 3e3).catch(() => null) : null;
      if (dl) {
        await dl.save({ filename: name, data });
        return;
      }
    } catch (err) {
      if (err && err.code === "declined") return;
    }
    let a = document.createElement("a");
    (a.href = URL.createObjectURL(new Blob([data], { type: "application/json" }))), (a.download = name), document.body.appendChild(a), a.click(), a.remove();
  }
  async function jrImport(file) {
    try {
      let j = JSON.parse(await file.text()),
        list = (Array.isArray(j) ? j : j.entries || []).filter(jrValid),
        before = new Set(jr.entries.map((e) => e.id)),
        fresh = list.filter((e) => !before.has(e.id));
      jrMerge(fresh), jrSaveLocal();
      if (jr.col)
        for (let e of fresh)
          try {
            await jr.col.doc(e.id).set(e);
          } catch {}
      jrRender(), jrNote(`Из файла добавлено записей: ${fresh.length}`);
    } catch {
      jrNote("Не получилось прочитать файл журнала");
    }
  }
  var ke = () => JSON.stringify(M.strokes);
  function Qt() {
    M.undo.push(ke()), M.undo.length > 150 && M.undo.shift(), (M.redo = []), dt();
  }
  function un() {
    !M.undo.length || B || (M.redo.push(ke()), (M.strokes = JSON.parse(M.undo.pop())), Bt());
  }
  function be() {
    !M.redo.length || B || (M.undo.push(ke()), (M.strokes = JSON.parse(M.redo.pop())), Bt());
  }
  function dt() {
    (D("undo").disabled = !M.undo.length), (D("redo").disabled = !M.redo.length);
  }
  function Bt() {
    (M.example = !1), dt(), qt(), pt(), O();
  }
  // Анализ идёт в фоновом потоке (Web Worker) из кода в <script id="worker-src">.
  // Новый запрос отменяет незаконченный старый; если поток недоступен, тот же код
  // выполняется в основном потоке.
  var yt = null,
    ge = 0,
    on = 0,
    wSrc = "",
    wURL = null,
    wBusy = !1,
    pending = null,
    localAnalyze = null;
  try {
    wSrc = D("worker-src").textContent || "";
  } catch {}
  function spawnWorker() {
    try {
      if (wSrc.length < 100) return null;
      wURL = wURL || URL.createObjectURL(new Blob([wSrc], { type: "text/javascript" }));
      let w = new Worker(wURL);
      return (
        (w.onmessage = (e) => {
          if (e.data.partial) {
            e.data.id === ge &&
              (Me(e.data.result), Zt(D("status").textContent + " · уточняю…"));
            return;
          }
          if (((wBusy = !1), e.data.id !== ge)) return;
          if (((M.busy = !1), e.data.error)) {
            console.error(e.data.error), Zt("ошибка анализа");
            return;
          }
          Me(e.data.result);
        }),
        (w.onerror = (ev) => {
          ev && ev.preventDefault && ev.preventDefault();
          try {
            w.terminate();
          } catch {}
          yt === w && (yt = null), (wBusy = !1), pending && pending.id === ge && runLocal(pending);
        }),
        w
      );
    } catch {
      return null;
    }
  }
  yt = spawnWorker();
  function runLocal(job) {
    setTimeout(() => {
      if (job.id !== ge) return;
      try {
        if (!localAnalyze) {
          let fake = { postMessage: (m) => (fake.out = m) };
          new Function("self", wSrc)(fake),
            (localAnalyze = (st, o, tr) => {
              fake.onmessage({ data: { id: 0, strokes: st, opt: o, truth: tr } });
              if (fake.out.error) throw new Error(fake.out.error);
              return fake.out.result;
            });
        }
        Me(localAnalyze(job.strokes, job.opt, job.truth));
      } catch (s) {
        console.error(s), Zt("ошибка анализа");
      }
      M.busy = !1;
    }, 0);
  }
  function pt() {
    (M.stale = !0), clearTimeout(on), (on = setTimeout(Nn, 140)), jrUpdateActions();
  }
  // «Пересчитать с нуля»: новый фоновый поток, прошлый разбор забыт, перебор вариантов шире.
  var deepNext = !1,
    lastDeep = !1;
  function recalcFresh() {
    try {
      yt && yt.terminate();
    } catch {}
    (yt = spawnWorker()), (wBusy = !1), (localAnalyze = null), (M.result = null), (M.hl = null), (deepNext = !0);
    clearTimeout(on), Lt(), O(), Nn(), jrNote("");
  }
  function Nn() {
    let t = M.strokes.filter((s) => s.pts.length > 1).map((s) => ({ pts: s.pts, hidden: !!s.hidden })),
      e = { target: M.mode === "face" ? "cube" : M.target, page: F, deep: deepNext },
      n = M.mode === "face" && M.face ? { P: M.face.B.P, given: M.face.labels } : null;
    if (
      (ge++,
      (M.busy = !0),
      Zt("анализ…"),
      !t.length || (M.mode === "face" && !M.strokes.some((s) => !s.given)))
    ) {
      (M.busy = !1), (pending = null), Me(null);
      return;
    }
    (lastDeep = deepNext), (deepNext = !1), lastDeep && Zt("пересчёт с нуля…");
    let job = { id: ge, strokes: t, opt: e, truth: n };
    if (((pending = job), yt && wBusy)) {
      // старый разбор ещё идёт — он уже не нужен
      try {
        yt.terminate();
      } catch {}
      (yt = spawnWorker()), (wBusy = !1);
    }
    if (yt)
      try {
        yt.postMessage(job), (wBusy = !0);
        return;
      } catch {}
    runLocal(job);
  }
  function Me(t) {
    (M.result = t),
      (M.stale = !1),
      t && M.sel >= t.boxes.length && (M.sel = 0),
      Zt(
        t
          ? `${t.boxes.length ? (t.boxes.length === 1 ? "1 коробка" : t.boxes.length + " коробки") : "коробки нет"} · линий ${t.lines.length} · ${Math.round(t.ms)} мс`
          : "",
      ),
      t && lastDeep && Zt(D("status").textContent + " · пересчитано с нуля"),
      Lt(),
      jrUpdateActions(),
      O();
  }
  function Zt(t) {
    D("status").textContent = t;
  }
  function Ee() {
    let t = Math.random,
      e = null;
    for (let l = 0; l < 40 && !e; l++)
      e = ce(t, {
        c: [F.w / 2, F.h / 2],
        f: 1150 + t() * 1400,
        maxCone: 29,
        sizePx: 260 + t() * 120,
        at: [F.w * (0.35 + 0.3 * t()), F.h * (0.35 + 0.3 * t())],
      });
    if (!e) return;
    let n = K.map((l, i) => ({
        F: l,
        i,
        area:
          Math.abs(
            l.v.reduce((h, u, x) => {
              let b = e.P[u],
                c = e.P[l.v[(x + 1) % 4]];
              return h + b[0] * c[1] - c[0] * b[1];
            }, 0),
          ) / 2,
      }))
        .filter((l) => e.faceVis[l.i])
        .sort((l, i) => i.area - l.area),
      s = n[Math.random() < 0.6 ? 0 : Math.min(1, n.length - 1)],
      o = s.F.v,
      a = o.map((l, i) => ({ pts: [e.P[l], e.P[o[(i + 1) % 4]]], given: !0 })),
      f = (l) => {
        let i = [e.R[0][l], e.R[1][l], e.R[2][l]];
        return Math.abs(i[2]) < 1e-6 ? null : [e.c[0] + (e.f * i[0]) / i[2], e.c[1] + (e.f * i[1]) / i[2]];
      };
    (M.face = { B: e, labels: o, axis: s.F.axis, side: s.F.side, vps: [0, 1, 2].map(f) }),
      (M.hint = 0),
      (M.strokes = a),
      (M.undo = []),
      (M.redo = []),
      (M.layers.answer = !1),
      te(),
      dt(),
      pt(),
      O();
  }
  function dn() {
    let t = re(20261122),
      e = [1, 1, 1.32],
      n = Math.cbrt(1.32),
      s = ce(t, { D: e.map((u) => u / n), f: 1500, c: [F.w / 2, F.h / 2], at: [760, 520], sizePx: 340 }),
      o = s.P.map((u) => u.slice()),
      a = Ne(s),
      f = [...Array(8).keys()].filter((u) => a.some((x) => x.visible && (x.a === u || x.b === u))),
      l = (u) => a.filter((x) => x.visible && (x.a === u || x.b === u)).length,
      i = f.find((u) => l(u) === 2);
    o[i] = [o[i][0] + 22, o[i][1] - 16];
    let h = _e(o, a, t, { hidden: "dashed", retrace: 0.2 });
    M.mode !== "free" && $e("free", !0),
      Qt(),
      (M.strokes = h.strokes.map((u) => ({
        pts: u.pts.map((x) => [Math.round(x[0] * 10) / 10, Math.round(x[1] * 10) / 10]),
        hidden: !!u.hidden,
      }))),
      (M.target = "cube"),
      Ot(),
      dt(),
      qt(),
      (M.example = !0),
      pt(),
      O();
  }
  function $e(t, e) {
    t !== M.mode &&
      ((M.store[M.mode] = M.strokes),
      (M.mode = t),
      (M.undo = []),
      (M.redo = []),
      (M.result = null),
      (M.hl = null),
      document.querySelectorAll(".face-only").forEach((n) => (n.hidden = t !== "face")),
      D("mFree").setAttribute("aria-pressed", t === "free"),
      D("mFace").setAttribute("aria-pressed", t === "face"),
      (D("tCube").disabled = D("tBox").disabled = t === "face"),
      t === "face"
        ? M.face
          ? ((M.strokes = M.store.face), pt())
          : Ee()
        : ((M.strokes = M.store.free || []), pt()),
      Ot(),
      dt(),
      Lt(),
      O());
  }
  function Ot() {
    let t = M.mode === "face" ? "cube" : M.target;
    (D("propBtn").disabled = M.mode === "face" || M.target !== "cube"),
      (D("propBtn").title =
        M.mode === "face"
          ? "В задании «по грани» проверяется совпадение с ответом"
          : M.target !== "cube"
            ? "У коробки пропорции могут быть любыми"
            : "Отметки на трёх рёбрах от ближнего угла: где должны кончаться рёбра куба");
    D("tCube").setAttribute("aria-pressed", t === "cube"),
      D("tBox").setAttribute("aria-pressed", t === "box"),
      (D("lAnswer").firstChild.textContent =
        t === "cube"
          ? "Правильный куб "
          : "Правильная коробка "),
      refSync();
  }
  function te() {
    for (let [t, e] of [
      ["fam", "lFam"],
      ["rays", "lRays"],
      ["horizon", "lHorizon"],
      ["answer", "lAnswer"],
      ["mine", "lMine"],
      ["guide", "lGuide"],
      ["pcheck", "propBtn"],
      ["answer", "ansBtn"],
    ])
      D(e).setAttribute("aria-pressed", !!M.layers[t]);
  }
  function St(t) {
    M.tool = t;
    for (let [e, n] of [
      ["pen", "toolPen"],
      ["line", "toolLine"],
      ["hidden", "toolHidden"],
      ["eraser", "toolEraser"],
    ])
      D(n).setAttribute("aria-pressed", t === e);
    Y.style.cursor = t === "eraser" ? "none" : "crosshair";
  }
  var B = null,
    At = null,
    Vt = !1,
    Ae = !1,
    ft = new Map(),
    pn = null,
    Dt = (t) => {
      let e = Y.getBoundingClientRect();
      return [t.clientX - e.left, t.clientY - e.top];
    };
  function mn(t, e) {
    let n = [],
      s = !1;
    for (let o of M.strokes) {
      if (o.given) {
        n.push(o);
        continue;
      }
      let a = [];
      for (let h = 0; h < o.pts.length; h++) {
        let u = o.pts[h];
        if (!h) {
          a.push(u);
          continue;
        }
        let x = o.pts[h - 1],
          b = Math.hypot(u[0] - x[0], u[1] - x[1]),
          c = Math.max(1, Math.ceil(b / 3));
        for (let p = 1; p <= c; p++) a.push([x[0] + ((u[0] - x[0]) * p) / c, x[1] + ((u[1] - x[1]) * p) / c]);
      }
      let f = [],
        l = !1,
        i = () => {
          f.length > 1 && n.push({ ...o, pts: f }), (f = []);
        };
      for (let h of a) Math.hypot(h[0] - t[0], h[1] - t[1]) <= e ? ((l = !0), i()) : f.push(h);
      if (!l) {
        n.push(o);
        continue;
      }
      (s = !0), i();
    }
    return s && (M.strokes = n), s;
  }
  Y.addEventListener("contextmenu", (t) => t.preventDefault());
  Y.addEventListener("pointerdown", (t) => {
    Y.setPointerCapture(t.pointerId);
    let e = Dt(t);
    if ((ft.set(t.pointerId, e), (At = e), ft.size === 2)) {
      B && B.type === "draw" && (M.strokes.pop(), M.undo.pop(), dt());
      let [a, f] = [...ft.values()];
      (pn = {
        mid: [(a[0] + f[0]) / 2, (a[1] + f[1]) / 2],
        d: Math.hypot(a[0] - f[0], a[1] - f[1]),
        view: { ...M.view },
      }),
        (B = { type: "gesture" });
      return;
    }
    if (B) return;
    if (t.button === 1 || Vt) {
      (B = { type: "pan", start: e, view: { ...M.view } }), (Ae = !0);
      return;
    }
    let n = Tt(e);
    if (M.tool === "eraser" || t.button === 2 || t.button === 5) {
      Qt(), (B = { type: "erase", dirty: mn(n, 14 / M.view.s) }), O();
      return;
    }
    if (t.button !== 0) return;
    Qt();
    let s = M.tool === "line" || t.shiftKey,
      o = { pts: [n, n.slice()], hidden: M.tool === "hidden" };
    s || (o.pts = [n]),
      M.strokes.push(o),
      (B = { type: "draw", s: o, straight: s, start: n }),
      (M.stale = !0),
      M.layers.mine || ((M.layers.mine = !0), te()),
      O();
  });
  Y.addEventListener("pointermove", (t) => {
    let e = Dt(t);
    if (((At = e), ft.has(t.pointerId) && ft.set(t.pointerId, e), !B)) {
      M.tool === "eraser" && O();
      return;
    }
    if (B.type === "gesture" && ft.size >= 2) {
      let [n, s] = [...ft.values()],
        o = [(n[0] + s[0]) / 2, (n[1] + s[1]) / 2],
        a = Math.hypot(n[0] - s[0], n[1] - s[1]),
        f = pn,
        l = Math.max(0.03, Math.min(12, (f.view.s * a) / (f.d || 1))),
        i = rotV(toPage(f.view, f.mid), f.view.a || 0);
      (M.view = { s: l, ox: o[0] - l * i[0], oy: o[1] - l * i[1], a: f.view.a || 0 }), O();
      return;
    }
    if (B.type === "pan") {
      (M.view = { ...B.view, ox: B.view.ox + e[0] - B.start[0], oy: B.view.oy + e[1] - B.start[1] }), O();
      return;
    }
    if (B.type === "erase") {
      mn(Tt(e), 14 / M.view.s) && (B.dirty = !0), O();
      return;
    }
    if (B.type === "draw") {
      let n = t.getCoalescedEvents ? t.getCoalescedEvents() : [t];
      if (B.straight || t.shiftKey) B.s.pts = [B.start, Tt(Dt(n[n.length - 1] || t))];
      else
        for (let s of n) {
          let o = Tt(Dt(s)),
            a = B.s.pts[B.s.pts.length - 1];
          Math.hypot(o[0] - a[0], o[1] - a[1]) * M.view.s >= 1.2 && B.s.pts.push(o);
        }
      O();
    }
  });
  function bn(t) {
    if ((ft.delete(t.pointerId), !!B)) {
      if (B.type === "gesture") {
        ft.size === 0 && (B = null);
        return;
      }
      if (B.type === "draw") {
        let e = B.s,
          n =
            e.pts.length > 1
              ? Math.hypot(e.pts[e.pts.length - 1][0] - e.pts[0][0], e.pts[e.pts.length - 1][1] - e.pts[0][1])
              : 0,
          s = 0;
        for (let o = 1; o < e.pts.length; o++)
          s += Math.hypot(e.pts[o][0] - e.pts[o - 1][0], e.pts[o][1] - e.pts[o - 1][1]);
        if (s * M.view.s < 3) {
          M.strokes.pop(), M.undo.pop(), dt(), (B = null), O();
          return;
        }
        (e.pts = e.pts.map((o) => [Math.round(o[0] * 10) / 10, Math.round(o[1] * 10) / 10])),
          (B = null),
          Bt();
        return;
      }
      if (B.type === "erase") {
        let e = B.dirty;
        (B = null), e ? Bt() : (M.undo.pop(), dt(), O());
        return;
      }
      (B = null), O();
    }
  }
  Y.addEventListener("pointerup", bn);
  Y.addEventListener("pointercancel", bn);
  Y.addEventListener("pointerleave", () => {
    B || ((At = null), O());
  });
  Y.addEventListener(
    "wheel",
    (t) => {
      t.preventDefault();
      let e = Dt(t);
      t.ctrlKey ||
      t.metaKey ||
      t.deltaMode !== 0 ||
      (t.deltaX === 0 && Math.abs(t.deltaY) >= 40 && Number.isInteger(t.deltaY))
        ? Fn(e, Math.exp(-t.deltaY * (t.deltaMode ? 0.05 : 0.0022)))
        : ((M.view.ox -= t.deltaX), (M.view.oy -= t.deltaY), O());
    },
    { passive: !1 },
  );
  window.addEventListener("keydown", (t) => {
    if (D("journal").open || (document.body.dataset.tab || "check") !== "check") return;
    if (t.target.tagName === "INPUT" && t.target.type !== "range" && t.target.type !== "file") return;
    let e = t.metaKey || t.ctrlKey,
      n = t.key.toLowerCase();
    if (e && (n === "z" || n === "я")) {
      t.preventDefault(), t.shiftKey ? be() : un();
      return;
    }
    if (e && (n === "y" || n === "н")) {
      t.preventDefault(), be();
      return;
    }
    if (e || t.altKey) return;
    if (t.code === "Space") {
      t.preventDefault(), Vt || ((Vt = !0), (Ae = !1));
      return;
    }
    let s = {
      b: "pen",
      и: "pen",
      p: "pen",
      з: "pen",
      l: "line",
      д: "line",
      d: "hidden",
      в: "hidden",
      e: "eraser",
      у: "eraser",
    };
    s[n]
      ? St(s[n])
      : t.code === "KeyR" || n === "r" || n === "к"
        ? rotateSheet(t.shiftKey ? -1 : 1)
        : n === "t" || n === "е"
          ? $t("rays")
        : n === "g" || n === "п"
          ? $t("guide")
        : n === "h" || n === "р"
          ? $t("horizon")
          : n === "c" || n === "с"
            ? $t("fam")
            : n === "m" || n === "ь"
              ? $t("mine")
              : n === "f" || n === "а"
                ? we()
                : n === "v" || n === "м"
                  ? hn()
                  : (n === "n" || n === "т") && M.mode === "face" && Ee();
  });
  window.addEventListener("keyup", (t) => {
    t.code === "Space" && ((Vt = !1), Ae || $t("answer"));
  });
  window.addEventListener("blur", () => {
    Vt = !1;
  });
  function $t(t) {
    (M.layers[t] = !M.layers[t]), te(), qt(), O();
  }
  function lt(t, e) {
    let n = J(t),
      s = J(e);
    A.beginPath(), A.moveTo(n[0], n[1]), A.lineTo(s[0], s[1]), A.stroke();
  }
  function _n(t) {
    A.beginPath(),
      t.forEach((e, n) => {
        let s = J(e);
        n ? A.lineTo(s[0], s[1]) : A.moveTo(s[0], s[1]);
      }),
      A.stroke();
  }
  function Un(t, e, n) {
    let s = J(t);
    (A.fillStyle = n), A.beginPath(), A.arc(s[0], s[1], e, 0, 7), A.fill();
  }
  function wt(t, e, n, s = {}) {
    A.font = `${s.weight || 600} ${s.size || 12}px ${V.mono}`;
    let o = A.measureText(e).width,
      a = (s.size || 12) + 6,
      f = t[0] + (s.dx || 0),
      l = t[1] + (s.dy || 0);
    s.center && (f -= o / 2),
      (f = Math.max(4, Math.min(tt - o - 8, f))),
      (l = Math.max(a, Math.min(rt - 4, l))),
      (A.globalAlpha = 0.9),
      (A.fillStyle = V.surface),
      A.fillRect(f - 4, l - a + 3, o + 8, a),
      (A.globalAlpha = 1),
      (A.fillStyle = n),
      A.fillText(e, f, l - 1);
  }
  var Yt = (t, e = 6) => t[0] >= e && t[0] <= tt - e && t[1] >= e && t[1] <= rt - e;
  function Xn(t, e, n) {
    let s = J(t),
      o = [tt / 2, rt / 2],
      a = [s[0] - o[0], s[1] - o[1]],
      f = 22,
      l = Math.min(
        a[0] ? ((a[0] > 0 ? tt - f : f) - o[0]) / a[0] : 1 / 0,
        a[1] ? ((a[1] > 0 ? rt - f : f) - o[1]) / a[1] : 1 / 0,
      ),
      i = [o[0] + a[0] * l, o[1] + a[1] * l],
      h = Math.atan2(a[1], a[0]);
    (A.fillStyle = e),
      A.beginPath(),
      A.moveTo(i[0] + Math.cos(h) * 11, i[1] + Math.sin(h) * 11),
      A.lineTo(i[0] + Math.cos(h + 2.5) * 9, i[1] + Math.sin(h + 2.5) * 9),
      A.lineTo(i[0] + Math.cos(h - 2.5) * 9, i[1] + Math.sin(h - 2.5) * 9),
      A.closePath(),
      A.fill(),
      n && wt([i[0] - Math.cos(h) * 18, i[1] - Math.sin(h) * 18 + 4], n, e, { center: !0, size: 11 });
  }
  function xe(t, e, n) {
    let s = J(t);
    if (!Yt(s)) {
      Xn(t, e, n);
      return;
    }
    (A.fillStyle = V.surface),
      A.beginPath(),
      A.arc(s[0], s[1], 7, 0, 7),
      A.fill(),
      (A.fillStyle = e),
      A.beginPath(),
      A.arc(s[0], s[1], 4.5, 0, 7),
      A.fill(),
      (A.strokeStyle = e),
      (A.lineWidth = 1.2),
      A.beginPath(),
      A.arc(s[0], s[1], 10, 0, 7),
      A.stroke(),
      n && wt(s, n, e, { dx: 13, dy: -9, size: 11 });
  }
  function gn(t, e, n, s, o) {
    e = Rv(e);
    let a = J(t),
      f = 4 * (tt + rt);
    (A.strokeStyle = n),
      (A.lineWidth = s),
      A.setLineDash(o || []),
      A.beginPath(),
      A.moveTo(a[0] - e[0] * f, a[1] - e[1] * f),
      A.lineTo(a[0] + e[0] * f, a[1] + e[1] * f),
      A.stroke(),
      A.setLineDash([]);
  }
  var pe = 0;
  function O() {
    pe ||
      (pe = requestAnimationFrame(() => {
        (pe = 0), Wn();
      }));
  }
  function Wn() {
    A.setTransform(jt, 0, 0, jt, 0, 0), (A.fillStyle = V.desk), A.fillRect(0, 0, tt, rt);
    {
      let pc = [
        [0, 0],
        [F.w, 0],
        [F.w, F.h],
        [0, F.h],
      ].map(J);
      (A.fillStyle = V.paper), A.beginPath(), pc.forEach((q, i) => (i ? A.lineTo(q[0], q[1]) : A.moveTo(q[0], q[1])));
      A.closePath(), A.fill(), (A.strokeStyle = V.line), (A.lineWidth = 1), A.stroke();
    }
    if (M.underlay) {
      A.globalAlpha = M.underlayA;
      let l = M.underlay,
        i = Math.min(F.w / l.width, F.h / l.height),
        h = l.width * i,
        u = l.height * i,
        ca = Math.cos(M.view.a) * M.view.s * jt,
        sa = Math.sin(M.view.a) * M.view.s * jt;
      let ur = M.underlayRect || { x: (F.w - h) / 2, y: (F.h - u) / 2, w: h, h: u };
      A.setTransform(ca, sa, -sa, ca, M.view.ox * jt, M.view.oy * jt),
        A.drawImage(l, ur.x, ur.y, ur.w, ur.h),
        A.setTransform(jt, 0, 0, jt, 0, 0),
        (A.globalAlpha = 1);
    }
    {
      let l = J([F.w / 2, F.h / 2]);
      (A.strokeStyle = V.faint),
        (A.lineWidth = 1),
        A.beginPath(),
        A.moveTo(l[0] - 6, l[1]),
        A.lineTo(l[0] + 6, l[1]),
        A.moveTo(l[0], l[1] - 6),
        A.lineTo(l[0], l[1] + 6),
        A.stroke();
    }
    let n = M.result,
      s = M.stale ? 0.45 : 1,
      o = n ? n.boxes : [],
      a = new Map();
    o.forEach((l, i) => l.fam.forEach(([h, u]) => a.set(h, { f: u, bi: i })));
    let f = o[M.sel];
    if (M.layers.horizon && f) {
      A.globalAlpha = s;
      let l =
          n.scene && n.scene.issues.find((w) => w.box === M.sel && !w.odd)
            ? { f: n.scene.f, c: n.scene.c }
            : { f: f.fits.free.f, c: f.fits.free.c },
        i = f.fits.free,
        h = [0, 1, 2].sort((w, m) => Math.abs(i.R[1][m]) - Math.abs(i.R[1][w]))[0],
        u = [i.R[0][h], i.R[1][h], i.R[2][h]],
        x = [-u[1], u[0]],
        b = Math.hypot(...x) || 1,
        c = [x[0] / b, x[1] / b],
        p = (-u[2] * l.f) / (u[0] * u[0] + u[1] * u[1] || 1),
        k = [l.c[0] + u[0] * p, l.c[1] + u[1] * p];
      if (Math.hypot(u[0], u[1]) > 0.001) {
        gn(k, c, V.horizon, 1.6);
        let w = J(k),
          m = null,
          cS = Rv(c);
        for (let r = 0; r < 400 && !m; r++) {
          let v = r % 2 ? (r + 1) / 2 : -r / 2,
            $ = [w[0] + cS[0] * v * 14, w[1] + cS[1] * v * 14];
          Yt($, 30) && (m = $);
        }
        m && wt(m, "горизонт", V.horizon, { dy: -6, size: 11 });
      }
      let L = J(l.c),
        C = l.f * Math.tan(30 / 57.2958) * M.view.s;
      (A.strokeStyle = V.horizon),
        (A.lineWidth = 1),
        A.setLineDash([5, 5]),
        A.beginPath(),
        A.arc(L[0], L[1], C, 0, 7),
        A.stroke(),
        A.setLineDash([]),
        A.beginPath(),
        A.arc(L[0], L[1], 5, 0, 7),
        A.stroke(),
        A.beginPath(),
        A.moveTo(L[0] - 9, L[1]),
        A.lineTo(L[0] + 9, L[1]),
        A.moveTo(L[0], L[1] - 9),
        A.lineTo(L[0], L[1] + 9),
        A.stroke(),
        Yt(L) &&
          wt(L, "центр взгляда", V.horizon, {
            dx: 10,
            dy: 18,
            size: 11,
          });
      let g = [L[0] + C * 0.707, L[1] - C * 0.707];
      Yt(g, 20) &&
        wt(
          g,
          "30° — граница без искажений",
          V.horizon,
          { dx: 6, size: 10.5, weight: 500 },
        ),
        (A.globalAlpha = 1);
    }
    if ((M.mode === "face" && M.face && M.hint && Jn(), M.layers.rays && n && M.layers.mine)) {
      (A.globalAlpha = 0.55 * s),
        o.forEach((i, h) =>
          i.vps.forEach((u, x) => {
            !u ||
              !u.pt ||
              i.diag.families[x].n < 2 ||
              ((A.strokeStyle = V.fam[x]),
              (A.lineWidth = h === M.sel ? 1 : 0.7),
              A.setLineDash([5, 5]),
              i.fam.forEach(([b, c]) => {
                if (c !== x) return;
                let p = n.lines[b],
                  k =
                    Math.hypot(p.a[0] - u.pt[0], p.a[1] - u.pt[1]) <
                    Math.hypot(p.b[0] - u.pt[0], p.b[1] - u.pt[1])
                      ? p.a
                      : p.b;
                lt(k, u.pt);
              }),
              A.setLineDash([]));
          }),
        ),
        (A.globalAlpha = s);
      let l = M.mode === "face" && M.hint > 0;
      o.forEach((i, h) =>
        i.vps.forEach((u, x) => {
          !l &&
            u &&
            u.pt &&
            i.diag.families[x].n >= 2 &&
            (h === M.sel || o.length < 4) &&
            xe(u.pt, V.fam[x], o.length > 1 ? `ТС ${h + 1}` : "ТС");
        }),
      ),
        (A.globalAlpha = 1);
    }
    if (M.layers.mine) {
      let l = M.layers.fam && n && !M.stale;
      for (let i of M.strokes)
        (A.strokeStyle = V.ink),
          (A.lineWidth = i.given ? 3 : 2),
          (A.lineCap = "round"),
          (A.lineJoin = "round"),
          (A.globalAlpha = l && !i.given ? 0.28 : 1),
          A.setLineDash(i.hidden ? [7, 6] : []),
          _n(i.pts);
      (A.globalAlpha = 1),
        A.setLineDash([]),
        l &&
          n.lines.forEach((i, h) => {
            let u = a.get(h);
            (A.strokeStyle = u ? V.fam[u.f] : V.faint),
              (A.lineWidth = 2.2),
              A.setLineDash(i.hidden ? [7, 5] : []),
              (A.globalAlpha = u && u.bi !== M.sel ? 0.6 : 1),
              lt(i.a, i.b);
          }),
        (A.globalAlpha = 1),
        A.setLineDash([]);
    }
    if (M.layers.answer && n && f) {
      let l, i;
      if (M.mode === "face" && M.face) (l = M.face.B.P), (i = M.face.B.faceVis);
      else {
        let h = M.target === "cube" ? f.fits.cube : f.fits.box;
        h && ((l = h.P), (i = h.vis));
      }
      if (l) {
        A.globalAlpha = s;
        for (let [u, x, b] of ct) {
          let c = !K.some((p, k) => i[k] && p.v.includes(u) && p.v.includes(x));
          (A.strokeStyle = V.answer),
            (A.lineWidth = c ? 1.3 : 2.4),
            A.setLineDash(c ? [7, 6] : []),
            lt(l[u], l[x]);
        }
        A.setLineDash([]);
        let h = M.mode === "face" && n.truth ? n.truth.corners : f.diag.answer ? f.diag.answer.corners : [];
        for (let u of h)
          u.d * M.view.s < 5 ||
            u.given ||
            ((A.strokeStyle = V.answer),
            (A.lineWidth = 1.2),
            A.setLineDash([2, 3]),
            lt(u.p, u.q),
            A.setLineDash([]),
            Un(u.q, 3, V.answer));
        A.globalAlpha = 1;
      }
    }
    (M.layers.guide || M.layers.pcheck) && n && f && !M.stale && M.mode === "free" && M.target === "cube" && drawGuide(f.diag.guide, M.layers.pcheck);
    if (
      (n &&
        M.layers.mine &&
        M.layers.fam &&
        !M.stale &&
        o.forEach((l, i) => {
          if (
            !(i !== M.sel && o.length > 1) &&
            (l.diag.families.forEach((h) =>
              h.perLine.forEach((u) => {
                if (Math.abs(u.ang) < 3) return;
                let x = n.lines[u.li],
                  b = J([(x.a[0] + x.b[0]) / 2, (x.a[1] + x.b[1]) / 2]),
                  c = Rv([-x.d[1], x.d[0]]);
                wt(
                  [b[0] + c[0] * 14, b[1] + c[1] * 14 + 4],
                  `${Et(Math.abs(u.ang))}°${u.ang > 0 ? "↻" : "↺"}`,
                  Math.abs(u.ang) > 6 ? V.sev[3] : V.sev[2],
                  { center: !0, size: 11.5 },
                );
              }),
            ),
            l.diag.y && i === M.sel && l.diag.y.angles.some((h) => h.deg < 89))
          ) {
            let h = J(l.diag.y.p);
            l.diag.y.angles.forEach((u) =>
              wt(
                [h[0] + Math.cos(u.mid + M.view.a) * 34, h[1] + Math.sin(u.mid + M.view.a) * 34 + 4],
                `${Math.round(u.deg)}°`,
                u.deg < 89 ? V.sev[2] : V.muted,
                { center: !0, size: 11 },
              ),
            );
          }
        }),
      M.hl && n && o[M.hl.box])
    ) {
      let l = o[M.hl.box];
      if (
        ((A.lineWidth = 6),
        (A.globalAlpha = 0.35),
        l.fam.forEach(([i, h]) => {
          ((M.hl.fams && M.hl.fams.includes(h)) || M.hl.line === i) &&
            ((A.strokeStyle = V.fam[h]), lt(n.lines[i].a, n.lines[i].b));
        }),
        (A.globalAlpha = 1),
        M.hl.line !== void 0 &&
          n.lines[M.hl.line] &&
          ((A.strokeStyle = V.ink), (A.lineWidth = 2.6), lt(n.lines[M.hl.line].a, n.lines[M.hl.line].b)),
        M.hl.label !== void 0)
      ) {
        let i = l.obsV.find((h) => h.l === M.hl.label);
        if (i) {
          let h = J(i.p);
          (A.strokeStyle = V.sev[2]),
            (A.lineWidth = 2),
            A.beginPath(),
            A.arc(h[0], h[1], 13, 0, 7),
            A.stroke();
        }
      }
    }
    At &&
      (M.tool === "eraser" || (B && B.type === "erase")) &&
      ((A.strokeStyle = V.muted),
      (A.lineWidth = 1),
      A.setLineDash([3, 3]),
      A.beginPath(),
      A.arc(At[0], At[1], 14, 0, 7),
      A.stroke(),
      A.setLineDash([])),
      Hn();
  }
  // Слой «Мерка пропорций»: настоящий куб от ближнего угла рисунка (те же направления и взгляд).
  function arrowTo(a, b, col) {
    let d = [b[0] - a[0], b[1] - a[1]],
      L = Math.hypot(...d);
    if (L < 4) return;
    let u = [d[0] / L, d[1] / L],
      h = Math.min(10, L * 0.4);
    (A.strokeStyle = col), (A.lineWidth = 1.6), A.setLineDash([5, 4]), A.beginPath(), A.moveTo(a[0], a[1]);
    A.lineTo(b[0] - u[0] * h * 0.6, b[1] - u[1] * h * 0.6), A.stroke(), A.setLineDash([]), (A.fillStyle = col), A.beginPath();
    A.moveTo(b[0], b[1]), A.lineTo(b[0] - u[0] * h - u[1] * h * 0.5, b[1] - u[1] * h + u[0] * h * 0.5);
    A.lineTo(b[0] - u[0] * h + u[1] * h * 0.5, b[1] - u[1] * h - u[0] * h * 0.5), A.closePath(), A.fill();
  }
  // detail — кнопка «Проверить пропорции»: отметки на всех трёх рёбрах от ближнего угла, даже если всё верно.
  function drawGuide(g, detail) {
    if (!g || !(detail || g.show)) return;
    let col = V.answer,
      ends = new Set(g.edges.filter((e) => e.off).map((e) => e.l));
    A.globalAlpha = 0.32;
    for (let [a, b] of ct) (A.strokeStyle = col), (A.lineWidth = 1.2), A.setLineDash([3, 4]), lt(g.P[a], g.P[b]);
    A.setLineDash([]), (A.globalAlpha = 1);
    let N0 = J(g.P[g.near]);
    (A.strokeStyle = col), (A.lineWidth = 2), A.beginPath(), A.arc(N0[0], N0[1], 8, 0, 7), A.stroke();
    wt(N0, "от этого угла", col, { dx: 12, dy: 20, size: 11 });
    let shown = 0;
    for (let e of g.edges) {
      if (!e.have || (!detail && !e.off)) continue;
      shown++;
      let Q = J(e.q),
        E = J(e.end),
        d = [Q[0] - N0[0], Q[1] - N0[1]],
        L = Math.hypot(...d) || 1,
        nrm = [-d[1] / L, d[0] / L],
        long = e.ratio > 1,
        pct = e.pct ?? Math.round((e.ratio - 1) * 100),
        tcol = e.off ? col : V.fam[e.k];
      e.off &&
        !long &&
        ((A.strokeStyle = col), (A.lineWidth = 2.4), A.setLineDash([6, 5]), A.beginPath(), A.moveTo(E[0], E[1]), A.lineTo(Q[0], Q[1]), A.stroke(), A.setLineDash([]));
      (A.strokeStyle = tcol), (A.lineWidth = e.off ? 3 : 2.2), A.beginPath();
      A.moveTo(Q[0] - nrm[0] * 11, Q[1] - nrm[1] * 11), A.lineTo(Q[0] + nrm[0] * 11, Q[1] + nrm[1] * 11), A.stroke();
      wt(
        [Q[0] + nrm[0] * 18, Q[1] + nrm[1] * 18 + 4],
        e.off ? (long ? `укороти на ${pct}% — до сюда` : `продли на ${-pct}% — до сюда`) : `✓ ${sn[e.k]}: верно (${pct > 0 ? "+" : pct < 0 ? "−" : "±"}${Math.abs(pct)}%)`,
        e.off ? col : V.fam[e.k],
        { center: !0, size: 11.5 },
      );
    }
    for (let c of g.corners) {
      if (!c.off || ends.has(c.l) || !(detail || g.show)) continue;
      let a = J(c.p),
        b = J(c.q);
      arrowTo(a, b, col), (A.lineWidth = 1.6), A.beginPath(), A.arc(b[0], b[1], 5, 0, 7), A.stroke();
    }
    detail && !shown && wt([N0[0], N0[1]], "рёбра от этого угла не найдены — дорисуй их", V.sev[2], { dx: 12, dy: 38, size: 11 });
  }
  function Jn() {
    let t = M.face,
      e = t.B,
      n = [0, 1, 2].filter((o) => o !== t.axis),
      s = t.axis;
    if (
      ((A.globalAlpha = 0.8),
      n.forEach((o) => {
        let a = t.vps[o];
        if (a) {
          (A.strokeStyle = V.fam[o]), (A.lineWidth = 1), A.setLineDash([6, 5]);
          for (let [f, l, i] of ct)
            if (i === o && t.labels.includes(f) && t.labels.includes(l)) {
              let h =
                Math.hypot(e.P[f][0] - a[0], e.P[f][1] - a[1]) <
                Math.hypot(e.P[l][0] - a[0], e.P[l][1] - a[1])
                  ? e.P[f]
                  : e.P[l];
              lt(h, a);
            }
          A.setLineDash([]), xe(a, V.fam[o], "ТС грани");
        }
      }),
      t.vps[n[0]] && t.vps[n[1]])
    ) {
      let o = t.vps[n[0]],
        a = t.vps[n[1]],
        f = Math.hypot(a[0] - o[0], a[1] - o[1]);
      gn(o, [(a[0] - o[0]) / f, (a[1] - o[1]) / f], V.horizon, 1.2, [2, 4]);
    }
    if (
      (M.hint >= 2 &&
        t.vps[s] &&
        xe(t.vps[s], V.fam[s], "ТС глубины"),
      M.hint >= 3)
    ) {
      (A.strokeStyle = V.fam[s]), (A.lineWidth = 1.2), A.setLineDash([7, 6]);
      for (let o of t.labels) {
        let a = e.P[o],
          f = t.vps[s];
        if (f) lt(a, f);
        else {
          let l = e.P[o ^ (1 << s)],
            i = [l[0] - a[0], l[1] - a[1]],
            h = Math.hypot(...i);
          lt(a, [a[0] + (i[0] / h) * 5e3, a[1] + (i[1] / h) * 5e3]);
        }
      }
      A.setLineDash([]);
    }
    A.globalAlpha = 1;
  }
  function Hn() {
    let t = D("badge"),
      e = "";
    M.example && M.mode === "free"
      ? (e =
          "<b>Пример</b> — куб нарисован с ошибками. Разбор справа; нажми «Стереть всё», чтобы рисовать своё.")
      : M.mode === "face"
        ? (e = [
            "<b>Дана одна грань куба.</b> Дорисуй остальные рёбра. Центр взгляда — крестик в центре листа.",
            "<b>Подсказка 1.</b> Рёбра грани сходятся в двух точках схода; пунктир через них — линия горизонта этой грани.",
            "<b>Подсказка 2.</b> Рёбра глубины идут в третью точку схода. Она стоит так, что центр взгляда — точка пересечения высот треугольника из трёх точек схода.",
            "<b>Подсказка 3.</b> Лучи глубины уже проведены. Осталось решить, где остановить дальние углы.",
          ][M.hint])
        : M.strokes.length ||
          (e =
            "<b>Нарисуй куб</b> или коробку от руки. Проверка запускается сама после каждой линии."),
      (t.innerHTML = e),
      (t.hidden = !e);
  }
  var Kn = [
    "заметка",
    "мелочь",
    "ошибка",
    "грубо",
  ];
  function an(t, e) {
    let s = 2 * Math.PI * 38,
      o = s * (1 - t / 100);
    return `<svg class="ring" viewBox="0 0 92 92" role="img" aria-label="Оценка ${t} из 100"><circle cx="46" cy="46" r="38" fill="none" stroke="color-mix(in srgb, var(--ink) 9%, transparent)" stroke-width="7"/><circle cx="46" cy="46" r="38" fill="none" stroke="${e}" stroke-width="7" stroke-linecap="round" stroke-dasharray="${s}" stroke-dashoffset="${o}" transform="rotate(-90 46 46)"/><text x="46" y="55" text-anchor="middle">${t}</text></svg>`;
  }
  var Gt = (t) =>
    t >= 85 ? "var(--answer)" : t >= 65 ? "var(--sev1)" : t >= 45 ? "var(--sev2)" : "var(--sev3)";
  function me(t) {
    return (t / qn) * 43.27;
  }
  function rn(t) {
    return t < 20
      ? "сверхширокий угол"
      : t < 30
        ? "широкоугольный"
        : t < 40
          ? "умеренно широкий"
          : t < 60
            ? "нормальный, как глаз"
            : t < 110
              ? "портретный"
              : "телевик, почти без перспективы";
  }
  // Балл режима «по грани» по среднему расстоянию углов до ответа (в долях длины ребра).
  // Плавная кривая без обрыва в ноль: 1,2% → 100, 5% → ≈70, 12% → ≈20, 20% → ≈7.
  function faceScore(h) {
    let x = Math.max(0, h - 0.012) / 0.05;
    return Math.round(100 / (1 + x * x));
  }
  // Карточка «Пропорции»: грани восстановленной коробки, развёрнутые к зрителю, поверх квадрата.
  function faceSvg(i, j, a, b, cube, off) {
    let u = 70 / Math.max(a, b, cube ? 1 : 0),
      w = a * u,
      h = b * u,
      x = (100 - Math.max(w, cube ? u : 0)) / 2,
      y = 82 - h,
      sq = cube ? `<rect x="${x}" y="${82 - u}" width="${u}" height="${u}" fill="none" stroke="var(--faint)" stroke-width="1.2" stroke-dasharray="3 3"/>` : "",
      ln = (x1, y1, x2, y2, k) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="var(--fam${k})" stroke-width="3" stroke-linecap="round"/>`;
    return `<div class="face${off ? " off" : ""}"><svg viewBox="0 0 100 88" aria-hidden="true"><rect x="${x}" y="${y}" width="${w}" height="${h}" fill="color-mix(in srgb, var(--ink) 4%, transparent)"/>${sq}${ln(x, y, x + w, y, i)}${ln(x, y + h, x + w, y + h, i)}${ln(x, y, x, y + h, j)}${ln(x + w, y, x + w, y + h, j)}</svg><b>1 : ${Et(b / a, 2)}</b><span><span class="sw" style="background:var(--fam${i})"></span>× <span class="sw" style="background:var(--fam${j})"></span></span></div>`;
  }
  function propsCard(s) {
    if (M.target === "cube" && M.mode === "free" && s.props.cubeOk && s.props.excess > 0.07 && !(s.guide && s.guide.show)) {
      let r = s.props.r,
        odd = r.some((x) => Math.abs(Math.log(x)) > 0.1);
      return `<div class="card"><h2>Пропорции куба</h2><ul class="fix" style="margin-top:0"><li><span class="ok">✓</span><span>Рисунок объясняется настоящим кубом: такой вид даёт куб с подходящей камерой.</span></li></ul>${
        odd ? '<p class="small">В этом ракурсе длину рёбер вглубь трудно отличить от силы перспективы (коробка подбирается и вытянутой, и кубом), поэтому здесь проверяется главное — может ли рисунок быть кубом.</p>' : ""
      }</div>`;
    }
    let cube = M.target === "cube" && M.mode === "free",
      g = s.guide,
      r = cube && g ? g.fam : s.props.r,
      wrong = cube && g && g.show ? [0, 1, 2].filter((k) => Math.abs(Math.log(r[k])) > 0.06) : [],
      faces = [
        [0, 1],
        [0, 2],
        [1, 2],
      ]
        .map(([i, j]) => faceSvg(i, j, r[i], r[j], cube, wrong.includes(i) || wrong.includes(j)))
        .join(""),
      fix = cube
        ? `<ul class="fix">${
            wrong.length
              ? wrong
                  .map((k) => {
                    let f = r[k];
                    return `<li><span class="sw" style="background:var(--fam${k})"></span><span>${Yn(sn[k])} рёбра ${f > 1 ? "длиннее" : "короче"} нужного в ${Et(f > 1 ? f : 1 / f, 2)} раза — ${f > 1 ? "укороти" : "продли"} их до зелёных отметок на холсте${M.layers.guide ? "" : " (включи «Мерку пропорций», G)"}.</span></li>`;
                  })
                  .join("")
              : (() => {
                  let pv = s.score && s.score.parts.find((q) => q.key === "props");
                  return pv && pv.val < 90
                    ? `<li><span class="ok" style="color:var(--sev1)">≈</span><span>Расхождение небольшое: самое заметное — ${sn[[0, 1, 2].sort((x, z) => Math.abs(Math.log(r[z])) - Math.abs(Math.log(r[x])))[0]]} рёбра (${Math.round(Math.max(...r.map((x) => Math.abs(x - 1))) * 100)}%). Нажми «Проверить пропорции» — на рёбрах появятся отметки.</span></li>`
                    : '<li><span class="ok">✓</span><span>Все три направления одной длины — как у куба.</span></li>';
                })()
          }</ul>`
        : "";
    return `<div class="card"><h2>Пропорции ${cube ? "куба" : "коробки"}</h2><div class="faces">${faces}</div>${fix}<p class="small">Три видимые грани восстановленной коробки, развёрнутые к тебе.${cube ? " Пунктир — квадрат, каким грань была бы у куба. Длина сравнивается с направлением, которое ближе всего к среднему." : ""}${s.props.determined ? "" : " По этому рисунку пропорции определяются неточно."}</p></div>`;
  }
  function Lt() {
    let t = D("reportBody"),
      e = M.result;
    if (!e || (!e.boxes.length && !M.strokes.some((h) => !h.given))) {
      t.innerHTML = `<div class="card empty"><h2>${M.mode === "face" ? "Дорисуй куб по грани" : "Нарисуй куб или коробку"}</h2>
      <ol><li>Проводи рёбра прямыми штрихами и соединяй их в углах.</li><li>Невидимые рёбра — пером «Невидимое» или пунктиром; можно и не рисовать.</li><li>Разбор появится здесь сам. Цвет линии на листе — направление ребра.</li></ol>
      <p class="small">Не знаешь, с чего начать — нажми «Пример» вверху.</p></div>`;
      return;
    }
    if (!e.boxes.length) {
      t.innerHTML = `<div class="card"><h2>Коробка не найдена</h2><p>${e.error === "few-lines" ? "Пока мало прямых линий: нужно хотя бы 7–9 рёбер." : "Не получилось понять, где у коробки грани. Обычно это значит, что ребро не доходит до угла или одна линия идёт через два ребра без излома."}</p>${e.fallback ? Gn(e) : ""}</div>`;
      return;
    }
    let n = e.boxes[M.sel],
      s = n.diag,
      o = "",
      a = M.mode === "face" && e.truth;
    if (a && (a.nNew || 0) < 3)
      o += `<div class="card"><h2>Дорисуй куб</h2><p style="margin:0">Новых углов найдено: <b>${a.nNew || 0}</b> из 4 (невидимый угол можно не рисовать). Оценка появится, когда углов будет хотя бы три.</p></div>`;
    else if (a) {
      let h = a.rms / (s.scale || 1),
        u = faceScore(h);
      o += `<div class="card scorecard">${an(u, Gt(u))}<div><p class="grade">${u >= 90 ? "Почти точно" : u >= 70 ? "Близко" : u >= 45 ? "Есть расхождения" : "Далеко от ответа"}</p>
      <div class="parts"><div class="part"><span>Углы в среднем от правильных</span><b>${Math.round(a.rms)}</b><div class="bar"><i style="width:${u}%;background:${Gt(u)}"></i></div></div>
      ${
        s.score
          ? s.score.parts
              .filter((x) => x.key === "conv" || x.key === "props")
              .map(cn)
              .join("")
          : ""
      }</div></div><p class="small" style="grid-column:1/-1;margin:2px 0 0">В этом задании у грани один верный куб. Балл — насколько твои углы совпали с ним: 100 — точно, 70 — в среднем на 5% длины ребра, 20 — на 12%. Куда сдвинуть углы, видно на зелёном верном кубе (Space).</p></div>`;
    } else
      s.score &&
        (o += `<div class="card scorecard">${an(s.score.total, Gt(s.score.total))}<div><p class="grade">${Yn(s.score.grade)}</p><div class="parts">${s.score.parts.map(cn).join("")}</div></div></div>`);
    if (
      (e.boxes.length > 1 &&
        (o += `<div class="boxtabs" role="group" aria-label="Коробки">${e.boxes
          .map((h, u) => {
            let x = e.scene && e.scene.issues.find((b) => b.box === u && b.odd);
            return `<button data-box="${u}" aria-pressed="${u === M.sel}" class="${x ? "odd" : ""}">Коробка ${u + 1}${h.diag.score ? " · " + h.diag.score.total : ""}</button>`;
          })
          .join("")}</div>`),
      e.scene)
    ) {
      let h = e.scene.issues.filter((u) => u.odd);
      o += `<div class="card"><h2>Все коробки одним взглядом</h2>${h.length ? h.map((u) => `<ul class="issues"><li class="issue" data-sev="2" data-box="${u.box}"><h3><span class="sevtag">ошибка</span>Коробка ${u.box + 1} нарисована с другой перспективой</h3><p>${u.fRatio < 0.8 ? `Её рёбра сходятся заметно сильнее, чем у остальных: будто снята объективом в ${Et(1 / u.fRatio)} раза короче.` : u.fRatio > 1.25 ? `Её рёбра сходятся заметно слабее, чем у остальных: будто снята объективом в ${Et(u.fRatio)} раза длиннее.` : "Её точки схода требуют другого центра взгляда."} С общей камерой её углы пришлось бы сдвинуть в среднем на ${Math.round(u.fixedRel * (s.scale || 1) * 100) / 100 > 0 ? Math.round(u.fixedRel * 100) + "% ребра" : "немного"}.</p></li></ul>`).join("") : '<ul class="good"><li>Все коробки согласованы с одной камерой: один горизонт, один центр взгляда.</li></ul>'}
      <dl class="facts" style="margin-top:8px"><dt>Общий объектив</dt><dd class="mono">≈ ${Math.round(me(e.scene.f))} мм · ${rn(me(e.scene.f))}</dd></dl></div>`;
    }
    // пока куб в задании «по грани» не дорисован, замечания преждевременны
    let f = a && (a.nNew || 0) < 3 ? [] : s.issues;
    (o += `<div class="card"><h2>${f.filter((h) => h.sev >= 1).length ? "Что исправить" : "Разбор"}</h2>`),
      f.length
        ? (o += `<ul class="issues">${f.map((h, u) => `<li class="issue" data-sev="${h.sev}" data-i="${u}" tabindex="0"><h3><span class="sevtag">${Kn[h.sev]}</span>${de(h.title)}</h3><p>${de(h.text)}</p></li>`).join("")}</ul>`)
        : (o +=
            '<p style="margin:0;color:var(--muted)">' + (a && (a.nNew || 0) < 3 ? "Разбор появится, когда куб будет дорисован." : "Ошибок перспективы не нашлось.") + '</p>'),
      !(a && (a.nNew || 0) < 3) &&
      s.good.length &&
        (o += `<ul class="good">${s.good.map((h) => `<li class="${h.kind === "few" ? "info" : ""}">${de(h.text)}</li>`).join("")}</ul>`),
      (o += "</div>"),
      (o += `<div class="card"><h2>Направления рёбер</h2><table class="fams"><thead><tr><th>Цвет</th><th>рёбер</th><th class="num">разброс</th><th>точка схода</th></tr></thead><tbody>${s.families
        .map((h) => {
          let u =
              h.status === "ok"
                ? '<span class="st-ok">сходятся</span>'
                : h.status === "nonconv"
                  ? '<span class="st-bad">мимо точки</span>'
                  : h.status === "diverge"
                    ? '<span class="st-bad">расходятся</span>'
                    : '<span class="st-few">мало рёбер</span>',
            x = n.vps[h.k],
            b = x
              ? h.parallel
                ? "параллельны"
                : x.pt && x.pt[0] > 0 && x.pt[0] < F.w && x.pt[1] > 0 && x.pt[1] < F.h
                  ? "на листе"
                  : "за листом"
              : "—";
          return `<tr><td><span class="sw" style="background:var(--fam${h.k})"></span>${sn[h.k]}</td><td>${h.n} · ${u}</td><td class="num">${h.rms !== void 0 ? Et(h.rms) + "°" : "—"}</td><td>${b}</td></tr>`;
        })
        .join("")}</tbody></table>
    <p class="small">Разброс — насколько в среднем рёбра одного направления проходят мимо общей точки схода. До 1,5° — твёрдая рука, до 3° — нормально.</p></div>`);
    let l = s.camera && s.camera.f ? s.camera : null,
      i = s.implied;
    if (i) {
      let h = l ? l.f : i.f,
        u = me(h),
        x = l ? l.cone : i.cone;
      o += `<div class="card"><h2>Каким глазом это видно</h2><dl class="facts">
      <dt>Объектив</dt><dd class="mono">≈ ${Math.round(u)} мм <span style="font-family:var(--font);color:var(--muted)">· ${rn(u)}</span></dd>
      <dt>Край коробки</dt><dd class="mono">${Math.round(x)}° от центра взгляда${x > 34 ? ' <span style="color:var(--sev2)">· искажения</span>' : ""}</dd>
      <dt>Центр взгляда</dt><dd>${(() => {
        let b = l ? l.c : i.c;
        return b[0] > 0 && b[0] < F.w && b[1] > 0 && b[1] < F.h
          ? "на листе"
          : "за краем листа";
      })()} <span style="color:var(--faint)">(слой «Горизонт и центр взгляда»)</span></dd>
      ${s.camera && s.camera.impossible ? '<dt>Камера</dt><dd style="color:var(--sev3)">такие точки схода невозможны</dd>' : ""}</dl>
      <p class="small">Длина объектива посчитана для листа как кадра 36×24 мм. Чем короче объектив, тем сильнее сходятся рёбра.</p></div>`;
    }
    s.props && (o += propsCard(s)),
      (t.innerHTML = o),
      t.querySelectorAll(".boxtabs button").forEach((h) =>
        h.addEventListener("click", () => {
          (M.sel = +h.dataset.box), Lt(), O();
        }),
      ),
      t.querySelectorAll(".issue[data-i]").forEach((h) => {
        let u = f[+h.dataset.i],
          x = () => {
            (M.hl = { box: M.sel, fams: u.fams, line: u.line, label: u.label }), O();
          },
          b = () => {
            (M.hl = null), O();
          };
        h.addEventListener("mouseenter", x),
          h.addEventListener("mouseleave", b),
          h.addEventListener("focus", x),
          h.addEventListener("blur", b);
      }),
      t.querySelectorAll(".issue[data-box]").forEach((h) =>
        h.addEventListener("click", () => {
          (M.sel = +h.dataset.box), Lt(), O();
        }),
      );
  }
  var Yn = (t) => t[0].toUpperCase() + t.slice(1);
  function cn(t) {
    return `<div class="part"><span>${t.name}</span><b>${t.val}</b><div class="bar"><i style="width:${t.val}%;background:${Gt(t.val)}"></i></div></div>`;
  }
  function Gn(t) {
    let e = t.fallback.fams.filter((n) => n.vp && n.ids.length >= 3);
    return e.length
      ? `<p class="small">Пока проверены только направления линий:</p><ul class="good">${e.map((n) => `<li class="info">${n.ids.length} линий одного направления: разброс ${Et(n.vp.rms)}°</li>`).join("")}</ul>`
      : "";
  }
  D("toolPen").onclick = () => St("pen");
  D("toolLine").onclick = () => St("line");
  D("toolHidden").onclick = () => St("hidden");
  D("toolEraser").onclick = () => St("eraser");
  D("undo").onclick = un;
  D("redo").onclick = be;
  D("clear").onclick = () => {
    M.strokes.some((t) => !t.given) && (Qt(), (M.strokes = M.strokes.filter((t) => t.given)), Bt());
  };
  D("mFree").onclick = () => $e("free");
  D("mFace").onclick = () => $e("face");
  D("tCube").onclick = () => {
    (M.target = "cube"), Ot(), qt(), pt();
  };
  D("tBox").onclick = () => {
    (M.target = "box"), Ot(), qt(), pt();
  };
  D("newFace").onclick = Ee;
  D("hintBtn").onclick = () => {
    (M.hint = (M.hint + 1) % 4),
      (D("hintBtn").textContent = M.hint
        ? `Подсказка ${M.hint} из 3`
        : "Подсказка"),
      O();
  };
  D("exampleBtn").onclick = dn;
  D("helpBtn").onclick = () => {
    let t = D("help");
    (t.hidden = !t.hidden), D("helpBtn").setAttribute("aria-expanded", !t.hidden), requestAnimationFrame(ye);
  };
  D("fitPage").onclick = we;
  D("saveJ").onclick = jrAdd;
  D("recalc").onclick = recalcFresh;
  D("journalBtn").onclick = () => {
    let d = D("journal");
    d.open || (typeof d.showModal == "function" ? d.showModal() : d.setAttribute("open", "")), jrRender();
  };
  D("jClose").onclick = () => D("journal").close();
  D("jAnswer").onchange = (e) => ((jr.answer = e.target.checked), jrRender());
  document.querySelectorAll(".jtools .seg button").forEach((b) => (b.onclick = () => ((jr.filter = b.dataset.f), jrRender())));
  D("jExport").onclick = jrExport;
  D("jImport").onchange = (e) => {
    let f = e.target.files && e.target.files[0];
    f && jrImport(f), (e.target.value = "");
  };
  D("jGrid").addEventListener("click", (e) => {
    let b = e.target.closest("button[data-act]");
    if (!b) return;
    if (b.dataset.act === "load") return jrLoadToSheet(b.dataset.id);
    if (b.classList.contains("arm")) return jrDelete(b.dataset.id);
    b.classList.add("arm"), (b.textContent = "Точно удалить?"), setTimeout(() => b.isConnected && (b.classList.remove("arm"), (b.textContent = "Удалить")), 3e3);
  });
  (jr.entries = jrLoadLocal()), jrRender(), jrConnect();
  D("refToggle").onclick = () => ((M.ref.on = !M.ref.on), qt(), refSync());
  D("refClose").onclick = () => ((M.ref.on = !1), qt(), refSync());
  D("refPrev").onclick = () => refSet(M.ref.seed > 1 ? M.ref.seed - 1 : 999999);
  D("refNext").onclick = () => refSet(M.ref.seed < 999999 ? M.ref.seed + 1 : 1);
  D("refRand").onclick = () => refSet(1 + Math.floor(Math.random() * 999999));
  D("refSeed").addEventListener("input", (e) => {
    let v = e.target.value;
    v !== "" && +v >= 1 && ((M.ref.seed = refSeedOf(v)), qt(), drawRef());
  });
  D("refSeed").addEventListener("change", () => refSync());
  D("refSeed").addEventListener("keydown", (e) => {
    e.key === "Enter" && (refSync(), e.target.blur());
  });
  D("refCv").onclick = () => ((M.ref.big = !M.ref.big), qt(), refSync());
  new ResizeObserver(() => drawRef()).observe(D("refCv"));
  D("rotSheet").onclick = (e) => rotateSheet(e.shiftKey ? -1 : 1);
  D("fitVP").onclick = hn;
  for (let [t, e] of [
    ["fam", "lFam"],
    ["rays", "lRays"],
    ["horizon", "lHorizon"],
    ["answer", "lAnswer"],
    ["mine", "lMine"],
    ["guide", "lGuide"],
    ["pcheck", "propBtn"],
    ["answer", "ansBtn"],
  ])
    D(e).onclick = () => $t(t);
  D("underlayIn").addEventListener("change", (t) => {
    let e = t.target.files && t.target.files[0];
    if (!e) return;
    let n = new Image();
    (n.onload = () => {
      (M.underlay = n), (M.underlayRect = null), (D("underlayA").hidden = !1), O();
    }),
      (n.src = URL.createObjectURL(e));
  });
  D("underlayA").addEventListener("input", (t) => {
    (M.underlayA = +t.target.value), O();
  });
  // ---- Скриншот на проверку: картинка из буфера обмена, файла или перетаскиванием → штрихи на листе ----
  var shotBusy = !1,
    shotTimer = 0,
    isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || ""),
    kPaste = isMac ? "<kbd>⌘V</kbd>" : "<kbd>Ctrl+V</kbd>",
    kShot = isMac ? "<kbd>⌃⇧⌘4</kbd>" : "<kbd>Win+Shift+S</kbd>";
  function shotShow(html, ms) {
    clearTimeout(shotTimer), (D("shotMsg").innerHTML = html), (D("shot").hidden = !1);
    ms && (shotTimer = setTimeout(shotHide, ms));
  }
  function shotHide() {
    clearTimeout(shotTimer), (D("shot").hidden = !0);
  }
  async function pasteShot() {
    if (navigator.clipboard && navigator.clipboard.read)
      try {
        let items = await navigator.clipboard.read();
        for (let it of items) {
          let t = it.types.find((x) => x.startsWith("image/"));
          if (t) return importShot(await it.getType(t));
        }
        return shotShow(
          `В буфере обмена нет картинки. Сними рисунок в буфер (${kShot}) и нажми «Скриншот» ещё раз или ${kPaste}. Можно и перетащить файл на лист.`,
        );
      } catch {}
    // браузер не дал прочитать буфер из кнопки — вставка сочетанием клавиш работает всегда
    shotShow(`Нажми ${kPaste}, чтобы вставить скриншот, перетащи картинку на лист или выбери файл.`);
  }
  async function loadBitmap(blob) {
    if (window.createImageBitmap)
      try {
        return await createImageBitmap(blob);
      } catch {}
    return await new Promise((res, rej) => {
      let i = new Image(),
        u = URL.createObjectURL(blob);
      (i.onload = () => (URL.revokeObjectURL(u), res(i))), (i.onerror = rej), (i.src = u);
    });
  }
  async function importShot(blob) {
    if (!blob || shotBusy) return;
    if (blob.type && !blob.type.startsWith("image/"))
      return shotShow("Это не картинка. Нужен скриншот или фото рисунка (PNG, JPG, HEIC не подойдёт).");
    shotBusy = !0;
    shotShow("Распознаю линии на картинке…");
    try {
      let img;
      try {
        img = await loadBitmap(blob);
      } catch {
        return shotShow("Не получилось открыть картинку. Подойдёт PNG или JPG.");
      }
      let w = img.width,
        h = img.height,
        sc = Math.min(1, 1600 / Math.max(w, h));
      Math.max(w, h) < 500 && (sc = Math.min(3, 700 / Math.max(w, h)));
      let cw = Math.max(1, Math.round(w * sc)),
        ch = Math.max(1, Math.round(h * sc)),
        cv = document.createElement("canvas");
      (cv.width = cw), (cv.height = ch);
      let g = cv.getContext("2d", { willReadFrequently: !0 });
      (g.imageSmoothingQuality = "high"), g.drawImage(img, 0, 0, cw, ch);
      img.close && img.close();
      let data = g.getImageData(0, 0, cw, ch);
      await new Promise((r) => setTimeout(r, 30)); // дать показаться «распознаю…»
      let v = Vectorize.vectorize(data);
      if (v.error)
        return shotShow(
          v.error === "busy"
            ? "На картинке слишком много всего. Обрежь скриншот так, чтобы в нём остался только рисунок куба."
            : v.error === "small"
              ? "Картинка слишком маленькая."
              : "Не нашёл на картинке линий. Нужен рисунок тёмными линиями на светлом фоне (или светлыми на тёмном).",
        );
      let pl = Vectorize.place(v, data, F);
      M.mode !== "free" && $e("free", !0);
      Qt();
      (M.strokes = pl.strokes),
        (M.underlay = cv),
        (M.underlayRect = pl.rect),
        (M.underlayA = 0.3),
        (D("underlayA").value = "0.3"),
        (D("underlayA").hidden = !1),
        M.layers.mine || ((M.layers.mine = !0), te()),
        (M.result = null),
        (M.hl = null),
        Bt(),
        we(),
        shotShow(
          `Распознано линий: ${pl.strokes.length}. Серое — твоя картинка, тёмное — как я её прочитал.${v.cut ? ` Линии, уходящие за край картинки (обрывки соседних рисунков), не проверяю — их ${v.cut}.` : ""} Если что-то прочитано не так, сотри ластиком или дорисуй; ${isMac ? "⌘Z" : "Ctrl+Z"} — вернуть прежний рисунок.`,
          12e3,
        ),
        v.strokeWidth / Math.max(v.bbox[2] - v.bbox[0], v.bbox[3] - v.bbox[1], 1) > 0.022 &&
          shotShow(
            `Распознано линий: ${pl.strokes.length}. Линии очень толстые для такого размера рисунка — углы читаются неточно, и оценка может ошибаться. Для проверки лучше тонкая линия или рисунок крупнее.`,
            15e3,
          ),
        pl.strokes.length > 60 &&
          shotShow(
            `Распознано линий: ${pl.strokes.length} — похоже, на картинке есть лишнее (текст, рамки, штриховка). Обрежь скриншот до куба или сотри лишнее ластиком.`,
            15e3,
          );
    } catch (e) {
      shotShow("Не получилось распознать картинку: " + de(String((e && e.message) || e)));
    } finally {
      shotBusy = !1;
    }
  }
  D("pasteBtn").onclick = pasteShot;
  D("shotClose").onclick = shotHide;
  D("shotIn").addEventListener("change", (e) => {
    let f = e.target.files && e.target.files[0];
    f && importShot(f), (e.target.value = "");
  });
  document.addEventListener("paste", (e) => {
    if (D("journal").open || (document.body.dataset.tab || "check") !== "check") return;
    let items = [...((e.clipboardData && e.clipboardData.items) || [])],
      it = items.find((i) => i.kind === "file" && i.type.startsWith("image/"));
    if (!it) {
      let el = e.target;
      // текст вставляют в поле seed — не мешаем; в остальных местах подскажем, что нужна картинка
      el && el.tagName === "INPUT"
        ? 0
        : items.length && shotShow(`В буфере обмена текст, а не картинка. Сними рисунок в буфер (${kShot}) и вставь ${kPaste}.`, 8e3);
      return;
    }
    e.preventDefault(), importShot(it.getAsFile());
  });
  {
    let depth = 0,
      hasFile = (e) => e.dataTransfer && [...(e.dataTransfer.types || [])].includes("Files"),
      st = D("stage");
    st.addEventListener("dragenter", (e) => {
      hasFile(e) && (e.preventDefault(), depth++, (D("drop").hidden = !1));
    });
    st.addEventListener("dragover", (e) => {
      hasFile(e) && (e.preventDefault(), (e.dataTransfer.dropEffect = "copy"));
    });
    st.addEventListener("dragleave", () => {
      --depth <= 0 && ((depth = 0), (D("drop").hidden = !0));
    });
    st.addEventListener("drop", (e) => {
      if (!hasFile(e)) return;
      e.preventDefault(), (depth = 0), (D("drop").hidden = !0);
      let f = [...e.dataTransfer.files].find((f) => f.type.startsWith("image/")) || e.dataTransfer.files[0];
      importShot(f);
    });
  }
  new ResizeObserver(ye).observe(D("stage"));
  matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", () => {
    ve(), O(), Lt(), drawRef();
  });
  new MutationObserver(() => {
    ve(), O();
    drawRef();
  }).observe(document.documentElement, { attributes: !0, attributeFilter: ["data-theme"] });
  ve();
  var Qn = On();
  D("rotLabel").textContent = M.rot ? `${M.rot * 90}°` : "";
  refSync();
  Ot();
  te();
  St("pen");
  M.strokes = M.store.free || [];
  Qn ? pt() : dn();
  Lt();
  ye();
  window.perspectiveChecker = { state: M, toS: J, refBox };
})();
