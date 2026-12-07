// Разбор настоящей картинки, как во вкладке «Рисунок целиком»: node bench/wholeimg.mjs рисунок.png [out.png]
// Картинка → распознавание линий → analyzeWhole → PNG с разметкой (если указан out.png).
import fs from "node:fs";
import zlib from "node:zlib";
import { createRequire } from "node:module";
import { loadAnalyzer } from "./lib.mjs";
import { loadVectorize } from "./vectorize.mjs";

// PNG без библиотек: 8 бит, RGB / RGBA / серый, без чересстрочности
export function readPNG(file) {
  const b = fs.readFileSync(file);
  let p = 8,
    W = 0,
    H = 0,
    ct = 0,
    idat = [];
  while (p < b.length) {
    const len = b.readUInt32BE(p),
      type = b.toString("ascii", p + 4, p + 8),
      d = b.subarray(p + 8, p + 8 + len);
    if (type === "IHDR") (W = d.readUInt32BE(0)), (H = d.readUInt32BE(4)), (ct = d[9]);
    if (type === "IDAT") idat.push(d);
    p += 12 + len;
  }
  const raw = zlib.inflateSync(Buffer.concat(idat)),
    ch = { 0: 1, 2: 3, 4: 2, 6: 4 }[ct],
    st = W * ch,
    out = new Uint8ClampedArray(W * H * 4),
    cur = new Uint8Array(st),
    prev = new Uint8Array(st);
  for (let y = 0; y < H; y++) {
    const f = raw[y * (st + 1)],
      row = raw.subarray(y * (st + 1) + 1, (y + 1) * (st + 1));
    for (let x = 0; x < st; x++) {
      const a = x >= ch ? cur[x - ch] : 0,
        u = prev[x],
        c = x >= ch ? prev[x - ch] : 0;
      let v = row[x];
      if (f === 1) v += a;
      else if (f === 2) v += u;
      else if (f === 3) v += (a + u) >> 1;
      else if (f === 4) {
        const pp = a + u - c,
          pa = Math.abs(pp - a),
          pb = Math.abs(pp - u),
          pc = Math.abs(pp - c);
        v += pa <= pb && pa <= pc ? a : pb <= pc ? u : c;
      }
      cur[x] = v & 255;
    }
    for (let x = 0; x < W; x++) {
      const o = (y * W + x) * 4,
        q = x * ch;
      ch >= 3 ? ((out[o] = cur[q]), (out[o + 1] = cur[q + 1]), (out[o + 2] = cur[q + 2]), (out[o + 3] = ch === 4 ? cur[q + 3] : 255)) : ((out[o] = out[o + 1] = out[o + 2] = cur[q]), (out[o + 3] = ch === 2 ? cur[q + 1] : 255));
    }
    prev.set(cur);
  }
  return { width: W, height: H, data: out };
}

export function analyzeImage(file, opt = {}) {
  const im = readPNG(file),
    v = loadVectorize().vectorize(im, { keepEdge: !0, maxEdges: 3000, skeleton: !0, ink: !0 }),
    strokes = (v.strokes || []).map((pts) => ({ pts, hidden: !1 })),
    r = loadAnalyzer().internals.analyzeWhole(strokes, { w: im.width, h: im.height, boxes: !1, skel: v.skel, ink: v.ink, ...opt });
  return { im, v, strokes, r };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [file, outp] = process.argv.slice(2),
    { im, strokes, r } = analyzeImage(file);
  console.log(`штрихов ${strokes.length}, линий ${r.lines.length}, кривых ${r.curves}, эллипсов ${(r.ellipses || []).length}, балл ${r.score}, ${Math.round(r.ms)} мс`);
  console.log("состояния", JSON.stringify(r.stats));
  console.log("точки", r.vps.map((P) => `${P.k + 1}:${P.kind} n${P.n} ${P.pt ? P.pt.map(Math.round) : "∞"}`).join(" | "));
  console.log("эллипсы", (r.ellipses || []).map((e) => `${e.state} c${e.c.map(Math.round)} ${e.a.toFixed(0)}x${e.b.toFixed(0)} ${(e.ang * 57.3).toFixed(0)}° тс${e.vp + 1} ${e.by} откл ${e.dev?.toFixed(1)}/${e.tol?.toFixed(1)} охват ${e.cover}`).join(" | "));
  console.log("замечания", r.issues.map((i) => i.sev + ":" + i.title).join(" | "));
  if (outp) {
    const pal = ["#2C68D6", "#BF3A8C", "#0E8FA8", "#7C5CD6", "#A86F12", "#5B7F1A", "#D9468F", "#1593B5", "#8A5A2B", "#4466AA"],
      k = 2,
      S = (p) => `${p[0] * k},${p[1] * k}`;
    let svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${im.width * k}" height="${im.height * k}" style="background:#fff">`;
    for (const s of strokes) svg += `<polyline fill="none" stroke="#bbb" stroke-width="3" points="${s.pts.map(S).join(" ")}"/>`;
    for (const e of r.ellipses || []) svg += `<ellipse cx="${e.c[0] * k}" cy="${e.c[1] * k}" rx="${e.a * k}" ry="${e.b * k}" transform="rotate(${(e.ang * 180) / Math.PI} ${e.c[0] * k} ${e.c[1] * k})" fill="none" stroke="${e.state === "err" ? "red" : e.state === "ok" ? "#0a0" : "#888"}" stroke-width="2"/>`;
    r.lines.forEach((l, i) => {
      const c = l.state === "err" ? "red" : l.state === "warn" ? "orange" : l.state === "ok" ? pal[l.vp % pal.length] : l.state === "short" ? "#ddd" : "#000";
      svg += `<line x1="${l.a[0] * k}" y1="${l.a[1] * k}" x2="${l.b[0] * k}" y2="${l.b[1] * k}" stroke="${c}" stroke-width="${l.state === "short" ? 1.5 : 2.5}"/>`;
      svg += `<text x="${((l.a[0] + l.b[0]) / 2) * k + 3}" y="${((l.a[1] + l.b[1]) / 2) * k}" font-size="10" fill="${c}">${i}:${l.vp}/${l.ang.toFixed(1)}</text>`;
    });
    svg += "</svg>";
    const require = createRequire(import.meta.url),
      { chromium } = require("playwright"),
      b = await chromium.launch(),
      pg = await b.newPage({ viewport: { width: im.width * k, height: im.height * k } });
    await pg.setContent(svg), await pg.screenshot({ path: outp }), await b.close();
  }
}
