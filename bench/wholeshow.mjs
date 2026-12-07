// Рисует случай стенда «рисунок целиком» в PNG: node bench/wholeshow.mjs <сценарий> <seed> [out.png]
import { createRequire } from "node:module";
import { loadAnalyzer } from "./lib.mjs";
import { makeScene, PAGE } from "./whole.mjs";
const [name, seed, outp = "whole.png"] = process.argv.slice(2);
const c = makeScene(name, +seed);
const r = loadAnalyzer().internals.analyzeWhole(c.strokes, { w: PAGE.w, h: PAGE.h, boxes: false });
const pal = ["#DD5F27", "#2C68D6", "#BF3A8C", "#2E9D6A", "#8A5CD0", "#C49A1C", "#1A9BB0", "#7A7A2A", "#B5523B", "#4466AA", "#AA44AA", "#44AA88"];
let svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${PAGE.w}" height="${PAGE.h}" style="background:#fff">`;
for (const s of c.strokes) svg += `<polyline fill="none" stroke="#ccc" stroke-width="4" points="${s.pts.map((p) => p.join(",")).join(" ")}"/>`;
r.lines.forEach((l, i) => {
  const col = l.state === "err" ? "red" : l.state === "warn" ? "orange" : l.vp >= 0 && l.state === "ok" ? pal[l.vp % pal.length] : "#000";
  svg += `<line x1="${l.a[0]}" y1="${l.a[1]}" x2="${l.b[0]}" y2="${l.b[1]}" stroke="${col}" stroke-width="2"/>`;
  svg += `<text x="${(l.a[0] + l.b[0]) / 2 + 4}" y="${(l.a[1] + l.b[1]) / 2}" font-size="11" fill="${col}">${i}:${l.vp}/${l.ang.toFixed(1)}</text>`;
  if (l.vp >= 0 && r.vps[l.vp].pt) svg += `<line x1="${(l.a[0] + l.b[0]) / 2}" y1="${(l.a[1] + l.b[1]) / 2}" x2="${r.vps[l.vp].pt[0]}" y2="${r.vps[l.vp].pt[1]}" stroke="${pal[l.vp % pal.length]}" stroke-width="0.5" stroke-dasharray="4 4"/>`;
});
if (r.horizon) svg += `<line x1="${r.horizon.p[0] - 3000 * r.horizon.dir[0]}" y1="${r.horizon.p[1] - 3000 * r.horizon.dir[1]}" x2="${r.horizon.p[0] + 3000 * r.horizon.dir[0]}" y2="${r.horizon.p[1] + 3000 * r.horizon.dir[1]}" stroke="#090" stroke-width="1"/>`;
svg += "</svg>";
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const b = await chromium.launch();
const pg = await b.newPage({ viewport: { width: PAGE.w, height: PAGE.h } });
await pg.setContent(svg);
await pg.screenshot({ path: outp });
await b.close();
console.log("vps", r.vps.map((v) => `${v.k}:${v.kind} n${v.n} ${v.pt ? v.pt.map(Math.round) : "∞" + v.dir.map((x) => x.toFixed(2))}${v.offAng ? " off" + v.offAng.toFixed(1) : ""}`).join(" | "));
console.log("issues", r.issues.map((i) => i.sev + ":" + i.title).join(" | "));
console.log("stats", JSON.stringify(r.stats), "ms", r.ms.toFixed(0));
