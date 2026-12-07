// Точность мерки «куб или нет» во вкладке (JS) на кубах и брусках 1:1:1,5 из proto/cubes_bench.py --export.
//   node bench/cubes_js.mjs proto/data/cubes
import fs from "node:fs";
import { analyzeImage } from "./wholeimg.mjs";
const dir = process.argv[2] || "proto/data/cubes";
const idx = JSON.parse(fs.readFileSync(`${dir}/index.json`, "utf8"));
const st = { true: [], false: [] },
  miss = { true: 0, false: 0 };
for (const t of idx) {
  const { r } = analyzeImage(`${dir}/${t.file}`, { cubes: !0 });
  const b = (r.boxFits || []).find((b) => b.ratio && b.full);
  b ? st[t.cube].push(Math.max(...b.ratio)) : miss[t.cube]++;
}
const q = (v, p) => v.slice().sort((a, b) => a - b)[Math.min(v.length - 1, Math.floor(p * v.length))];
for (const k of ["true", "false"]) {
  const v = st[k];
  console.log(`${k === "true" ? "куб 1:1:1" : "брусок 1:1:1,5"}: измерено ${v.length} из ${v.length + miss[k]}; медиана ${q(v, 0.5).toFixed(2)}, 90% ≤ ${q(v, 0.9).toFixed(2)}, 10% ≥ ${q(v, 0.1).toFixed(2)}; > 1,35: ${v.filter((x) => x > 1.35).length}`);
}
