// Выгружает сцены стенда «рисунок целиком» картинками — общий набор для сравнения разборов (JS и Python).
// node bench/export_scenes.mjs <папка> [сцен на сценарий]
// В папке: <сценарий>_<seed>_<стиль>.png и index.json (правда о каждой картинке в её пикселях).
import fs from "node:fs";
import zlib from "node:zlib";
import { makeScene, SCENARIOS, PAGE } from "./whole.mjs";
import { rasterize } from "./raster.mjs";

export function png(W, H, rgba) {
  const raw = Buffer.alloc((W * 4 + 1) * H);
  for (let y = 0; y < H; y++) (raw[y * (W * 4 + 1)] = 0), Buffer.from(rgba.buffer, y * W * 4, W * 4).copy(raw, y * (W * 4 + 1) + 1);
  const crc = (b) => {
      let c,
        k = -1;
      for (const x of b) {
        c = (k ^ x) & 255;
        for (let i = 0; i < 8; i++) c = c & 1 ? (c >>> 1) ^ 0xedb88320 : c >>> 1;
        k = (k >>> 8) ^ c;
      }
      return (k ^ -1) >>> 0;
    },
    chunk = (t, b) => {
      const l = Buffer.alloc(4);
      l.writeUInt32BE(b.length);
      const tb = Buffer.concat([Buffer.from(t), b]),
        c = Buffer.alloc(4);
      c.writeUInt32BE(crc(tb));
      return Buffer.concat([l, tb, c]);
    },
    ih = Buffer.alloc(13);
  ih.writeUInt32BE(W, 0), ih.writeUInt32BE(H, 4), (ih[8] = 8), (ih[9] = 6);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ih), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]);
}

// стили: чистая цифровая линия и карандаш на бумаге (зерно, неровный свет, размытие)
const STYLES = {
  digital: { k: 0.75, width: 2.2 },
  pencil: { k: 0.75, width: 2.6, pencil: true, gradient: 0.25, noise: 5, blur: true, bg: [236, 231, 220], ink: [80, 80, 88] },
};

if (import.meta.url === `file://${process.argv[1]}`) {
  const out = process.argv[2] || "proto/data/scenes",
    N = +(process.argv[3] || 6),
    index = [];
  fs.mkdirSync(out, { recursive: true });
  for (const name of Object.keys(SCENARIOS))
    for (let seed = 1, n = 0; n < N && seed < N * 5; seed++) {
      const c = makeScene(name, seed);
      if (!c) continue;
      n++;
      for (const [style, st] of Object.entries(STYLES)) {
        const k = st.k,
          W = Math.round(PAGE.w * k),
          H = Math.round(PAGE.h * k),
          rng = ((s) => () => ((s = (s * 16807) % 2147483647) / 2147483647))(seed * 31 + 7),
          im = rasterize(c.strokes, { ...st, W, H, k, rng }),
          file = `${name}_${seed}_${style}.png`,
          S = (p) => [p[0] * k, p[1] * k],
          t = c.truth;
        fs.writeFileSync(`${out}/${file}`, png(W, H, im.data));
        index.push({
          file,
          name,
          seed,
          style,
          bad: !!t.bad,
          line: t.line ? { a: S(t.line.a), b: S(t.line.b) } : null,
          ell: t.ell ? S(t.ell) : null,
          box: t.box ?? null,
        });
      }
    }
  fs.writeFileSync(`${out}/index.json`, JSON.stringify(index, null, 1));
  console.log(`картинок: ${index.length} → ${out}`);
}
