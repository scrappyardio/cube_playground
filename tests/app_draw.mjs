// Браузерный тест приложения sketch3d: рисование на странице. Запускает сервер, рисует мышью куб
// (невидимые рёбра пунктиром), разбирает, проверяет отмену, «Дорисовать» и сохранение после перезагрузки.
//   node tests/app_draw.mjs           (нужны sketch3d/.venv и Playwright)
import { createRequire } from "node:module";
import { spawn } from "node:child_process";
import path from "node:path";
import os from "node:os";
import fs from "node:fs";
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const root = path.resolve(new URL("..", import.meta.url).pathname);
const JOURNAL = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "sk-journal-")), "journal.json");
const PORT = 8790 + Math.floor(Math.random() * 9);
const srv = spawn(root + "/sketch3d/.venv/bin/python", ["-W", "ignore", "-m", "sketch3d.app"], { cwd: root, env: { ...process.env, NO_BROWSER: "1", PORT: String(PORT), SK_JOURNAL: JOURNAL }, stdio: "ignore" });
let fails = 0;
const ok = (c, msg) => { console.log(`  ${c ? "✓" : "✗"} ${msg}`); if (!c) fails++; };

// правильный куб: поворот, камера, проекция в лист 1200×900; дальний угол — невидимый
function cube(yaw = 0.6, pit = 0.45, D = 6, f = 1100) {
  const V = [];
  for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) {
    const X = x * Math.cos(yaw) + z * Math.sin(yaw), Z = -x * Math.sin(yaw) + z * Math.cos(yaw);
    const Y2 = y * Math.cos(pit) - Z * Math.sin(pit), Z2 = y * Math.sin(pit) + Z * Math.cos(pit) + D;
    V.push({ p: [600 + (f * X) / Z2, 450 - (f * Y2) / Z2], z: Z2, s: [x, y, z] });
  }
  const far = V.reduce((a, v, i) => (v.z > V[a].z ? i : a), 0);
  const E = [];
  for (let i = 0; i < 8; i++) for (let j = i + 1; j < 8; j++) if (V[i].s.filter((c, k) => c !== V[j].s[k]).length === 1) E.push({ a: V[i].p, b: V[j].p, hidden: i === far || j === far });
  return E;
}

