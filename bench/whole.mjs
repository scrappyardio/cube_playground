// Стенд «рисунок целиком»: сцены из нескольких коробок, снятых одной камерой, нарисованные «от руки».
// Правильная сцена не должна получить ни одной ошибки, сцена с известной ошибкой должна её показать.
// node bench/whole.mjs [сцен на сценарий]
import { loadAnalyzer, loadSynth } from "./lib.mjs";
const an = loadAnalyzer();
const W = an.internals.analyzeWhole;
const S = loadSynth();
export const PAGE = { w: 1600, h: 1000 };

const gauss = (rng) => Math.sqrt(-2 * Math.log(rng() + 1e-12)) * Math.cos(2 * Math.PI * rng());
// линия от руки: дрожание концов, лёгкая дуга, мелкий шум
function handLine(p, q, rng, j = 1.4) {
  const a = [p[0] + gauss(rng) * j, p[1] + gauss(rng) * j],
    b = [q[0] + gauss(rng) * j, q[1] + gauss(rng) * j],
    L = Math.hypot(b[0] - a[0], b[1] - a[1]),
    n = [-(b[1] - a[1]) / (L || 1), (b[0] - a[0]) / (L || 1)],
    bow = gauss(rng) * 0.004 * L,
    k = Math.max(2, Math.round(L / 4)),
    pts = [];
  for (let i = 0; i <= k; i++) {
    const t = i / k,
      o = bow * 4 * t * (1 - t) + gauss(rng) * 0.35;
    pts.push([a[0] + (b[0] - a[0]) * t + n[0] * o, a[1] + (b[1] - a[1]) * t + n[1] * o]);
  }
  return { pts, hidden: false };
}
export const EDGES = [];
for (let i = 0; i < 8; i++) for (const bit of [1, 2, 4]) if (!(i & bit)) EDGES.push([i, i | bit]);

export const SCENARIOS = {
  ok_two_point: { bad: false },
  ok_same_yaw: { bad: false, sameYaw: true },
  ok_three_point_down: { bad: false, pitch: -22 },
  ok_wide: { bad: false, f: 650 },
  bad_line: { bad: true, line: true },
  bad_line_3pt: { bad: true, line: true, pitch: -20 },
  bad_horizon: { bad: true, shift: 0.35, n: 4 },
  // как обычно рисуют: только видимые рёбра (по три в каждом направлении)
  ok_visible: { bad: false, visible: true },
  ok_visible_3pt: { bad: false, visible: true, pitch: -20 },
  bad_line_visible: { bad: true, line: true, visible: true },
  bad_horizon_visible: { bad: true, shift: 0.35, n: 4, visible: true },
};

