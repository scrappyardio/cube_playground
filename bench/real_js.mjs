// Настоящие рисунки с оценками автора (bench/real/index.json) — разбор вкладки (JS) с проверкой коробок.
//   node bench/real_js.mjs
import fs from "node:fs";
import { analyzeImage } from "./wholeimg.mjs";
const idx = JSON.parse(fs.readFileSync("bench/real/index.json", "utf8"));
let hit = 0,
  total = 0;
for (const t of idx) {
  const { r } = analyzeImage(`bench/real/${t.file}`, { cubes: !!t.cubes });
  const errs = r.issues.filter((i) => i.sev === 2 && (i.kind === "cube" || i.kind === "camera")).map((i) => i.title);
  const boxes = (r.boxFits || []).map((b) => `${b.state || "—"}${b.fit3 ? "*" : ""} ${(b.ratio || []).slice().sort((a, b) => a - b).map((x) => x.toFixed(1)).join(":")}`).join(", ") || "коробок нет";
  let mark = "";
  if (t.bad !== null) {
    total++;
    const ok = !!errs.length === t.bad;
    hit += ok;
    mark = ok ? "верно" : "НЕВЕРНО";
  }
  const want = t.bad === true ? "ошибка" : t.bad === false ? "верно" : "?";
  console.log(`${t.file.padEnd(24)} автор: ${want.padEnd(7)} вкладка: ${(errs.join("; ") || "ошибок нет").padEnd(48)} [${boxes}] ${mark}${r.boxFitError ? " ОШИБКА КОДА: " + r.boxFitError : ""}`);
}
console.log(`совпало с оценкой автора: ${hit} из ${total}`);