try {
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1440, height: 1000 } });
  const errs = [];
  pg.on("pageerror", (e) => errs.push(String(e)));
  pg.on("console", (m) => m.type() === "error" && errs.push(m.text()));
  let lastRes = null;  // последний ответ разбора — где на рисунке распознанные линии
  pg.on("response", async (r) => { if (r.url().endsWith("/analyze")) try { lastRes = await r.json(); } catch {} });
  for (let t = 0; ; t++) {
    try { await pg.goto(`http://127.0.0.1:${PORT}/`); break; } catch (e) { if (t > 60) throw e; await new Promise((r) => setTimeout(r, 500)); }
  }
  console.log("Рисование в приложении");
  await pg.click("#drawMode");
  await pg.evaluate(() => document.querySelector('[data-intent="cube"]').click());
  ok(!!(await pg.$("#pad")), "«Рисовать здесь» открывает лист");
  ok(await pg.$eval("#refCard", (e) => getComputedStyle(e).display === "none"), "без референса лист на всю ширину");
  let box = await (await pg.$("#pad")).boundingBox();
  const page = ([x, y]) => [box.x + (x / 1200) * box.width, box.y + (y / 900) * box.height];
  const drawEdges = async (E) => {
    // страница могла прокрутиться (нажатия кнопок) — где лист сейчас
    await pg.$eval("#pad", (e) => e.scrollIntoView({ block: "center" }));
    box = await (await pg.$("#pad")).boundingBox();
    for (const e of E) {
      await pg.keyboard.press(e.hidden ? "d" : "b");
      const a = page(e.a), c = page(e.b);
      await pg.mouse.move(a[0], a[1]);
      await pg.mouse.down();
      for (let t = 1; t <= 20; t++) await pg.mouse.move(a[0] + ((c[0] - a[0]) * t) / 20 + Math.sin(t) * 0.6, a[1] + ((c[1] - a[1]) * t) / 20);
      await pg.mouse.up();
    }
  };
  await drawEdges(cube());
  const strokes = () => pg.evaluate(() => JSON.parse(localStorage.getItem("sketch3d.strokes") || "[]").length);
  ok((await strokes()) === 12, "12 штрихов на листе");
  ok(/Все три направления сходятся/.test(await pg.textContent("#liveBar")), "на лету: три направления сходятся");
  await pg.keyboard.press("Enter");
  await pg.waitForFunction(() => /ошиб/.test(document.getElementById("status").textContent), null, { timeout: 300000 });
  const st = await pg.textContent("#status"), titles = await pg.$$eval("#issues h3", (x) => x.map((e) => e.textContent));
  ok(st.startsWith("ошибок нет"), `правильный куб — ошибок нет (${st})`);
  ok(titles.some((t) => /Форма: куб/.test(t)), "форма — куб");
  ok(titles.some((t) => /Мерка пропорций куба: все рёбра верны/.test(t)), "мерка пропорций: у правильного куба все рёбра верны");
  ok(titles.some((t) => /Строгость: набросок \(рисунок на странице\)/.test(t)), "строгость для рисунка на странице — набросок");
  // балл и журнал
  const score = +(await pg.textContent("#scoreNum"));
  ok(score >= 90 && (await pg.textContent("#scoreGrade")) === "Отлично", `балл правильного куба ${score} — «${await pg.textContent("#scoreGrade")}»`);
  ok((await pg.$$("#scoreParts .sbar")).length === 4 && (await pg.$$eval("#good li.y", (x) => x.length)) >= 3, "разбивка балла из 4 частей и что получилось");
  ok((await pg.$$eval("#drwSlot svg line[stroke='#d9772b'], #drwSlot svg line[stroke='#3b6fd6'], #drwSlot svg line[stroke='#c0479a']", (x) => x.length)) >= 9, "рёбра раскрашены по направлениям");
  await pg.keyboard.press("t");
  await pg.keyboard.press("h");
  ok((await pg.$$("#drwSlot svg circle")).length >= 1 && (await pg.$$("#drwSlot svg line[stroke='#5b636e']")).length === 1, "T — лучи к точкам схода, H — горизонт");
  await pg.keyboard.press("t");
  await pg.keyboard.press("h");
  // образец для срисовки: окошко, листается, на разбор не влияет
  await pg.keyboard.press("o");
  const smp1 = await (await pg.$("#smpCv")).screenshot();
  await pg.click("#smpNext");
  ok(!(await pg.$eval("#sample", (e) => e.hidden)) && (await pg.inputValue("#smpSeed")) === "2" && !smp1.equals(await (await pg.$("#smpCv")).screenshot()), "O — образец; ▶ — следующий");
  await pg.click("#smpClose");
  await pg.keyboard.press("3");
  ok(!(await pg.$eval("#m3d", (e) => e.hidden)) && /Рёбра 1,0/.test(await pg.textContent("#v3Info")), "3 — предмет в 3D");
  await pg.keyboard.press("Escape");
  await pg.click("#toJournal");
  await pg.waitForFunction(() => /журнале/.test(document.getElementById("toJournal").textContent));
  ok(JSON.parse(fs.readFileSync(JOURNAL, "utf8")).length === 1, "«В журнал» сохраняет запись в файл");
  await pg.click("#edit");
  ok(!!(await pg.$("#pad")), "«Дорисовать» возвращает лист");
  await pg.keyboard.press("Meta+z");
  ok((await strokes()) === 11, "⌘Z убирает штрих");
  await pg.reload();
  await pg.click("#drawMode");
  ok((await strokes()) === 11 && (await pg.$eval("#padHint", (e) => e.hidden)), "после перезагрузки рисунок на месте");
  await pg.click("#wipe");
  ok((await strokes()) === 0 && (await pg.$eval("#check", (e) => e.disabled)), "«Стереть всё» очищает лист");
  // инструменты: прямая, ластик, отменить / вернуть
  const drag = async (p0, p1, n = 12) => {
    await pg.$eval("#pad", (e) => e.scrollIntoView({ block: "center" })); box = await (await pg.$("#pad")).boundingBox(); const a = page(p0), c = page(p1); await pg.mouse.move(a[0], a[1]); await pg.mouse.down(); for (let t = 1; t <= n; t++) await pg.mouse.move(a[0] + ((c[0] - a[0]) * t) / n, a[1] + ((c[1] - a[1]) * t) / n + (t % 2 ? 3 : -3)); await pg.mouse.up(); };
  const strokeList = () => pg.evaluate(() => JSON.parse(localStorage.getItem("sketch3d.strokes") || "[]"));
  await pg.keyboard.press("l");
  await drag([200, 300], [800, 300]);
  let sl = await strokeList();
  ok(sl.length === 1 && sl[0].pts.length === 2, "«Прямая» (L) рисует ровный отрезок из двух точек");
  await pg.keyboard.press("e");
  await drag([500, 250], [500, 350], 6);
  sl = await strokeList();
  ok(sl.length === 2, `ластик (E) разрезает линию на две (${sl.length})`);
  await pg.keyboard.press("Meta+z");
  ok((await strokeList()).length === 1, "⌘Z отменяет стирание");
  await pg.keyboard.press("Meta+Shift+z");
  ok((await strokeList()).length === 2, "⇧⌘Z возвращает");
  await pg.keyboard.press("b");
  await pg.keyboard.down("Shift");
  await drag([200, 500], [700, 600]);
  await pg.keyboard.up("Shift");
  sl = await strokeList();
  ok(sl.length === 3 && sl[2].pts.length === 2, "карандаш с Shift — прямая");
  await pg.click("#wipe");
  // тот же куб, но один видимый угол сдвинут на 45 px — ошибка должна найтись
  const E = cube(), top = E.filter((e) => !e.hidden).map((e) => e.a).reduce((m, p) => (p[1] < m[1] ? p : m));
  const moved = [top[0] + 45, top[1] + 10];
  const shift = (p) => (p[0] === top[0] && p[1] === top[1] ? moved : p);
  await drawEdges(E.map((e) => ({ ...e, a: shift(e.a), b: shift(e.b) })));
  ok(/уходит на \d/.test(await pg.textContent("#liveBar")), `на лету: сдвинутый угол виден сразу (${(await pg.textContent("#liveBar")).replace(/\s+/g, " ").slice(0, 90)})`);
  await pg.click('[data-intent="cube"]'); // «Куб»: иначе сдвинутый угол можно принять за срезанное ребро
  await pg.waitForFunction(() => /ошиб/.test(document.getElementById("status").textContent), null, { timeout: 300000 });
  const st2 = await pg.textContent("#status");
  ok(/^ошибок: \d/.test(st2), `сдвинутый угол — ошибка найдена (${st2})`);
  const score2 = +(await pg.textContent("#scoreNum"));
  ok(score2 <= 74, `балл куба с ошибкой ${score2} — «${await pg.textContent("#scoreGrade")}»`);
  await pg.click("#toJournal");
  await pg.waitForFunction(() => /журнале/.test(document.getElementById("toJournal").textContent));
  await pg.click("#journalBtn");
  await pg.waitForSelector("#jBody .entry");
  ok((await pg.$$("#jBody .entry")).length === 2 && /средний балл/.test(await pg.textContent("#jBody")), "журнал: 2 записи и статистика");
  ok(/нужно ещё 8 записей/.test(await pg.textContent("#jBody .goal")), "журнал: цель «8 из 10 на 90+»");
  await pg.click("#jBody .verd [data-v='wrong']");
  await pg.waitForFunction(() => document.querySelector("#jBody .verd [data-v='wrong']").getAttribute("aria-pressed") === "true");
  await pg.fill("#jBody .verd input", "сдвинул верхний угол");
  await pg.dispatchEvent("#jBody .verd input", "change");
  await pg.waitForTimeout(500);
  const marked = JSON.parse(fs.readFileSync(JOURNAL, "utf8")).find((e) => e.verdict);
  ok(marked && marked.verdict === "wrong" && marked.comment === "сдвинул верхний угол", "журнал: отметка «ошибается» и комментарий сохраняются");
  const del = await pg.$("#jBody [data-del]");
  await del.click();
  ok((await pg.$$("#jBody .entry")).length === 2, "удаление — только со второго нажатия");
  await del.click();
  await pg.waitForFunction(() => document.querySelectorAll("#jBody .entry").length === 1);
  ok(JSON.parse(fs.readFileSync(JOURNAL, "utf8")).length === 1, "запись удалена из файла");
  await pg.click("#jBody [data-open]");
  ok(!!(await pg.$("#pad")) && (await strokes()) === 12, "«На лист» возвращает рисунок из журнала");
  await pg.click("#example");
  await pg.waitForFunction(() => /ошиб/.test(document.getElementById("status").textContent), null, { timeout: 300000 });
  ok(/^ошибок: \d/.test(await pg.textContent("#status")), "«Пример» — куб с ошибкой, ошибка найдена");
  // правка линий на результате: слой распознанных, убрать одну, дорисовать свою, разобрать с правками
  console.log("Правка линий на результате");
  await pg.click('.chip[data-l="lines"]');
  ok((await pg.$$("#drwSlot svg circle")).length >= 2 * lastRes.result.drawn.length, `слой «Распознанные линии»: ${lastRes.result.drawn.length} линий с концами`);
  const [IW, IH] = lastRes.result.image;
  let sv = null;
  const place = async () => { await pg.$eval("#drwSlot svg", (e) => e.scrollIntoView({ block: "center" })); sv = await (await pg.$("#drwSlot svg")).boundingBox(); };
  const scr = ([x, y]) => [sv.x + (x / IW) * sv.width, sv.y + (y / IH) * sv.height];
  const n0 = lastRes.result.drawn.length, [la, lb] = lastRes.result.drawn[0];
  await pg.click("#lnDrop");
  await place();
  const mid = scr([(la[0] + lb[0]) / 2, (la[1] + lb[1]) / 2]);
  await pg.mouse.click(mid[0], mid[1]);
  ok(/\(1\)/.test(await pg.textContent("#lnApply")), "«Убрать линию»: щелчок по линии — одна правка");
  await pg.click("#lnAdd");
  await place();
  const p0 = scr([IW * 0.1, IH * 0.1]), p1 = scr([IW * 0.35, IH * 0.12]);
  await pg.mouse.move(p0[0], p0[1]); await pg.mouse.down();
  for (let t = 1; t <= 10; t++) await pg.mouse.move(p0[0] + ((p1[0] - p0[0]) * t) / 10, p0[1] + ((p1[1] - p0[1]) * t) / 10);
  await pg.mouse.up();
  ok(/\(2\)/.test(await pg.textContent("#lnApply")), "«Дорисовать линию»: проведённая линия — вторая правка");
  lastRes = null;
  await pg.click("#lnApply");
  await pg.waitForFunction(() => /ошиб/.test(document.getElementById("status").textContent), null, { timeout: 300000 });
  await pg.waitForTimeout(300);
  const ed = lastRes && lastRes.result.edits;
  ok(ed && ed.add.length === 1 && ed.drop.length === 1 && lastRes.result.drawn.length === n0, `разбор с правками: одна линия убрана, одна добавлена (линий ${lastRes && lastRes.result.drawn.length} из ${n0})`);
  ok(!lastRes.result.drawn.some(([a, b]) => Math.hypot(a[0] - la[0], a[1] - la[1]) + Math.hypot(b[0] - lb[0], b[1] - lb[1]) < 4), "убранной линии в разборе нет");
  await pg.click("#quit");
  await pg.waitForTimeout(1500);
  ok((await pg.$eval("#off", (e) => !e.hidden)) && srv.exitCode !== null, "«Выключить» выключает приложение");
  ok(!errs.length, "ошибок в консоли нет" + (errs.length ? ": " + errs.join(" | ") : ""));
  await b.close();
} finally {
  srv.kill();
}
console.log(fails ? `\nНе прошло: ${fails}` : "\nВсе проверки пройдены");
process.exit(fails ? 1 : 0);