// Сцена: камера на высоте глаз, коробки на полу перед ней.
export function makeScene(name, seed) {
  const sc = SCENARIOS[name],
    rng = S.re(seed * 7919 + name.length * 104729 + name.charCodeAt(4)),
    f = sc.f || 800 + rng() * 700,
    pitch = ((sc.pitch || 0) * Math.PI) / 180,
    eye = sc.pitch > 0 ? 0.3 : 2.4 + rng() * 2,
    n = sc.n || 2 + Math.floor(rng() * 3),
    yaw0 = rng() * Math.PI,
    cp = Math.cos(pitch),
    sp = Math.sin(pitch),
    // мир: y вверх; камера смотрит вдоль +z и наклонена на pitch (вниз — отрицательный)
    proj = (X) => {
      const y = X[1] - eye,
        yc = y * cp - X[2] * sp,
        zc = y * sp + X[2] * cp;
      return [PAGE.w / 2 + (f * X[0]) / zc, PAGE.h / 2 - (f * yc) / zc];
    },
    boxes = [];
  for (let k = 0, tries = 0; k < n && tries < 400; tries++) {
    const yaw = sc.sameYaw ? yaw0 : yaw0 + (k * Math.PI) / 2 / n + 0.25 + rng() * 0.3,
      D = [0.7 + rng() * 1.3, sc.pitch > 0 ? 2 + rng() * 3 : 0.5 + rng() * 1.5, 0.7 + rng() * 1.3],
      z = (sc.pitch > 0 ? 9 : 5) + rng() * 6,
      x = (rng() - 0.5) * 6,
      c = Math.cos(yaw),
      s = Math.sin(yaw),
      X = [...Array(8).keys()].map((i) => {
        const lx = (i & 1 ? 0.5 : -0.5) * D[0],
          ly = i & 2 ? D[1] : 0,
          lz = (i & 4 ? 0.5 : -0.5) * D[2];
        return [x + c * lx + s * lz, ly, z - s * lx + c * lz];
      }),
      P = X.map(proj);
    const xs = P.map((p) => p[0]),
      ys = P.map((p) => p[1] - (sc.pitch > 0 ? -250 : sc.pitch < 0 ? 0 : 250)),
      bb = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
    // вырожденный ракурс (ребро вглубь почти точка или легло на другое ребро) — рисовать так не будут
    const ang = (u, v) => Math.acos(Math.min(1, Math.abs(u[0] * v[0] + u[1] * v[1]) / (Math.hypot(...u) * Math.hypot(...v) || 1))) * 57.3,
      dirs = [1, 2, 4].map((bit) => [P[bit][0] - P[0][0], P[bit][1] - P[0][1]]);
    if (dirs.some((d) => Math.hypot(...d) < 45) || ang(dirs[0], dirs[1]) < 18 || ang(dirs[0], dirs[2]) < 18 || ang(dirs[1], dirs[2]) < 18) continue;
    if (bb[0] < 60 || bb[1] < 60 || bb[2] > PAGE.w - 60 || bb[3] > PAGE.h - 60 || bb[2] - bb[0] < 110) continue;
    // коробки не перекрываются на картинке (иначе рисунок трудно читать и человеку)
    if (boxes.some((o) => !(bb[2] + 25 < o.bb[0] || o.bb[2] + 25 < bb[0] || bb[3] + 25 < o.bb[1] || o.bb[3] + 25 < bb[1]))) continue;
    boxes.push({ X, P: P.map((p) => [p[0], p[1] - (sc.pitch > 0 ? -250 : sc.pitch < 0 ? 0 : 250)]), bb }), k++;
  }
  if (boxes.length < 2) return null;
  const truth = { bad: sc.bad, name };
  if (sc.shift) {
    // одна коробка нарисована с другой высотой глаз, но на том же месте листа:
    // её точки схода оказываются на своём горизонте, выше или ниже общего
    const b = boxes[Math.floor(rng() * boxes.length)],
      sgn = rng() < 0.5 ? -1 : 1,
      oy = sc.pitch > 0 ? -250 : sc.pitch < 0 ? 0 : 250,
      eye2 = eye * (1 + sgn * sc.shift * 2),
      proj2 = (X) => {
        const y = X[1] - eye2,
          yc = y * cp - X[2] * sp,
          zc = y * sp + X[2] * cp;
        return [PAGE.w / 2 + (f * X[0]) / zc, PAGE.h / 2 - (f * yc) / zc - oy];
      },
      Q = b.X.map(proj2),
      my = (A) => A.reduce((g, p) => g + p[1], 0) / 8;
    const dy = my(b.P) - my(Q);
    b.P = Q.map((p) => [p[0], p[1] + dy]);
    truth.box = boxes.indexOf(b);
    truth.dy = dy;
  }
  // видимость граней: глаз в (0, eye, 0) мира (наклон камеры на видимость не влияет)
  const visEdges = (b) => {
    const cen = [0, 1, 2].map((t) => b.X.reduce((g, x) => g + x[t], 0) / 8),
      face = (bit, side) => {
        const v = [...Array(8).keys()].filter((i) => (i & bit ? 1 : 0) === side),
          fc = [0, 1, 2].map((t) => v.reduce((g, i) => g + b.X[i][t], 0) / 4),
          nrm = fc.map((x, t) => x - cen[t]),
          eyeV = [fc[0], fc[1] - eye, fc[2]];
        return nrm[0] * eyeV[0] + nrm[1] * eyeV[1] + nrm[2] * eyeV[2] < 0;
      };
    return EDGES.filter(([i, j]) => {
      const own = i ^ j;
      return [1, 2, 4].some((bit) => bit !== own && face(bit, i & bit ? 1 : 0));
    });
  };
  const strokes = [],
    meta = [];
  boxes.forEach((b, bi) =>
    (sc.visible ? visEdges(b) : EDGES).forEach(([i, j]) => {
      strokes.push(handLine(b.P[i], b.P[j], rng)), meta.push({ box: bi, i, j });
    }),
  );
  if (sc.line) {
    // одно ребро повёрнуто вокруг своего конца на 4–8°
    let k;
    do k = Math.floor(rng() * strokes.length);
    while (Math.hypot(...[0, 1].map((t) => boxes[meta[k].box].P[meta[k].i][t] - boxes[meta[k].box].P[meta[k].j][t])) < 90);
    const { box, i, j } = meta[k],
      p = boxes[box].P[i],
      q = boxes[box].P[j],
      v = [q[0] - p[0], q[1] - p[1]],
      // заметная ошибка: конец уходит не меньше чем на 18 единиц (как у человека, а не дрожание руки)
      a = Math.min(0.2, Math.max((5 * Math.PI) / 180, Math.atan((18 + rng() * 10) / Math.hypot(...v)))) * (rng() < 0.5 ? -1 : 1),
      q2 = [p[0] + v[0] * Math.cos(a) - v[1] * Math.sin(a), p[1] + v[0] * Math.sin(a) + v[1] * Math.cos(a)];
    strokes[k] = handLine(p, q2, rng);
    truth.line = { a: p, b: q2 };
  }
  return { strokes, truth, boxes };
}

