// Рисунок пользователя: длинная коробка со скриншота (координаты экрана, масштаб не важен).
// Невидимое длинное ребро распознано пунктиром только до (1177,256), а его хвост до дальнего угла (1237,236)
// стал отдельной сплошной линией; у стыка ещё начинается лишний штрих. Раньше хвост не склеивался с пунктиром,
// дальний угол вставал на конец пунктира, все линии правого торца выпадали («проверка неполная»),
// а правильная коробка уходила от рисунка на 30–40 единиц.
import { loadAnalyzer } from "./lib.mjs";
const an = loadAnalyzer();
const L = (pts, hidden = false) => {
  const out = [];
  for (let k = 0; k + 1 < pts.length; k++) {
    const [a, b] = [pts[k], pts[k + 1]],
      n = Math.max(2, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / 8));
    for (let i = 0; i < n; i++) out.push([a[0] + ((b[0] - a[0]) * i) / n, a[1] + ((b[1] - a[1]) * i) / n]);
  }
  out.push(pts.at(-1));
  return { pts: out, hidden };
};
const A = [297, 480], B = [453, 705], C = [270, 643], D = [415, 850], E = [1255, 95], F = [1430, 270], G = [1385, 410], H = [1237, 236], H2 = [1177, 256];
// хвост пунктира: сплошной (распознан на картинке или дорисован карандашом) или невидимым ребром;
// stray — лишний штрих, который начинается у стыка
export function strokes({ tail = "solid", stray = true } = {}) {
  const s = [
    L([A, E]), L([B, F]), L([D, G]), L([A, B]), L([C, D]), L([E, F]), L([A, [262, 668]]), L([B, [410, 866]]),
    L([E, [1243, 145], H]), L([F, [1405, 370], [1395, 388], G]),
    L([C, H2], true), L([H2, H], tail === "hidden"),
    L([H, [1300, 320], [1320, 340], [1348, 352]], true),
  ];
  if (stray) s.push(L([[1178, 250], [1225, 152], [1245, 140]]), L([[290, 460], A]));
  return s;
}
// дальние углы, как нарисованы: невидимый (H) и нижний правого торца (G)
export const far = { H, G };
export function check(opt) {
  const r = an(strokes(opt), { target: "box", page: { w: 1600, h: 1000 } }),
    b = r.boxes[0],
    P = b?.fits.box?.P || [],
    near = (q) => Math.min(...P.map((p) => Math.hypot(p[0] - q[0], p[1] - q[1]))),
    d = Math.max(near(H), near(G));
  return { r, b, d, ok: r.boxes.length === 1 && r.loose.length <= (opt?.stray === false ? 0 : 1) && d < 18 && b.diag.score.grade !== "проверка неполная" };
}
if (import.meta.url === `file://${process.argv[1]}`) {
  for (const tail of ["solid", "hidden"])
    for (const stray of [true, false]) {
      const { r, b, d, ok } = check({ tail, stray });
      console.log(`хвост ${tail}, лишний штрих ${stray}: ${ok ? "верно" : "НЕВЕРНО"}, балл ${b?.diag.score.total} (${b?.diag.score.grade}), не стали рёбрами ${r.loose.length}, дальние углы не на месте на ${d.toFixed(0)}`);
    }
}
