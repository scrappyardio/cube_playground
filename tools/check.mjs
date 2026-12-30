// Проверка после правки. Что запускать:
//   node tools/check.mjs ui     правки интерфейса: синтаксис и сборка, секунды
//   node tools/check.mjs        правки анализа в src/worker.js: ещё и тесты, несколько минут
//   node tools/check.mjs py     правки sketch3d (Python): 24 рисунка с известным ответом, несколько минут
//   node tools/check.mjs save   записать нынешние цифры JS как эталон (решает человек)
import fs from "node:fs";
import vm from "node:vm";
import { spawnSync } from "node:child_process";
const root = new URL("..", import.meta.url).pathname;
const mode = process.argv[2] || "full";
const file = root + "tools/baseline.json";
const bad = [];
if (mode === "py") python();
const node = (...a) => {
  const r = spawnSync("node", a, { cwd: root, encoding: "utf8", maxBuffer: 1e8 });
  if (r.status !== 0) bad.push(`${a.join(" ")} упал: ${(r.stderr || r.stdout).trim().split("\n").slice(0, 6).join(" | ")}`);
  return r.stdout || "";
};
for (const f of ["worker", "app", "vectorize", "scene", "whole"]) {
  try { new vm.Script(fs.readFileSync(`${root}src/${f}.js`, "utf8"), { filename: `src/${f}.js` }); }
  catch (e) { bad.push(`синтаксис: ${e.stack.split("\n").slice(0, 3).join(" ")}`); }
}
if (!fs.readFileSync(root + "src/app.js", "utf8").includes("  var F = { w: 1600, h: 1e3 }")) bad.push("src/app.js: пропала строка `var F = { w: 1600, h: 1e3 }`, без неё не работают тесты");
if (!bad.length) { node("build.mjs"); node("tools/codemap.mjs"); }
if (!bad.length && mode !== "ui") {
  console.log("Сборка в порядке, запускаю тесты…");
  const num = (s, re) => { const m = s.match(re); if (!m) bad.push("не нашёл в выводе теста: " + re); return m ? +m[1] : null; };
  const run = node("bench/run.mjs", "15"), fuzz = node("bench/fuzz.mjs", "30"), refs = node("bench/refs.mjs", "20"), whole = node("bench/whole.mjs", "4");
  const now = {
    "ложные тревоги": num(run, /ложные тревоги (\d+)/), "пропущенные ошибки": num(run, /пропущенные ошибки (\d+)/),
    "крахи": num(run, /крахи (\d+)/), "не нашёл коробку": num(run, /не нашёл коробку (\d+)/),
    "сбои на каракулях": num(fuzz, /сбоев (\d+)/),
    "целиком: ложные тревоги": num(whole, /ИТОГО: ложные тревоги (\d+)/), "целиком: пропущенные ошибки": num(whole, /ИТОГО: ложные тревоги.*пропущенные ошибки (\d+)/),
    "верные образцы не прошли": (() => { const m = refs.match(/прошли (\d+)\/(\d+)/); if (!m) { bad.push("не прочитал refs"); return null; } return m[2] - m[1]; })(),
  };
  if (mode === "save") { fs.writeFileSync(file, JSON.stringify(now, null, 2) + "\n"); console.log("Эталон записан", now); }
  else {
    const base = JSON.parse(fs.readFileSync(file, "utf8"));
    compare(now, base);
  }
}
finish();

function compare(now, base) {
  for (const k in now) {
    console.log(`${now[k] > base[k] ? "ХУЖЕ" : now[k] < base[k] ? "лучше" : "ок  "}  ${k}: ${now[k]} (эталон ${base[k]})`);
    if (now[k] > base[k]) bad.push(`${k}: было ${base[k]}, стало ${now[k]}`);
  }
}
function finish() {
console.log(bad.length ? "\nНЕ ПРОШЛО\n- " + bad.join("\n- ") : "\nПРОШЛО");
process.exit(bad.length ? 1 : 0);
}
// Эталон Python свой на каждом компьютере (подгонка чуть зависит от библиотек): первый запуск на чистом коде записывает его.
function python() {
  const py = root + "sketch3d/.venv/bin/python", mine = root + "sketch3d/out/check-baseline.json", set = "sketch3d/data/check";
  if (!fs.existsSync(py)) { console.log("Нет sketch3d/.venv: один раз запусти sketch3d/start.sh, он поставит библиотеки."); process.exit(1); }
  const run = (...a) => {
    const r = spawnSync(py, ["-W", "ignore", ...a], { cwd: root, encoding: "utf8", maxBuffer: 1e8 });
    if (r.status !== 0) { bad.push(`python ${a.join(" ")} упал: ${(r.stderr || "").trim().split("\n").slice(-5).join(" | ")}`); finish(); }
    return r.stdout;
  };
  run("-m", "compileall", "-q", "sketch3d");
  if (!fs.existsSync(root + set + "/index.json")) run("-m", "sketch3d.bench.synth", set, "24", "--seed", "7");
  console.log("Проверяю 24 рисунка, это несколько минут…");
  const m = run("-m", "sketch3d.bench.evaluate", set).match(/ложные тревоги (\d+)\/\d+, найдено ошибок (\d+)\/(\d+)/);
  if (!m) { bad.push("не прочитал итог evaluate"); finish(); }
  const now = { "ложные тревоги": +m[1], "не найдено ошибок": m[3] - m[2] };
  if (!fs.existsSync(mine)) {
    const dirty = spawnSync("git", ["diff", "--quiet", "HEAD", "--", "sketch3d"], { cwd: root }).status !== 0;
    if (dirty) { bad.push("эталона ещё нет, а код уже изменён: запиши эталон на чистой версии"); finish(); }
    fs.mkdirSync(root + "sketch3d/out", { recursive: true });
    fs.writeFileSync(mine, JSON.stringify(now));
    console.log("Эталон Python записан:", now);
  } else compare(now, JSON.parse(fs.readFileSync(mine, "utf8")));
  finish();
}
