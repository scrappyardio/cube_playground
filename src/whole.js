// Вкладка «Рисунок целиком»: референс и свой рисунок из буфера обмена (⌘V), файлом или перетаскиванием.
// Свой рисунок проверяется весь сразу: общие точки схода, горизонт, третья точка, линии мимо точек схода,
// коробки по отдельности. Референс — только для сравнения глазами: рядом или полупрозрачно под рисунком.
(() => {
  const $ = (id) => document.getElementById(id);
  const KEY = "perspective-checker.whole.v1";
  const isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || "");
  const kPaste = isMac ? "⌘V" : "Ctrl+V";
  const S = {
    slot: "ref", // куда ляжет следующая вставленная картинка
    view: "side", // рядом / поверх / без референса
    alpha: 0.45,
    show: { vp: !0, hor: !0, lines: !0, fix: !0, boxes: !1 },
    cubes: !1, // на рисунке кубы: коробка с неравными рёбрами в пространстве — ошибка
    strict3: !0, // только три точки схода: две на горизонте и вертикали; остальные направления — ошибка
    refT: { dx: 0, dy: 0, k: 1 }, // сдвиг и масштаб референса в режиме «поверх»
  };
  try {
    const s = JSON.parse(localStorage.getItem(KEY) || "null");
    if (s) Object.assign(S, s, { show: { ...S.show, ...(s.show || {}) }, refT: { ...S.refT, ...(s.refT || {}) } });
  } catch {}
  const save = () => {
    try {
      localStorage.setItem(KEY, JSON.stringify(S));
    } catch {}
  };
  // картинки — отдельно: большие; если места нет, живут до перезагрузки страницы
  const saveImg = (slot, cv) => {
    try {
      if (!cv) return localStorage.removeItem(KEY + "." + slot);
      let url = slot === "drw" ? cv.toDataURL("image/png") : "";
      if (!url || url.length > 1.6e6) url = cv.toDataURL("image/jpeg", 0.88);
      localStorage.setItem(KEY + "." + slot, url);
    } catch {
      try {
        localStorage.removeItem(KEY + "." + slot);
      } catch {}
    }
  };

  const saveUE = (d) => {
    try {
      localStorage.setItem(KEY + ".ue", JSON.stringify(d.userEll || []));
    } catch {}
  };
  let ref = null, // { cv, w, h }
    drw = null, // { cv, w, h, strokes, demo }
    res = null,
    pending = !1, // коробки ещё считаются
    busy = !1,
    jobId = 0,
    msg = "",
    sel = null, // подсветка: { lines: Set, vps: Set, box }
    marking = null; // точки эллипса, который сейчас отмечают

  // ---------- картинки ----------
  async function loadBitmap(blob) {
    if (window.createImageBitmap)
      try {
        return await createImageBitmap(blob);
      } catch {}
    return await new Promise((ok, no) => {
      const i = new Image(),
        u = URL.createObjectURL(blob);
      (i.onload = () => (URL.revokeObjectURL(u), ok(i))), (i.onerror = no), (i.src = u);
    });
  }
  function toCanvas(img) {
    const w = img.width,
      h = img.height;
    let k = Math.min(1, 1600 / Math.max(w, h));
    Math.max(w, h) < 500 && (k = Math.min(3, 700 / Math.max(w, h)));
    const cv = document.createElement("canvas");
    (cv.width = Math.max(1, Math.round(w * k))), (cv.height = Math.max(1, Math.round(h * k)));
    const g = cv.getContext("2d", { willReadFrequently: !0 });
    (g.fillStyle = "#fff"), g.fillRect(0, 0, cv.width, cv.height); // прозрачный PNG — на белом
    (g.imageSmoothingQuality = "high"), g.drawImage(img, 0, 0, cv.width, cv.height);
    return cv;
  }
  async function putImage(blob, slot = S.slot) {
    if (!blob) return;
    if (blob.type && !blob.type.startsWith("image/")) return status("Это не картинка. Нужен скриншот, фото или файл PNG / JPG.", !0);
    let img;
    try {
      img = await loadBitmap(blob);
    } catch {
      return status("Не получилось открыть картинку. Подойдёт PNG или JPG.", !0);
    }
    const cv = toCanvas(img);
    img.close && img.close();
    if (slot === "ref") {
      (ref = { cv, w: cv.width, h: cv.height }), (S.refT = { dx: 0, dy: 0, k: 1 }), saveImg("ref", cv);
      S.view === "drw" && (S.view = "side");
      // референс есть — следующая картинка будет рисунком
      (S.slot = "drw"), status(drw ? "Референс заменён." : `Референс на месте. Теперь скопируй свой рисунок и нажми ${kPaste}.`);
      save(), ui(), fit(), draw();
    } else (S.slot = "drw"), save(), await setDrawing(cv, !0);
  }
  async function setDrawing(cv, persist, demo) {
    const d = (drw = { cv, w: cv.width, h: cv.height, strokes: [], demo: !!demo, userEll: [] });
    marking = null;
    if (!persist && !demo)
      try {
        d.userEll = JSON.parse(localStorage.getItem(KEY + ".ue") || "[]");
      } catch {}
    persist && saveUE(d);
    (res = null), (sel = null), (pending = !1), jobId++;
    persist && saveImg("drw", cv);
    status("Распознаю линии на рисунке…"), ui(), fit(), draw(), report();
    await new Promise((r) => setTimeout(r, 30)); // дать показаться «распознаю…»
    if (drw !== d) return; // пока ждали, рисунок убрали или заменили
    let v;
    try {
      const data = cv.getContext("2d", { willReadFrequently: !0 }).getImageData(0, 0, cv.width, cv.height);
      v = Vectorize.vectorize(data, { keepEdge: !0, maxEdges: 3000, skeleton: !0, ink: !0 });
    } catch (e) {
      return status("Не получилось распознать картинку: " + ((e && e.message) || e), !0);
    }
    if (v.error)
      return status(
        v.error === "busy"
          ? "На картинке слишком много тёмного — заливка, штриховка или фото. Нужен линейный рисунок: обрежь лишнее."
          : v.error === "small"
            ? "Картинка слишком маленькая."
            : "Не нашёл на картинке линий. Нужен рисунок тёмными линиями на светлом фоне (или светлыми на тёмном).",
        !0,
      );
    drw.strokes = v.strokes.map((pts) => ({ pts, hidden: !1 }));
    // скелет картинки — для поиска эллипсов (наброски колец распознавание режет на мелкие куски)
    drw.skel = v.skel;
    drw.ink = v.ink;
    drw.strokeWidth = v.strokeWidth;
    analyze();
  }
  function clearSlot(slot) {
    slot === "ref" ? (ref = null) : ((drw = null), (res = null), (sel = null), (marking = null), saveUE({ userEll: [] }), markUI(), jobId++);
    saveImg(slot, null), (S.slot = slot), save(), status(""), ui(), fit(), draw(), report();
  }

  // ---------- анализ в фоновом потоке (тот же код, что у проверки куба) ----------
  let wSrc = "";
  try {
    wSrc = $("worker-src").textContent || "";
  } catch {}
  let worker = null,
    noWorker = !1,
    local = null,
    lastJob = null;
  function getWorker() {
    if (worker || noWorker) return worker;
    try {
      if (typeof Worker === "undefined" || wSrc.length < 100) throw 0;
      worker = new Worker(URL.createObjectURL(new Blob([wSrc], { type: "text/javascript" })));
      worker.onmessage = (e) => onResult(e.data);
      worker.onerror = (ev) => {
        ev && ev.preventDefault && ev.preventDefault();
        try {
          worker.terminate();
        } catch {}
        (worker = null), (noWorker = !0), lastJob && lastJob.id === jobId && runLocal(lastJob);
      };
    } catch {
      (worker = null), (noWorker = !0);
    }
    return worker;
  }
  function runLocal(job) {
    setTimeout(() => {
      if (job.id !== jobId) return;
      try {
        if (!local) {
          const fake = { postMessage: (m) => fake.cb && fake.cb(m) };
          new Function("self", wSrc)(fake), (local = fake);
        }
        (local.cb = onResult), local.onmessage({ data: job });
      } catch (e) {
        console.error(e), status("Ошибка анализа", !0);
      }
    }, 0);
  }
  function analyze() {
    if (!drw || !drw.strokes.length) return;
    const job = { id: ++jobId, strokes: drw.strokes, opt: { whole: !0, w: drw.w, h: drw.h, skel: drw.skel, ink: drw.ink, userEll: drw.userEll, cubes: !!S.cubes, strict3: S.strict3 !== !1 } };
    (lastJob = job), (busy = !0), (pending = !0), status("Ищу точки схода и горизонт…"), report();
    const w = getWorker();
    w ? w.postMessage(job) : runLocal(job);
  }
  function onResult(m) {
    if (!m || m.id !== jobId) return;
    if (m.error) return console.error(m.error), (busy = pending = !1), status("Ошибка анализа", !0);
    (res = m.result), (pending = !!m.partial), (busy = !1);
    status(m.partial ? "Разбираю коробки по отдельности…" : `${res.lines.length} линий · ${Math.round(res.ms + (res.boxMs || 0))} мс`);
    userView || fit(), report(), markUI(), draw();
  }

  // ---------- вид ----------
  const cv = $("whCv"),
    ctx = cv.getContext("2d");
  let view = { s: 1, ox: 0, oy: 0 },
    userView = !1,
    W = 0,
    H = 0,
    dpr = 1,
    col = {};
  const css = (k) => getComputedStyle(document.documentElement).getPropertyValue(k).trim();
  const PAL = ["#2C68D6", "#BF3A8C", "#0E8FA8", "#7C5CD6", "#A86F12", "#5B7F1A", "#D9468F", "#1593B5", "#8A5A2B", "#4466AA"];
  const readColors = () =>
    (col = {
      paper: css("--paper"),
      desk: css("--desk"),
      ink: css("--ink"),
      muted: css("--muted"),
      faint: css("--faint"),
      line: css("--line"),
      horizon: css("--horizon"),
      answer: css("--answer"),
      bad: css("--bad"),
      warn: css("--warn"),
    });
  const vpColor = (k) => {
    const P = res && res.vps[k];
    if (!P) return col.faint;
    if (P.kind === "vert" || P.kind === "vert2") return "#4B5D7A";
    let n = 0;
    for (let i = 0; i < k; i++) res.vps[i].kind !== "vert" && res.vps[i].kind !== "vert2" && n++;
    return PAL[n % PAL.length];
  };
  const showRef = () => ref && S.view !== "drw";
  // где лежит референс (в координатах рисунка)
  function refRect() {
    if (!ref) return null;
    if (!drw) return { x: 0, y: 0, w: ref.w, h: ref.h };
    if (S.view === "side") {
      const k = drw.h / ref.h,
        gap = 0.04 * Math.max(drw.w, drw.h);
      return { x: -gap - ref.w * k, y: 0, w: ref.w * k, h: drw.h };
    }
    const k0 = Math.min(drw.w / ref.w, drw.h / ref.h) * S.refT.k,
      w = ref.w * k0,
      h = ref.h * k0;
    return { x: drw.w / 2 - w / 2 + S.refT.dx, y: drw.h / 2 - h / 2 + S.refT.dy, w, h };
  }
  function resize() {
    const r = cv.getBoundingClientRect();
    dpr = window.devicePixelRatio || 1;
    if (!r.width || !r.height) return !1;
    (W = r.width), (H = r.height), (cv.width = Math.round(W * dpr)), (cv.height = Math.round(H * dpr));
    return !0;
  }
  function fit(withVP) {
    if (!W) return;
    let x0 = 1 / 0,
      y0 = 1 / 0,
      x1 = -1 / 0,
      y1 = -1 / 0;
    const add = (p) => ((x0 = Math.min(x0, p[0])), (x1 = Math.max(x1, p[0])), (y0 = Math.min(y0, p[1])), (y1 = Math.max(y1, p[1])));
    drw && (add([0, 0]), add([drw.w, drw.h]));
    const rr = showRef() && refRect();
    rr && (add([rr.x, rr.y]), add([rr.x + rr.w, rr.y + rr.h]));
    if (!isFinite(x0)) return;
    if (res && drw) {
      const d = res.size || drw.w;
      if (withVP) for (const P of res.vps) P.pt && Math.hypot(P.pt[0] - res.center[0], P.pt[1] - res.center[1]) < 25 * d && add(P.pt);
      // горизонт — в кадр, если он недалеко
      if (res.horizon && S.show.hor) {
        const hp = res.horizon.p;
        Math.abs(hp[1] - (y0 + y1) / 2) < 1.2 * (y1 - y0) && add([hp[0], hp[1]]);
      }
    }
    const pad = 28,
      s = Math.min((W - 2 * pad) / Math.max(1, x1 - x0), (H - 2 * pad) / Math.max(1, y1 - y0));
    (view = { s, ox: W / 2 - (s * (x0 + x1)) / 2, oy: H / 2 - (s * (y0 + y1)) / 2 }), (userView = !1);
  }
  const inSel = (l) => !sel || (sel.lines && sel.lines.has(l.id)) || (sel.vps && sel.vps.has(l.vp));

  function draw() {
    if (!W) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    (ctx.fillStyle = col.desk), ctx.fillRect(0, 0, W, H);
    ctx.setTransform(dpr * view.s, 0, 0, dpr * view.s, dpr * view.ox, dpr * view.oy);
    const px = (n) => n / view.s,
      seg = (a, b, color, w, dash, alpha = 1) => {
        ctx.beginPath(), ctx.moveTo(a[0], a[1]), ctx.lineTo(b[0], b[1]);
        (ctx.strokeStyle = color), (ctx.lineWidth = px(w)), ctx.setLineDash(dash ? dash.map(px) : []), (ctx.globalAlpha = alpha), ctx.stroke();
        (ctx.globalAlpha = 1), ctx.setLineDash([]);
      };
    (ctx.lineCap = "round"), (ctx.lineJoin = "round");
    // картинки: референс, поверх — рисунок (умножение: белая бумага рисунка пропускает референс)
    const rr = showRef() && refRect(),
      over = rr && drw && S.view === "over";
    if (rr) {
      (ctx.globalAlpha = over ? S.alpha : 1), ctx.drawImage(ref.cv, rr.x, rr.y, rr.w, rr.h), (ctx.globalAlpha = 1);
      over || ((ctx.strokeStyle = col.line), (ctx.lineWidth = px(1)), ctx.strokeRect(rr.x, rr.y, rr.w, rr.h));
      if (!over && drw) {
        (ctx.fillStyle = col.muted), (ctx.font = `600 ${px(12)}px system-ui, sans-serif`), ctx.fillText("референс", rr.x, rr.y - px(6));
        ctx.fillText("мой рисунок", 0, -px(6));
      }
    }
    if (drw) {
      const dim = res && S.show.lines;
      over && (ctx.globalCompositeOperation = "multiply");
      (ctx.globalAlpha = dim ? 0.45 : 1), ctx.drawImage(drw.cv, 0, 0), (ctx.globalAlpha = 1);
      ctx.globalCompositeOperation = "source-over";
      over || ((ctx.strokeStyle = col.line), (ctx.lineWidth = px(1)), ctx.strokeRect(0, 0, drw.w, drw.h));
    }
    // эллипс, который сейчас отмечают: точки и ломаная
    if (marking && marking.length) {
      ctx.beginPath(), marking.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])));
      (ctx.strokeStyle = col.answer), (ctx.lineWidth = px(1.5)), ctx.setLineDash([4, 3].map(px)), ctx.stroke(), ctx.setLineDash([]);
      for (const p of marking) ctx.beginPath(), ctx.arc(p[0], p[1], px(4), 0, 7), (ctx.fillStyle = col.answer), ctx.fill();
    }
    if (!res || !drw) return;
    // рядом с референсом разметка рисунка на референс не заходит
    ctx.save();
    if (rr && !over) {
      ctx.beginPath(), ctx.rect(-1e7, -1e7, 2e7, 2e7), ctx.rect(rr.x - px(4), rr.y - px(4), rr.w + px(8), rr.h + px(8));
      ctx.clip("evenodd");
    }
    drawMarks(px, seg);
    ctx.restore();
  }
  function drawMarks(px, seg) {
    const L0 = -view.ox / view.s,
      L1 = (W - view.ox) / view.s,
      T0 = -view.oy / view.s,
      T1 = (H - view.oy) / view.s,
      big = 4 * Math.hypot(L1 - L0, T1 - T0) + 4 * res.size;
    // горизонт
    if (res.horizon && S.show.hor) {
      const { p, dir } = res.horizon;
      seg([p[0] - dir[0] * big, p[1] - dir[1] * big], [p[0] + dir[0] * big, p[1] + dir[1] * big], col.horizon, 1.6, null, 0.9);
      // подпись — у правого края (слева сверху плашка с итогом)
      const t = (L1 - px(180) - p[0]) / (dir[0] || 1e-9),
        q = [p[0] + dir[0] * t, p[1] + dir[1] * t];
      (ctx.fillStyle = col.horizon), (ctx.font = `600 ${px(12)}px system-ui, sans-serif`), ctx.fillText("горизонт — уровень глаз", q[0], q[1] + px(16));
    }
    // лучи к точкам схода — от ближнего к точке конца линии
    if (S.show.vp)
      for (const l of res.lines) {
        if (l.vp < 0 || (l.state !== "ok" && l.state !== "err" && l.state !== "warn") || !inSel(l)) continue;
        const P = res.vps[l.vp];
        let a, b;
        if (P.pt) {
          const da = Math.hypot(l.a[0] - P.pt[0], l.a[1] - P.pt[1]),
            db = Math.hypot(l.b[0] - P.pt[0], l.b[1] - P.pt[1]);
          (a = da < db ? l.a : l.b), (b = P.pt);
        } else {
          const s = (l.b[0] - l.a[0]) * P.dir[0] + (l.b[1] - l.a[1]) * P.dir[1] > 0;
          (a = s ? l.b : l.a), (b = [a[0] + P.dir[0] * (s ? big : -big), a[1] + P.dir[1] * (s ? big : -big)]);
        }
        seg(a, b, l.state === "ok" ? vpColor(l.vp) : l.state === "err" ? col.bad : col.warn, 1, [6, 5], sel ? 0.8 : 0.45);
      }
    // линии рисунка
    if (S.show.lines)
      for (const l of res.lines) {
        const on = inSel(l);
        // короткие линии — тонко: в цвет точки схода, если в неё идут, иначе бледно
        if (l.state === "short") {
          seg(l.a, l.b, l.vp >= 0 ? vpColor(l.vp) : col.faint, 1.4, null, on ? 0.75 : 0.15);
          continue;
        }
        const
          c = l.state === "err" ? col.bad : l.state === "warn" ? col.warn : l.state === "ok" ? vpColor(l.vp) : col.faint;
        seg(l.a, l.b, c, l.state === "err" ? 3.4 : l.state === "warn" ? 3 : 2.4, null, on ? 1 : 0.18);
      }
    // эллипсы — основания цилиндров
    if (S.show.lines)
      for (const e of res.ellipses || []) {
        const on = !sel || (sel.ells && sel.ells.has(e.i)) || (sel.vps && sel.vps.has(e.vp)),
          c = e.state === "err" ? col.bad : e.state === "ok" ? vpColor(e.vp) : col.muted;
        ctx.beginPath(), ctx.ellipse(e.c[0], e.c[1], e.a, e.b, e.ang, 0, 2 * Math.PI);
        (ctx.strokeStyle = c), (ctx.lineWidth = px(e.state === "err" ? 3 : 2.2)), ctx.setLineDash(e.state === "ok" || e.state === "err" ? [] : [5, 4].map(px));
        (ctx.globalAlpha = on ? 1 : 0.2), ctx.stroke(), ctx.setLineDash([]), (ctx.globalAlpha = 1);
        // короткая ось — к точке схода оси цилиндра
        if (S.show.vp && e.vp >= 0 && on) {
          const P = res.vps[e.vp],
            m = [-Math.sin(e.ang), Math.cos(e.ang)];
          seg([e.c[0] - m[0] * e.b * 1.4, e.c[1] - m[1] * e.b * 1.4], [e.c[0] + m[0] * e.b * 1.4, e.c[1] + m[1] * e.b * 1.4], c, 1.4, [3, 3]);
          P.pt ? seg(e.c, P.pt, c, 1, [6, 5], 0.45) : seg(e.c, [e.c[0] + P.dir[0] * big, e.c[1] + P.dir[1] * big], c, 1, [6, 5], 0.45);
        }
        if (e.user && on) (ctx.fillStyle = c), (ctx.font = `700 ${px(12)}px system-ui, sans-serif`), ctx.fillText(`эллипс ${e.user}`, e.c[0] + e.a * 0.2, e.c[1] - e.b - px(6));
        if (S.show.fix && e.state === "err" && on) {
          ctx.beginPath(), ctx.ellipse(e.c[0], e.c[1], e.a, e.b, e.fixAng, 0, 2 * Math.PI);
          (ctx.strokeStyle = col.answer), (ctx.lineWidth = px(2.2)), ctx.setLineDash([7, 5].map(px)), ctx.stroke(), ctx.setLineDash([]);
        }
      }
    // как надо: от угла в точку схода
    if (S.show.fix)
      for (const l of res.lines) {
        if (!l.fix || !inSel(l)) continue;
        seg(l.fix.p, l.fix.q, col.answer, 2.2, [7, 5]);
        ctx.beginPath(), ctx.arc(l.fix.p[0], l.fix.p[1], px(3.5), 0, 7), (ctx.fillStyle = col.answer), ctx.fill();
      }
    // коробки по отдельности
    if (S.show.boxes && res.boxes)
      res.boxes.forEach((b, i) => {
        const on = !sel || sel.box === i,
          c = b.score >= 85 ? col.answer : b.score >= 65 ? col.horizon : col.bad;
        for (const [p, q] of b.segs) seg(p, q, c, 4, null, on ? 0.35 : 0.08);
        // как надо: подогнанная правильная коробка — у выбранной коробки (или у всех, если ни одна не выбрана)
        if (S.show.fix && b.fixP && b.score < 85 && (sel ? sel.box === i : !0))
          for (let m = 0; m < 8; m++) for (const f of [1, 2, 4]) m & f || seg(b.fixP[m], b.fixP[m | f], col.answer, 2, [7, 5], on ? 0.95 : 0.3);
        const x = Math.min(...b.segs.flatMap((s) => [s[0][0], s[1][0]])),
          y = Math.min(...b.segs.flatMap((s) => [s[0][1], s[1][1]]));
        (ctx.globalAlpha = on ? 1 : 0.3), (ctx.fillStyle = c), (ctx.font = `700 ${px(13)}px ui-monospace, monospace`);
        ctx.fillText(`${i + 1}: ${b.score ?? "—"}`, x, y - px(6)), (ctx.globalAlpha = 1);
      });
    // открытые концы рёбер: к ним не подходит ни одна линия (угол не замкнут)
    for (const o of res.openEnds || []) {
      const on = !sel || (sel.lines && sel.lines.has(o.line));
      if (!on) continue;
      ctx.beginPath(), ctx.arc(o.p[0], o.p[1], Math.max(px(7), o.r * 0.6), 0, 7);
      (ctx.strokeStyle = col.bad), (ctx.lineWidth = px(2)), ctx.stroke();
    }
    // коробки целиком: рамка и пропорции рёбер в пространстве
    (res.boxFits || []).forEach((b) => {
      if (!b.state) return;
      const on = !sel || (sel.box3 !== undefined ? sel.box3 === b.i : !sel.lines || b.lines.some((i) => sel.lines.has(i))),
        c = b.state === "err" ? col.bad : b.state === "warn" ? col.warn : col.answer,
        [lo, hi] = b.bbox,
        m = px(8);
      (ctx.globalAlpha = on ? 0.9 : 0.25), (ctx.strokeStyle = c), (ctx.lineWidth = px(1.4)), ctx.setLineDash([6, 4].map(px));
      ctx.strokeRect(lo[0] - m, lo[1] - m, hi[0] - lo[0] + 2 * m, hi[1] - lo[1] + 2 * m), ctx.setLineDash([]);
      // как надо: куб с равными рёбрами при той же камере
      if (S.show.fix && b.fix && b.state !== "ok" && on) for (const [m, n] of b.fix.E) seg(b.fix.P[m], b.fix.P[n], col.answer, 2, [7, 5], 0.95);
      const t = b.ratio ? b.ratio.slice().sort((x, y) => x - y).map((x) => x.toFixed(1).replace(".", ",")).join(" : ") : "камеры нет";
      (ctx.fillStyle = c), (ctx.font = `700 ${px(12)}px system-ui, sans-serif`), ctx.fillText(t, lo[0] - m, lo[1] - m - px(5)), (ctx.globalAlpha = 1);
    });
    // точки схода
    res.vps.forEach((P, k) => {
      if (!P.pt || (sel && sel.vps && !sel.vps.has(k) && !(sel.lines && P.ids.some((i) => sel.lines.has(i))))) return;
      const c = vpColor(k),
        off = P.kind === "off";
      ctx.beginPath(), ctx.arc(P.pt[0], P.pt[1], px(6), 0, 7), (ctx.fillStyle = col.paper), ctx.fill();
      (ctx.lineWidth = px(off ? 3 : 2.2)), (ctx.strokeStyle = off ? col.bad : c), ctx.stroke();
      ctx.beginPath(), ctx.arc(P.pt[0], P.pt[1], px(2.4), 0, 7), (ctx.fillStyle = c), ctx.fill();
      (ctx.fillStyle = off ? col.bad : c), (ctx.font = `700 ${px(12)}px system-ui, sans-serif`), ctx.fillText(`ТС ${k + 1}`, P.pt[0] + px(9), P.pt[1] - px(8));
    });
  }

  // ---------- отчёт ----------
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const plural = (n, a, b, c) => (n % 10 === 1 && n % 100 !== 11 ? a : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? b : c);
  function vpText(P) {
    const n = `${P.n} ${plural(P.n, "линия", "линии", "линий")}`;
    if (P.kind === "vert") return P.pt ? `вертикали · третья точка ${P.pt[1] > res.center[1] ? "внизу" : "вверху"} · ${n}` : `вертикали · параллельны · ${n}`;
    if (P.kind === "vert2") return `почти вертикали · ${n}`;
    if (P.kind === "front") return `параллельны горизонту · ${n}`;
    if (P.kind === "incl") return P.pt ? `наклонное направление · ${n}` : `наклонные, параллельны · ${n}`;
    if (P.kind === "off") return `${P.off < 0 ? "выше" : "ниже"} горизонта · ${n}`;
    // недостающая точка: рёбра этого направления друг с другом не сходятся — точка там, куда идёт больше всего из них
    if (P.implied) return `на горизонте · рёбра этого направления не сходятся в одну точку — взята та, куда идёт больше всего из них · ${n}`;
    return `на горизонте${P.pair ? " · по двум линиям" : ""} · ${n}`;
  }
  function report() {
    const sum = $("whSum");
    $("whIssuesCard").hidden = $("whVpCard").hidden = $("whBoxCard").hidden = !0;
    if (!drw) {
      sum.innerHTML = ref
        ? `<h2>Мой рисунок</h2><p>Референс вставлен. Теперь скопируй свой рисунок и нажми <kbd>${kPaste}</kbd> — или перетащи файл на лист.</p>`
        : `<h2>Рисунок целиком</h2><p>Вставь референс (<kbd>${kPaste}</kbd>), потом свой рисунок. Референс можно пропустить.</p>`;
      return;
    }
    if (!res) {
      sum.innerHTML = `<h2>Мой рисунок</h2><p>${esc(msg || "Распознаю линии…")}</p>`;
      return;
    }
    if (res.error || !res.vps.length) {
      sum.innerHTML = `<h2>Мой рисунок</h2><p>Не нашёл точек схода: нужно хотя бы три прямые линии одного направления. Линий распознано: ${res.lines.length}.</p><p class="small">Лучше всего читаются тёмные тонкие линии на светлом фоне без штриховки и текста.</p>`;
      return;
    }
    const st = res.stats,
      sc = res.score,
      nErr = res.issues.filter((i) => i.sev >= 2).length,
      grade = !nErr ? (sc >= 92 ? "Перспектива верная" : "Почти всё верно") : sc >= 80 ? (st.err + nErr - (st.err ? 1 : 0) === 1 ? "Одна ошибка" : "Почти всё верно") : sc >= 60 ? "Есть ошибки" : "Много ошибок",
      hor = res.horizon,
      vert = res.vps.find((P) => P.kind === "vert"),
      persp = vert && vert.pt ? `трёхточечная: вертикали сходятся ${vert.pt[1] > res.center[1] ? "вниз (смотрим сверху)" : "вверх (смотрим снизу)"}` : vert ? "вертикали параллельны" : "вертикалей не нашёл",
      horTxt = !hor ? "" : (() => {
        const ys = [0, drw.h],
          y = hor.p[1];
        return y < ys[0] ? "горизонт выше рисунка — смотрим сверху" : y > ys[1] ? "горизонт ниже рисунка — смотрим снизу" : "горизонт проходит через рисунок";
      })();
    sum.innerHTML = `<h2>Итог</h2>
      <div class="whscore"><b>${sc}</b><span>${grade}</span></div>
      <ul class="whstats">
        <li><i style="background:${PAL[0]}"></i>сходятся в точки схода: ${st.ok} ${plural(st.ok, "линия", "линии", "линий")}</li>
        ${st.err ? `<li><i style="background:${col.bad}"></i>мимо точки схода: ${st.err}</li>` : ""}
        ${st.warn ? `<li><i style="background:${col.warn}"></i>чуть мимо: ${st.warn}</li>` : ""}
        ${st.free ? `<li><i style="background:${col.faint}"></i>не с чем сравнить: ${st.free}</li>` : ""}
        <li>${esc(persp)}${horTxt ? " · " + esc(horTxt) : ""}</li>
        ${st.ell ? `<li><i style="background:${col.muted};border-radius:50%"></i>эллипсы (основания цилиндров): ${st.ell}${st.ellErr ? `, повёрнуты неверно: ${st.ellErr}` : st.ellOk ? `, верно повёрнуты: ${st.ellOk}` : ""}</li>` : ""}
        ${st.short ? `<li>коротких штрихов (тонко): ${st.short}</li>` : ""}
        ${(res.ellipses || []).some((e) => e.user) ? `<li>отмечено эллипсов вручную: ${res.ellipses.filter((e) => e.user).length}</li>` : ""}
        ${res.curves ? `<li>другие кривые (дуги, скобы) не проверяю: ${res.curves}</li>` : ""}
        ${(res.boxFits || []).filter((b) => b.ratio).length ? `<li>${S.cubes ? "кубы" : "коробки"}, рёбра в пространстве: ${res.boxFits.filter((b) => b.ratio).map((b) => b.ratio.slice().sort((x, y) => x - y).map((x) => x.toFixed(1).replace(".", ",")).join(" : ")).join("; ")}</li>` : ""}
      </ul>${drw.demo ? `<p class="small">Это пример: в нём одно ребро нарочно идёт мимо точки схода.</p>` : ""}`;
    const iss = res.issues.map((i, k) => [i, k]).filter(([i]) => i.kind !== "prop");
    $("whIssuesCard").hidden = !1;
    $("whIssues").innerHTML = iss.length
      ? iss
          .map(
            ([i, k]) =>
              `<li class="issue" data-k="${k}" data-sev="${i.sev}"${i.lines || i.vps || i.ells ? " data-lines" : ""}><h3><span class="sevtag">${i.sev >= 2 ? "ошибка" : "заметка"}</span>${esc(i.title)}</h3><p>${esc(i.text || "")}</p></li>`,
          )
          .join("")
      : `<li class="issue" data-sev="0"><h3>Всё сходится</h3><p>Все проверяемые линии идут в свои точки схода, точки схода — на одном горизонте.</p></li>`;
    $("whVpCard").hidden = !1;
    $("whVps").innerHTML = res.vps
      .map((P, k) => `<li data-k="${k}"><span class="sw" style="background:${P.kind === "off" ? col.bad : vpColor(k)}"></span><span class="nm">ТС ${k + 1}<small>${esc(vpText(P))}</small></span></li>`)
      .join("");
    $("whBoxCard").hidden = !1;
    $("whBoxes").innerHTML = pending
      ? `<li class="issue" data-sev="0"><h3>Считаю…</h3><p>Каждая коробка разбирается отдельно, это несколько секунд.</p></li>`
      : res.boxSkipped
        ? `<li class="issue" data-sev="0"><h3>Слишком много линий</h3><p>Коробки по отдельности разбираю, когда линий не больше 70.</p></li>`
        : res.boxes.length
          ? res.boxes
              .map(
                (b, i) =>
                  `<li class="issue${sel && sel.box === i ? " on" : ""}" data-box="${i}" data-sev="${b.score >= 85 ? 0 : b.score >= 65 ? 1 : 2}"><h3>Коробка ${i + 1} — ${b.score ?? "—"} · ${esc(b.grade)}</h3><p>${b.issues.length ? b.issues.map((x) => esc(x.title)).join(" · ") : "замечаний нет"}</p></li>`,
              )
              .join("")
          : `<li class="issue" data-sev="0"><h3>Коробок не узнал</h3><p>Коробка узнаётся, когда у неё видно три грани (или две и рёбра вглубь).</p></li>`;
    badge();
  }
  function badge() {
    const b = $("whBadge");
    if (!res || !drw || res.error) return void (b.hidden = !0);
    const e = res.stats.err + res.issues.filter((i) => i.sev >= 2 && i.kind !== "miss").length;
    b.hidden = !1;
    b.innerHTML = `Точек схода: <b>${res.vps.length}</b> · ${e ? `ошибок: <b>${e}</b>` : "<b>ошибок нет</b>"}${sel ? " · <b>Esc</b> — показать всё" : ""}`;
  }
  function status(t, err) {
    (msg = t), ($("whStatus").textContent = t), $("whStatus").classList.toggle("bad", !!err);
    err && ((busy = pending = !1), report());
  }
  function ui() {
    $("whSlotRef").setAttribute("aria-pressed", S.slot === "ref");
    $("whSlotDrw").setAttribute("aria-pressed", S.slot === "drw");
    $("whClrRef").hidden = !ref;
    $("whClrDrw").hidden = !drw;
    document.querySelectorAll("#wholeTab [data-wv]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.wv === S.view));
    $("whAlpha").hidden = $("whAlign").hidden = !(ref && drw && S.view === "over");
    $("whAlpha").value = S.alpha;
    $("whCubes").setAttribute("aria-pressed", !!S.cubes);
    $("whStrict").setAttribute("aria-pressed", S.strict3 !== !1);
    $("whEmpty").hidden = !!(ref || drw);
    for (const [id, k] of [["whLVp", "vp"], ["whLHor", "hor"], ["whLLines", "lines"], ["whLFix", "fix"], ["whLBoxes", "boxes"]]) $(id).setAttribute("aria-pressed", !!S.show[k]);
    badge();
  }
  const setSel = (s) => ((sel = s), badge(), draw(), document.querySelectorAll("#whIssues .issue, #whBoxes .issue").forEach((li) => li.classList.toggle("on", !!s && ((s.issue !== undefined && +li.dataset.k === s.issue && li.closest("#whIssues")) || (s.box !== undefined && li.dataset.box !== undefined && +li.dataset.box === s.box)))));

  // ---------- управление ----------
  $("whIssues").addEventListener("click", (e) => {
    const li = e.target.closest(".issue[data-k]");
    if (!li || !res) return;
    const i = res.issues[+li.dataset.k];
    if (!i || (!i.lines && !i.vps && !i.ells)) return;
    sel && sel.issue === +li.dataset.k ? setSel(null) : setSel({ issue: +li.dataset.k, lines: new Set(i.lines || []), vps: new Set(i.vps || []), ells: new Set(i.ells || []) });
  });
  $("whVps").addEventListener("mouseover", (e) => {
    const li = e.target.closest("li[data-k]");
    li && res && setSel({ vps: new Set([+li.dataset.k]) });
  });
  $("whVps").addEventListener("mouseleave", () => sel && sel.vps && !sel.lines && setSel(null));
  $("whBoxes").addEventListener("click", (e) => {
    const li = e.target.closest(".issue[data-box]");
    if (!li || !res) return;
    const i = +li.dataset.box;
    sel && sel.box === i ? setSel(null) : ((S.show.boxes = !0), ui(), setSel({ box: i, lines: new Set() }));
  });
  $("whSlotRef").onclick = () => ((S.slot = "ref"), save(), ui(), status(`Следующая картинка (${kPaste}) станет референсом.`));
  $("whSlotDrw").onclick = () => ((S.slot = "drw"), save(), ui(), status(`Следующая картинка (${kPaste}) станет твоим рисунком.`));
  $("whClrRef").onclick = () => clearSlot("ref");
  $("whClrDrw").onclick = () => clearSlot("drw");
  $("whSkip").onclick = () => ((S.slot = "drw"), save(), ui(), status(`Скопируй свой рисунок и нажми ${kPaste}.`));
  $("whDemo").onclick = () => demo();
  $("whFile").addEventListener("change", (e) => {
    const f = e.target.files && e.target.files[0];
    f && putImage(f), (e.target.value = "");
  });
  $("whPaste").onclick = async () => {
    try {
      const items = await navigator.clipboard.read();
      for (const it of items) {
        const t = it.types.find((x) => x.startsWith("image/"));
        if (t) return void putImage(await it.getType(t));
      }
      status(`В буфере обмена нет картинки. Сними рисунок в буфер (${isMac ? "⌃⇧⌘4" : "PrtSc"}) и нажми ${kPaste}.`);
    } catch {
      status(`Нажми ${kPaste}: по кнопке браузер не даёт прочитать буфер обмена.`);
    }
  };
  document.querySelectorAll("#wholeTab [data-wv]").forEach((b) => (b.onclick = () => ((S.view = b.dataset.wv), save(), ui(), fit(), draw())));
  $("whAlpha").oninput = (e) => ((S.alpha = +e.target.value), save(), draw());
  $("whAlign").onclick = () => ((S.refT = { dx: 0, dy: 0, k: 1 }), save(), draw());
  // отметка эллипса вручную
  const markUI = () => {
    $("whMark").setAttribute("aria-pressed", !!marking);
    $("whMarkDone").hidden = !(marking && marking.length >= 5);
    $("whMarkClr").hidden = !(drw && drw.userEll && drw.userEll.length);
    cv.classList.toggle("mark", !!marking);
  };
  const markStart = () => {
    if (!drw) return status("Сначала вставь свой рисунок.");
    marking = marking ? null : [];
    markUI(), draw();
    marking && status("Щёлкни 5 и больше точек по контуру эллипса, потом Enter или «Готово». Esc — отмена.");
  };
  const markDone = () => {
    if (!marking || marking.length < 5) return status("Нужно хотя бы 5 точек по контуру эллипса.");
    drw.userEll.push(marking.map((p) => [Math.round(p[0] * 10) / 10, Math.round(p[1] * 10) / 10])), (marking = null), saveUE(drw), markUI(), analyze();
  };
  $("whCubes").onclick = () => ((S.cubes = !S.cubes), save(), ui(), analyze());
  $("whStrict").onclick = () => ((S.strict3 = S.strict3 === !1), save(), ui(), analyze());
  $("whMark").onclick = markStart;
  $("whMarkDone").onclick = markDone;
  $("whMarkClr").onclick = () => drw && ((drw.userEll = []), saveUE(drw), markUI(), analyze());
  const toggle = (k) => ((S.show[k] = !S.show[k]), save(), ui(), draw());
  $("whLVp").onclick = () => toggle("vp");
  $("whLHor").onclick = () => toggle("hor");
  $("whLLines").onclick = () => toggle("lines");
  $("whLFix").onclick = () => toggle("fix");
  $("whLBoxes").onclick = () => toggle("boxes");
  $("whFit").onclick = () => (fit(!1), draw());
  $("whFitVP").onclick = () => (fit(!0), draw());
  const active = () => document.body.dataset.tab === "whole";

  document.addEventListener("paste", (e) => {
    if (!active()) return;
    const items = [...((e.clipboardData && e.clipboardData.items) || [])],
      it = items.find((i) => i.kind === "file" && i.type.startsWith("image/"));
    if (!it) return void (items.length && e.target.tagName !== "INPUT" && status(`В буфере обмена текст, а не картинка. Сними рисунок в буфер и нажми ${kPaste}.`));
    e.preventDefault(), putImage(it.getAsFile());
  });
  {
    let depth = 0;
    const st = $("whStage"),
      hasFile = (e) => e.dataTransfer && [...(e.dataTransfer.types || [])].includes("Files");
    st.addEventListener("dragenter", (e) => hasFile(e) && (e.preventDefault(), depth++, ($("whDrop").hidden = !1)));
    st.addEventListener("dragover", (e) => hasFile(e) && (e.preventDefault(), (e.dataTransfer.dropEffect = "copy")));
    st.addEventListener("dragleave", () => --depth <= 0 && ((depth = 0), ($("whDrop").hidden = !0)));
    st.addEventListener("drop", (e) => {
      if (!hasFile(e)) return;
      e.preventDefault(), (depth = 0), ($("whDrop").hidden = !0);
      const f = [...e.dataTransfer.files].find((f) => f.type.startsWith("image/")) || e.dataTransfer.files[0];
      putImage(f);
    });
  }
  // мышь: сдвиг листа; Shift — сдвиг референса в режиме «поверх»; щелчок по линии — её направление
  let drag = null;
  const toPage = (e) => {
    const r = cv.getBoundingClientRect();
    return [(e.clientX - r.left - view.ox) / view.s, (e.clientY - r.top - view.oy) / view.s];
  };
  const pickLine = (p) => {
    if (!res) return null;
    let best = null,
      bd = 9 / view.s;
    for (const l of res.lines) {
      if (l.state === "short") continue;
      const v = [l.b[0] - l.a[0], l.b[1] - l.a[1]],
        t = Math.max(0, Math.min(1, ((p[0] - l.a[0]) * v[0] + (p[1] - l.a[1]) * v[1]) / (v[0] * v[0] + v[1] * v[1] || 1))),
        d = Math.hypot(p[0] - l.a[0] - t * v[0], p[1] - l.a[1] - t * v[1]);
      d < bd && ((bd = d), (best = l));
    }
    return best;
  };
  cv.addEventListener("pointerdown", (e) => {
    cv.setPointerCapture(e.pointerId);
    const moveRef = e.shiftKey && ref && drw && S.view === "over";
    drag = { x: e.clientX, y: e.clientY, ox: view.ox, oy: view.oy, moved: !1, moveRef, dx: S.refT.dx, dy: S.refT.dy };
    cv.classList.toggle(moveRef ? "moveref" : "drag", !0);
  });
  cv.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const dx = e.clientX - drag.x,
      dy = e.clientY - drag.y;
    Math.hypot(dx, dy) > 4 && (drag.moved = !0);
    if (!drag.moved) return;
    drag.moveRef ? ((S.refT.dx = drag.dx + dx / view.s), (S.refT.dy = drag.dy + dy / view.s)) : ((view.ox = drag.ox + dx), (view.oy = drag.oy + dy), (userView = !0));
    draw();
  });
  const end = (e) => {
    if (drag && !drag.moved && marking) {
      marking.push(toPage(e)), markUI(), draw();
      marking.length >= 5 && status(`Точек: ${marking.length}. Enter или «Готово» — подогнать эллипс; можно добавить ещё.`);
      drag = null;
      return;
    }
    if (drag && !drag.moved && res) {
      const l = pickLine(toPage(e));
      l ? setSel({ lines: new Set([l.id]), vps: new Set(l.vp >= 0 ? [l.vp] : []) }) : sel && setSel(null);
    }
    drag && drag.moveRef && save();
    (drag = null), cv.classList.remove("drag", "moveref");
  };
  cv.addEventListener("pointerup", end);
  cv.addEventListener("pointercancel", () => ((drag = null), cv.classList.remove("drag", "moveref")));
  cv.addEventListener("contextmenu", (e) => e.preventDefault());
  cv.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      const k = Math.exp(-e.deltaY * (e.deltaMode ? 0.05 : 0.0015));
      if (e.shiftKey && ref && drw && S.view === "over") return (S.refT.k = Math.min(8, Math.max(0.1, S.refT.k * k))), save(), draw();
      const r = cv.getBoundingClientRect(),
        mx = e.clientX - r.left,
        my = e.clientY - r.top,
        s = Math.min(60, Math.max(0.01, view.s * k));
      (view = { s, ox: mx - ((mx - view.ox) * s) / view.s, oy: my - ((my - view.oy) * s) / view.s }), (userView = !0), draw();
    },
    { passive: !1 },
  );
  window.addEventListener("keydown", (e) => {
    if (!active() || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.target.tagName === "INPUT" && e.target.type !== "range") return;
    const k = e.key.toLowerCase();
    if (k === "f" || k === "а") $("whFit").click();
    else if (k === "v" || k === "м") $("whFitVP").click();
    else if (k === "t" || k === "е") toggle("vp");
    else if (k === "h" || k === "р") toggle("hor");
    else if (k === "l" || k === "д") toggle("lines");
    else if (k === "b" || k === "и") toggle("boxes");
    else if (k === " ") toggle("fix");
    else if (k === "e" || k === "у") markStart();
    else if (k === "enter" && marking) markDone();
    else if (k === "escape") marking ? ((marking = null), markUI(), draw(), status("")) : setSel(null);
    else return;
    e.preventDefault();
  });

  // ---------- пример: три коробки с общим горизонтом, одно ребро нарочно мимо точки схода ----------
  const DEMO = [[310,772,336,817],[313,773,315,535],[333,814,337,561],[336,818,635,754],[310,535,334,560],[311,538,593,505],[334,558,635,525],[634,752,633,526],[592,507,633,522],[939,703,988,808],[938,703,941,496],[987,809,985,559],[987,813,1248,803],[942,497,986,555],[941,497,1152,494],[988,553,1250,553],[1250,803,1250,550],[1154,494,1250,554],[668,879,667,679],[669,875,845,898],[768,592,666,679],[767,595,911,605],[670,676,842,694],[912,768,843,903],[909,768,910,603],[845,901,819,695],[914,603,844,695]];
  function demo() {
    const c = document.createElement("canvas");
    (c.width = 1600), (c.height = 1000);
    const g = c.getContext("2d");
    (g.fillStyle = "#fff"), g.fillRect(0, 0, c.width, c.height), (g.strokeStyle = "#222"), (g.lineWidth = 2.6), (g.lineCap = "round");
    for (const [x0, y0, x1, y1] of DEMO) g.beginPath(), g.moveTo(x0, y0), g.lineTo(x1, y1), g.stroke();
    // поля вокруг рисунка
    const k = document.createElement("canvas");
    (k.width = 1100), (k.height = 549);
    const gk = k.getContext("2d");
    (gk.fillStyle = "#fff"), gk.fillRect(0, 0, k.width, k.height), gk.drawImage(c, -230, -424);
    status("Пример: три коробки."), setDrawing(k, !1, !0);
  }

  // ---------- запуск ----------
  const recolor = () => (readColors(), report(), draw());
  matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", recolor);
  new MutationObserver(recolor).observe(document.documentElement, { attributes: !0, attributeFilter: ["data-theme"] });
  new ResizeObserver(() => {
    if (!active()) return;
    resize() && (userView || fit(), draw());
  }).observe($("whStage"));
  window.addEventListener("perspective-tab", (e) => e.detail === "whole" && requestAnimationFrame(() => (readColors(), resize() && (userView || fit(), draw()))));
  readColors();
  const restore = (slot) =>
    new Promise((ok) => {
      let url = null;
      try {
        url = localStorage.getItem(KEY + "." + slot);
      } catch {}
      if (!url) return ok(null);
      const i = new Image();
      (i.onload = () => ok(toCanvas(i))), (i.onerror = () => ok(null)), (i.src = url);
    });
  (async () => {
    const r = await restore("ref"),
      d = await restore("drw");
    r && (ref = { cv: r, w: r.width, h: r.height });
    ui(), report();
    d ? await setDrawing(d, !1) : (resize(), fit(), draw());
  })();
  ui(), report();
  window.perspectiveWhole = { state: S, get result() { return res; }, get pending() { return pending; }, get ref() { return ref; }, get drawing() { return drw; }, get marking() { return marking; }, get view() { return view; }, putImage, demo, analyze };
})();
