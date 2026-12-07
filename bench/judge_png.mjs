// Судит разборы картинок из bench/export_scenes.mjs. Разбор — JSON на каждую картинку:
//   { lines: [{a, b, state}], issues: [{kind, sev}], ellipses: [{c, state}], ms }
// state линии: "ok" | "err" | "warn" | "free" | "short"; ошибка — issue с sev 2.
// node bench/judge_png.mjs <папка сцен> <папка разборов> [--js]   (--js: сначала разобрать нынешним JS)
import fs from "node:fs";
import path from "node:path";

const distSeg = (p, a, b) => {
  const v = [b[0] - a[0], b[1] - a[1]],
    t = Math.max(0, Math.min(1, ((p[0] - a[0]) * v[0] + (p[1] - a[1]) * v[1]) / (v[0] * v[0] + v[1] * v[1] || 1)));
  return Math.hypot(p[0] - a[0] - t * v[0], p[1] - a[1] - t * v[1]);
};

// тот же смысл, что judge() в bench/whole.mjs, но в пикселях картинки (масштаб 0,75)
export function judgeOne(t, r) {
  const sev2 = (r.issues || []).filter((i) => i.sev === 2);
  if (!t.bad) return { ok: sev2.length === 0, why: sev2.map((i) => i.kind).join(",") };
  if (t.line) {
    const hit = (r.lines || []).some((l) => l.state === "err" && [l.a, l.b].every((p) => distSeg(p, t.line.a, t.line.b) < 10));
    return { ok: hit, why: hit ? "" : "кривая линия не отмечена" };
  }
  if (t.ell) {
    const hit = (r.ellipses || []).some((e) => e.state === "err" && Math.hypot(e.c[0] - t.ell[0], e.c[1] - t.ell[1]) < 16);
    return { ok: hit, why: hit ? "" : "повёрнутый эллипс не найден" };
  }
  const hit = (r.issues || []).some((i) => (i.kind === "offhor" || i.kind === "lens" || (i.kind === "notvp" && i.sev >= 2)) && i.sev >= 1);
  return { ok: hit, why: hit ? "" : "чужой горизонт не найден" };
}

export function summary(index, resDir) {
  const rows = new Map();
  let fa = 0,
    nOk = 0,
    miss = 0,
    nBad = 0,
    ms = [];
  for (const t of index) {
    const f = path.join(resDir, t.file.replace(/\.png$/, ".json"));
    if (!fs.existsSync(f)) continue;
    const r = JSON.parse(fs.readFileSync(f, "utf8")),
      j = judgeOne(t, r),
      key = `${t.name} (${t.style})`,
      row = rows.get(key) || { n: 0, good: 0 };
    row.n++, j.ok && row.good++, rows.set(key, row), r.ms && ms.push(r.ms);
    t.bad ? (nBad++, j.ok || miss++) : (nOk++, j.ok || fa++);
  }
  return { rows, fa, nOk, miss, nBad, ms: ms.length ? ms.reduce((a, b) => a + b, 0) / ms.length : 0 };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [scenes, resDir] = process.argv.slice(2),
    index = JSON.parse(fs.readFileSync(path.join(scenes, "index.json"), "utf8"));
  if (process.argv.includes("--js")) {
    const { analyzeImage } = await import("./wholeimg.mjs");
    fs.mkdirSync(resDir, { recursive: true });
    for (const t of index) {
      const { r } = analyzeImage(path.join(scenes, t.file));
      fs.writeFileSync(
        path.join(resDir, t.file.replace(/\.png$/, ".json")),
        JSON.stringify({
          lines: r.lines.map((l) => ({ a: l.a, b: l.b, state: l.state })),
          issues: r.issues.map((i) => ({ kind: i.kind, sev: i.sev })),
          ellipses: (r.ellipses || []).map((e) => ({ c: e.c, state: e.state })),
          ms: r.ms,
        }),
      );
    }
  }
  const s = summary(index, resDir);
  console.log("сценарий (стиль)                         n  верно");
  for (const [k, v] of s.rows) console.log(`${k.padEnd(40)} ${String(v.n).padStart(2)}  ${String(v.good).padStart(5)}`);
  console.log(`ИТОГО: ложные тревоги ${s.fa}/${s.nOk}, пропущенные ошибки ${s.miss}/${s.nBad}, в среднем ${Math.round(s.ms)} мс`);
}