// Найдена ли известная ошибка
export function judge(c, r) {
  const sev2 = r.issues.filter((i) => i.sev === 2);
  if (!c.truth.bad) return { ok: sev2.length === 0, why: sev2.map((i) => i.title).join("; ") };
  if (c.truth.line) {
    const t = c.truth.line,
      hit = r.lines.some((l) => l.state === "err" && [l.a, l.b].every((p) => distSeg(p, t.a, t.b) < 12));
    return { ok: hit, why: hit ? "" : "кривая линия не отмечена" };
  }
  const hit = r.issues.some((i) => (i.kind === "offhor" || i.kind === "lens") && i.sev >= 1);
  return { ok: hit, why: hit ? "" : "точка схода не на горизонте не найдена" };
}
function distSeg(p, a, b) {
  const v = [b[0] - a[0], b[1] - a[1]],
    t = Math.max(0, Math.min(1, ((p[0] - a[0]) * v[0] + (p[1] - a[1]) * v[1]) / (v[0] * v[0] + v[1] * v[1] || 1)));
  return Math.hypot(p[0] - a[0] - t * v[0], p[1] - a[1] - t * v[1]);
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const N = +(process.argv[2] || 20),
    only = process.argv[3];
  let falseAlarm = 0,
    nOk = 0,
    missed = 0,
    nBad = 0;
  console.log("сценарий               n  верно  ср.балл  точек  мс");
  for (const name of Object.keys(SCENARIOS)) {
    if (only && name !== only) continue;
    let n = 0,
      good = 0,
      sum = 0,
      vps = 0,
      ms = 0;
    for (let seed = 1; n < N && seed < N * 5; seed++) {
      const c = makeScene(name, seed);
      if (!c) continue;
      n++;
      const r = W(c.strokes, { w: PAGE.w, h: PAGE.h, boxes: !!process.env.BOXES }),
        j = judge(c, r);
      j.ok ? good++ : console.log(`  ✗ ${name} ${seed}: ${j.why} (балл ${r.score})`);
      (sum += r.score ?? 0), (vps += r.vps.length), (ms = Math.max(ms, r.ms));
      c.truth.bad ? (nBad++, j.ok || missed++) : (nOk++, j.ok || falseAlarm++);
    }
    console.log(`${name.padEnd(22)} ${String(n).padStart(2)}  ${String(good).padStart(5)}  ${(sum / n).toFixed(0).padStart(7)}  ${(vps / n).toFixed(1).padStart(5)}  ${ms.toFixed(0).padStart(4)}`);
  }
  console.log(`ИТОГО: ложные тревоги ${falseAlarm}/${nOk}, пропущенные ошибки ${missed}/${nBad}`);
  // Пороги: ложных тревог не больше 4%, найдено не меньше половины ошибок (часть ошибок на синтетических
  // сценах не видна и человеку: короткие рёбра, совпадения направлений).
  process.exitCode = falseAlarm > 0.04 * nOk || missed > 0.5 * nBad ? 1 : 0;
}
