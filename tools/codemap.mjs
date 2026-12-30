// Строит CODEMAP.md: где какая функция, что делает, кто её вызывает.
// node tools/codemap.mjs   Описания берутся из tools/notes.json, комментария над функцией или текстов внутри неё.
import fs from "node:fs";
const root = new URL("..", import.meta.url).pathname;
const notes = JSON.parse(fs.readFileSync(root + "tools/notes.json", "utf8"));
const MIN = 12; // функции короче не показываем, если для них нет описания
let out = "# Карта кода\n\nСоздаётся командой `node tools/codemap.mjs`, руками не править. Вызовы найдены по тексту, поэтому приблизительны.\nФормат: `имя` строки (длина) — что делает ← кто вызывает\n";
const used = new Set();
for (const f of ["worker", "app", "vectorize", "scene", "whole"]) {
  const L = fs.readFileSync(`${root}src/${f}.js`, "utf8").split("\n");
  const fns = [];
  L.forEach((l, i) => {
    const m = l.match(/^(\s{0,4})(?:async )?function ([\w$]+)\(/) || l.match(/^(\s{0,4})(?:var |let |const )?([\w$]+) = (?:async )?\([^()]*\) => \{$/);
    if (!m) return;
    let j = i;
    if (!/\}[;,]?$/.test(l)) for (j = i + 1; j < L.length && !(L[j].startsWith(m[1] + "}") ); j++);
    let c = [];
    for (let k = i - 1; k >= 0 && /^\s*\/\//.test(L[k]); k--) c.unshift(L[k].replace(/^\s*\/\/+[\s-]*/, "").replace(/[\s-]+$/, ""));
    fns.push({ n: m[2], a: i + 1, b: j + 1, c: c.join(" "), t: L.slice(i, j + 1).join("\n") });
  });
  out += `\n## src/${f}.js — ${L.length} строк\n${notes["#" + f] || ""}\n\n`;
  for (const x of fns) {
    const note = notes[`${f}.${x.n}`];
    if (note) used.add(`${f}.${x.n}`);
    const len = x.b - x.a + 1;
    if (len < MIN && !note) continue;
    const re = new RegExp(`(?<![.\\w$])${x.n.replace(/\$/g, "\\$&")}\\(`);
    const by = fns.filter((y) => y !== x && !(y.a < x.a && y.b > x.b) && re.test(y.t)).map((y) => y.n);
    const strs = [...x.t.matchAll(/["'`]([^"'`\n]*[а-яё]{3}[^"'`\n]*)["'`]/gi)].map((m) => m[1].trim());
    const d = note || (x.c && x.c.slice(0, 170)) || (strs.length ? "тексты: " + strs.slice(0, 3).join(" / ").slice(0, 120) : "?");
    out += `- \`${x.n}\` ${x.a}-${x.b} (${len}) — ${d}${by.length ? " ← " + by.slice(0, 6).join(", ") : ""}\n`;
  }
}
// Python: описание берётся из строки документации или комментария над функцией
let py = "# Карта кода sketch3d (Python)\n\nСоздаётся командой `node tools/codemap.mjs`, руками не править.\n";
const pyFiles = (d) => fs.readdirSync(root + d).filter((x) => x.endsWith(".py") && x !== "__init__.py").sort().map((x) => d.slice("sketch3d".length + 1) + (d === "sketch3d" ? "" : "/") + x);
for (const f of [...pyFiles("sketch3d"), ...pyFiles("sketch3d/bench")]) {
  const L = fs.readFileSync(`${root}sketch3d/${f}`, "utf8").split("\n");
  const doc = (i) => ((L[i] || "").match(/^\s*[rf]?\"\"\"(.*?)(\"\"\")?$/) || [])[1];
  py += `\n## sketch3d/${f} — ${L.length} строк\n${doc(0) || ""}\n`;
  L.forEach((l, i) => {
    const m = l.match(/^(?:def|class) (\w+)/);
    if (!m) return;
    let h = i;
    while (h < L.length && !/:\s*(#.*)?$/.test(L[h])) h++;
    let e = h + 1;
    while (e < L.length && (/^\s/.test(L[e]) || !L[e].trim())) e++;
    while (!L[e - 1].trim()) e--;
    let c = doc(h + 1);
    if (!c) { let k = i - 1; while (k >= 0 && /^(#|@)/.test(L[k])) k--; c = L.slice(k + 1, i).filter((x) => x[0] === "#").map((x) => x.replace(/^#+\s*/, "")).join(" "); }
    if (!c && e - i < 12) return;
    py += `- \`${m[1]}\` ${i + 1}-${e} (${e - i})${c ? " — " + c.slice(0, 150) : ""}\n`;
  });
}
fs.writeFileSync(root + "CODEMAP_PY.md", py);
const stale = Object.keys(notes).filter((k) => k[0] !== "#" && !used.has(k));
if (stale.length) console.log("В notes.json есть описания функций, которых больше нет: " + stale.join(", "));
fs.writeFileSync(root + "CODEMAP.md", out);
console.log(`CODEMAP.md: ${(out.length / 1024).toFixed(1)} KB, без описания: ${(out.match(/ — \?/g) || []).length}`);
