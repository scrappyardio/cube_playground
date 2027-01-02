"""Объяснения: результат ядра → замечания на русском, каждое с местом на рисунке и тем, как исправить.

Замечание: {sev, kind, title, text, marks}. sev: 2 — ошибка, 1 — заметка, 0 — сведения. marks — что
показать на рисунке: линии рисунка (draw), как надо (fix: отрезки модели), стрелки (arrow: откуда → куда).

Пропорции (если задуман куб): рёбра одного направления длиннее на 15% и больше, и модель «куб» объясняет
рисунок заметно хуже — заметка «немного вытянут»; модель «куб» намного хуже — ошибка «не куб».
"""
from __future__ import annotations

import numpy as np

from sketch3d.score import line_axes

KIND_RU = {
    "cube": "куб",
    "box": "коробка",
    "cut_corner": "коробка со срезанным углом",
    "cut_edge": "коробка со срезанным ребром",
    "wedge": "клин (трёхгранная призма)",
    "cut_two": "коробка с двумя срезами",
}
AXIS_ONE = ("Оранжевое", "Синее", "Розовое")  # ребро — в цвет его направления (слой «Направления рёбер»)
SLIGHT = 1.15  # рёбра длиннее на столько и больше — «немного вытянут» (если модель «куб» хуже хотя бы в 2 раза)


def _seg(p, q):
    return [list(map(float, p)), list(map(float, q))]




def explain_vps(r: dict) -> list[dict]:
    """Режим «только точки схода»: линии, которые идут не в свою точку схода, и как их провести."""
    bad, off = r.get("bad", []), r.get("offaxis", [])
    tol = r.get("tol_deg", 3.0)
    groups = r.get("groups") or [0.0]
    pos = ("" if len(groups) == 1 else
           f" Предметы стоят в {len(groups)} положениях, повёрнутых вокруг вертикали (на "
           + ", ".join(f"{abs(g):.0f}°".replace(".", ",") for g in groups[1:]) + " от первого): у каждого своя пара точек схода "
           "на общем горизонте.")
    out = [{"sev": 0, "kind": "vps", "title": "Проверка по точкам схода",
            "text": "Проверено главное в перспективе, без угадывания формы: у всего рисунка один горизонт и одна точка схода "
            "вертикалей, и каждая прямая — ребро, луч или линия построения — идёт в свою точку схода." + pos +
            f" Ошибка — если линия мимо больше чем на {tol:.0f}°. Углы и пропорции здесь не проверяются — для них режимы «Куб» "
            "и «Коробка».", "marks": {}}]
    if not bad:
        out.append({"sev": 0, "kind": "vps_ok", "title": "Все линии сходятся в свои точки схода",
                    "text": f"Ни одна линия не уходит от своей точки схода больше чем на {tol:.0f}°.", "marks": {}})
    if len(bad) > 1:
        out.append({"sev": 2, "kind": "fix_all", "title": f"Мимо точек схода: {len(bad)} линий",
                    "text": "Красным — линии, которые идут не в свою точку схода; зелёный пунктир — как их провести (тот же центр и "
                    "длина, направление — в точку схода). Ниже — каждая по отдельности, сначала самые сильные.",
                    "marks": {"draw": [b["line"] for b in bad], "fix": [b["fix"] for b in bad]}})
    for b in bad:
        out.append({"sev": 2, "kind": "vp_line", "title": f"Линия мимо точки схода на {b['angle']:.0f}°",
                    "text": "Эта линия идёт не туда, куда сходятся остальные линии её направления. Зелёный пунктир — как её "
                    "провести (через ту же середину, в точку схода). Если это не ребро, а диагональ или кривая — не обращай внимания.",
                    "marks": {"draw": [b["line"]], "fix": [b["fix"]]}})
    if off:
        out.append({"sev": 1, "kind": "offaxis", "title": f"Не в точки схода: {len(off)}",
                    "text": f"Оранжевым — линии, которые не идут ни к одной из точек схода (дальше {15}°): диагонали, наклонные "
                    "плоскости, кривые. Они не проверялись. Если это рёбра коробки — значит, они сильно мимо.",
                    "marks": {"warn": off}})
    out.sort(key=lambda i: i["kind"] != "fix_all")  # «все сразу» — первым, оно и выбрано при открытии
    return out


def _auto_note(r: dict) -> list[dict]:
    at = r.get("auto_type")
    if not at or at["chosen"] == "single":
        return []
    if at["chosen"] == "boxes":
        t = (f"Одна коробка не объясняет {at['u1']:.0%} линий рисунка, а несколько коробок с общей камерой объясняют почти всё — "
             "рисунок разобран как предмет из нескольких коробок.")
        title = "Тип выбран сам: несколько коробок"
    else:
        t = (f"Одна форма не объясняет рисунок (остаётся {at['u1']:.0%} линий): это сцена, несколько предметов или "
             "построения. Проверено главное — идёт ли каждая линия в свою точку схода.")
        title = "Тип выбран сам: проверка по точкам схода"
    return [{"sev": 0, "kind": "auto_type", "title": title, "text": t + " Если это не так — выбери, что нарисовано, вручную.", "marks": {}}]


def _meter(r: dict):
    """Мерка пропорций куба: три ребра из ближнего угла (ближайшая к камере вершина) — где каждое должно кончаться,
    чтобы получился настоящий куб с тем же взглядом (куб — та же камера, cube_model). Отметка: «укороти / продли на N% —
    до сюда» или «✓ верно» (в пределах 6%)."""
    cm = r.get("cube_model")
    if not cm or "R" not in r or len(r.get("P", [])) != 8 or len(cm.get("P", [])) != 8:
        return None
    P, Pc = np.array(r["P"]), np.array(cm["P"])
    R, t, f, p = np.array(r["R"]), np.array(r["t"]), float(r["f"]), np.array(r["p"])
    d = np.array(r["dims"])
    # глубина каждой вершины: 3D-углы бруска в камере, сопоставленные с вершинами на картинке
    C = np.array([[sx * d[0] / 2, sy * d[1] / 2, sz * d[2] / 2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) @ R.T + t
    if (C[:, 2] <= 0).any():
        return None
    proj = f * C[:, :2] / C[:, 2:] + p
    z = np.array([C[int(np.argmin(np.linalg.norm(proj - q, axis=1))), 2] for q in P])
    n = int(np.argmin(z))
    idx = lambda q: int(np.argmin(np.linalg.norm(P - q, axis=1)))  # noqa: E731
    nb = sorted({j for a, b in zip(r["A"], r["B"]) for i, j in [(idx(np.array(a)), idx(np.array(b))), (idx(np.array(b)), idx(np.array(a)))] if i == n and j != n})
    out = []
    for j in nb[:3]:
        e = P[j] - P[n]
        Lb = float(np.linalg.norm(e))
        if Lb < 1:
            continue
        ratio = float(np.linalg.norm(Pc[j] - Pc[n])) / Lb
        pct = round(100 * (ratio - 1))
        ok = abs(pct) <= 6
        out.append({"a": P[n].tolist(), "b": (P[n] + e * ratio).tolist(), "ok": ok,
                    "text": "✓ верно" if ok else (f"укороти на {-pct}% — до сюда" if pct < 0 else f"продли на {pct}% — до сюда")})
    return out or None


def _who(axes, line) -> str:
    """«Оранжевое» и т. п. — цвет направления линии, если оно понятно."""
    j = axes[line][0] if 0 <= line < len(axes) else -1
    return AXIS_ONE[j] if j >= 0 else ""


def explain(r: dict, cube_intent: bool = False) -> list[dict]:
    if r.get("kind") == "vps":
        return _auto_note(r) + explain_vps(r)
    if "A" not in r:
        return [{"sev": 1, "kind": "nofit", "title": "Предмет не распознан", "text": "Не удалось подогнать к рисунку коробку или её срезанный вариант. Нужно хотя бы по два-три ребра каждого направления.", "marks": {}}]
    A, B = np.array(r["A"]), np.array(r["B"])
    P = np.array(r["P"])
    size = r["size"]
    out = []
    kind = r.get("kind", "box")
    shape = "куб" if kind == "box" and (cube_intent or r["ratio"] < SLIGHT) else KIND_RU.get(kind, kind)
    if kind == "boxes":
        n = len(r.get("boxes", []))
        shape = f"{n} коробки с одной камерой" if n < 5 else f"{n} коробок с одной камерой"
    sa = r.get("strict_auto")
    if sa:
        names = {"clean": "аккуратный рисунок", "sketch": "набросок", "rough": "грубый набросок"}
        out.append({"sev": 0, "kind": "strict_auto", "title": f"Строгость: {names.get(sa['level'], sa['level'])} (выбрана сама)",
                    "text": f"По штрихам рисунка (двойные штрихи, рваность линий) он похож на {names.get(sa['level'])}: вероятность "
                    f"«набросок» — {sa['p_sketch']:.0%}."
                    + (" Допуски взяты между ступенями — по тому, насколько рисунок похож на набросок (рисунок на границе"
                       " не перескакивает от «нашла ошибку» к «не нашла»)." if str(sa.get("value", "")).startswith("s:") else "")
                    + " Если не так — выбери строгость вручную.", "marks": {}})
    out += _auto_note(r)
    out.append({"sev": 0, "kind": "shape", "title": f"Форма: {shape}", "text": "Так программа поняла рисунок: зелёный пунктир — "
                f"{shape}, восстановленный по твоим линиям при одной камере. Все замечания — относительно него. Если понято не так, "
                "выбери вверху, что нарисовано.", "marks": {}})
    axes = line_axes(r)
    vis_e, vis_p = r.get("visible") or [], r.get("P_visible") or []
    hid = lambda b: "Невидимое " if 0 <= b.get("edge", -1) < len(vis_e) and not vis_e[b["edge"]] else ""  # noqa: E731
    hidden_v = lambda v: 0 <= v < len(vis_p) and not vis_p[v]  # noqa: E731
    ac = r.get("alt_cut")
    if ac:
        Aa, Ba = np.array(ac["A"]), np.array(ac["B"])
        out.append({"sev": 0, "kind": "alt_cut", "title": f"А если это {KIND_RU.get(ac['kind'], ac['kind'])}?",
                    "text": "Рисунок можно объяснить и срезом — тогда отмеченные линии были бы верны. Чаще так выглядит неточно "
                    "нарисованный угол, поэтому проверено как коробка. Если срез задуман — выбери вверху «Со срезом». "
                    "Пунктир — предмет со срезом.",
                    "marks": {"fix": [_seg(a, b) for a, b, v in zip(Aa, Ba, ac["visible"]) if v]}})

    # углы не на месте: неверные линии, чей «плохой» конец (дальше от своего ребра модели) у одного угла модели
    bad = r.get("bad", [])
    used = set()
    near_tol = 0.08 * size
    bad_end = []
    for b in bad:
        e = np.array(b["a"] if b.get("off_a", 0) >= b.get("off_b", 0) else b["b"])
        vi = int(np.argmin(np.linalg.norm(P - e, axis=1)))
        bad_end.append((vi, e))
    for vi, v in enumerate(P):
        group = [b for b, (vj, e) in zip(bad, bad_end) if vj == vi and np.linalg.norm(e - v) < 2.5 * near_tol]
        ends = [e for b, (vj, e) in zip(bad, bad_end) if vj == vi and np.linalg.norm(e - v) < 2.5 * near_tol]
        if len(group) >= 2:
            src = np.mean(ends, axis=0)
            shift = float(np.linalg.norm(src - v))
            if shift < 0.02 * size:
                continue
            for b in group:
                used.add(b["line"])
            out.append(
                {
                    "sev": 2,
                    "kind": "corner",
                    "title": f"{'Невидимый угол' if hidden_v(vi) else 'Угол'} не на месте — на {round(100 * shift / size)}% размера",
                    "text": f"Здесь сходятся {len(group)} {'ребра' if len(group) < 5 else 'рёбер'}, но при этой перспективе угол должен быть в другом "
                    "месте — стрелка показывает куда. Сдвинь угол и проведи рёбра по пунктиру: тогда каждое пойдёт в свою точку схода.",
                    "marks": {
                        "draw": [b["line"] for b in group],
                        "arrow": [_seg(src, v)],
                        "fix": [_seg(A[b["edge"]], B[b["edge"]]) for b in group],
                    },
                }
            )
    # отдельные линии мимо своего ребра
    for b in bad:
        if b["line"] in used:
            continue
        rotated = b.get("angle", 0) > 3.2
        # градация: чуть повёрнута (до 5°) или чуть в стороне (до 2 допусков) — заметка, сильнее — ошибка
        strong = (b.get("angle", 0) >= 5.0) or (b["off"] > 2 * b.get("tol", r.get("tol", 0.025 * size)))
        out.append(
            {
                "sev": 2 if strong else 1,
                "kind": "line",
                "title": (f"{hid(b)}{who if not hid(b) else who.lower()} ребро повёрнуто на {b['angle']:.0f}°" if rotated
                          else f"{hid(b)}{who if not hid(b) else who.lower()} ребро в стороне — на {round(100 * b['off'] / size)}% размера")
                if (who := _who(axes, b["line"])) else (f"Линия повёрнута на {b['angle']:.0f}°" if rotated else f"Линия в стороне от ребра — на {round(100 * b['off'] / size)}% размера"),
                "text": (f"Рёбра одного цвета должны сходиться в одну точку схода, а это уходит мимо на {b['angle']:.0f}°. " if rotated
                         else "Направление верное, но ребро проведено не там, где его требуют соседние рёбра. ")
                + "Пунктир — как его провести при той же перспективе.",
                "marks": {"draw": [b["line"]], "fix": [_seg(A[b["edge"]], B[b["edge"]])]},
            }
        )
    # своя камера: коробки нарисованы с разными точками схода. Поворот относителен — у двух коробок обе дают
    # одно и то же, поэтому замечание одно на обе; у трёх и больше — та, у которой своя камера помогает больше всех
    box_of = r.get("box_of")
    flagged = [o for o in r.get("own_camera", []) if o.get("flag")]
    if flagged and box_of:
        nb = len(r.get("boxes", []))
        o = min(flagged, key=lambda q: q["cost_own"])
        ks = list(range(nb)) if nb == 2 else [o["box"]]
        mine = [b for b in bad if box_of[b["edge"]] in ks]
        edges_k = [e for e in range(len(A)) if box_of[e] in ks]
        title = (
            f"Коробки нарисованы с разными точками схода — как будто повёрнуты друг относительно друга на {o['angle']:.0f}°"
            if nb == 2
            else f"Коробка {o['box'] + 1} нарисована со своими точками схода — как будто повёрнута на {o['angle']:.0f}°"
        )
        out.append(
            {
                "sev": 2,
                "kind": "own_camera",
                "title": title,
                "text": "У коробок одного предмета общие точки схода: рёбра одного направления у всех сходятся в одну точку. "
                "Здесь рёбра " + ("коробок" if nb == 2 else "этой коробки") + " идут в разные точки, как будто коробка повёрнута. "
                "Пунктир — рёбра при общих точках схода; красным — линии, которые с ними расходятся. Если коробка и правда "
                "стоит повёрнутой, это не ошибка.",
                "marks": {"draw": [b["line"] for b in mine], "fix": [_seg(A[e], B[e]) for e in edges_k]},
            }
        )
    # опорные рёбра: сначала — согласованы ли они сами; если нет — варианты, как исправить
    anc = r.get("anchor")
    if anc and anc.get("lines"):
        if anc.get("valid"):
            out.append({"sev": 0, "kind": "anchor_ok", "title": "Опорные рёбра согласованы — рисунок проверен по ним",
                        "text": ("Синие линии сходятся в общие точки схода при одной камере (у нескольких коробок положение у каждой своё, поэтому "
                                 "опора проверяется по направлениям). " if anc.get("by_direction") else "Синие линии могут быть рёбрами одного предмета при одной камере. ")
                        + "Остальное проверено относительно них: они считаются верными.",
                        "marks": {"anchor": anc["lines"]}})
        else:
            why = "" if anc.get("f_ok", True) else " Чтобы они сошлись, понадобился бы неправдоподобный объектив."
            vs = anc.get("variants", [])
            if anc.get("doubt"):
                out.append({"sev": 2, "kind": "anchor_bad", "title": "Остальной рисунок не согласен с опорным ребром",
                            "text": "Синие линии сами по себе могут быть рёбрами одного предмета, но весь остальной рисунок сходится с ними заметно "
                            "хуже, чем без одной из них: скорее всего, это опорное ребро нарисовано неточно. Ниже — как его провести; рисунок "
                            "проверен без него. Если ты в нём уверен — значит, неверны другие линии, и тогда выбери опорой и их соседей.",
                            "marks": {"anchor": anc["lines"]}})
            else:
                out.append({"sev": 2, "kind": "anchor_bad", "title": "Опорные рёбра не складываются в один предмет",
                            "text": "Синие линии не могут быть рёбрами одного предмета при одной камере: их направления не сходятся в общие точки схода." + why
                            + (" Ниже — варианты, как исправить; рисунок проверен по первому, самому вероятному (с ним остальной рисунок сходится лучше)." if vs else " Выбери другие опорные рёбра."),
                            "marks": {"anchor": anc["lines"]}})
            for n, v in enumerate(vs[:3]):
                others = [k for k in anc["lines"] if k != v["line"]]
                out.append({"sev": 1, "kind": "anchor_fix",
                            "title": (f"Это опорное ребро повернуть на {v['angle']:.0f}°" if anc.get("doubt") and len(vs) == 1 else f"Вариант {n + 1}: если верны остальные опорные рёбра — это ребро повернуть на {v['angle']:.0f}°"),
                            "text": "Красное — опорное ребро, которое не сходится с остальными; пунктир — как его провести"
                            + (" (к общей точке схода)." if anc.get("by_direction") else ", чтобы опора стала одним предметом."),
                            "marks": {"anchor": others, "draw": [v["line"]], "fix": [v["fix"]]}})
    # вспомогательные построения: сказать, что они узнаны и как рёбра не проверялись
    gs = r.get("guide_segs") or []
    if gs:
        out.append({"sev": 0, "kind": "guides", "title": f"Вспомогательные построения: {len(gs)}",
                    "text": "Серым пунктиром — линии, которые идут в точки схода и уходят далеко за предмет (лучи к точкам схода, "
                    "горизонт). Это построения, а не рёбра: как рёбра они не проверялись. Если какая-то из них — ребро, нарисуй его "
                    "не длиннее, чем оно есть.",
                    "marks": {"guide": gs}})
    # находку сделал судья (обучен на синтетике), а не прямое правило — сказать об этом
    jb = [b for b in r.get("bad", []) if "judge" in b]
    if jb:
        out.append({"sev": 1, "kind": "judge", "title": f"Найдено судьёй (уверенность {jb[0]['judge']:.0%})",
                    "text": "Прямое правило ничего не отметило: линии лежат в допуске, но модель, похоже, подстроилась под ошибку. "
                    "Обученный на синтетических рисунках судья по признакам рёбер и углов считает, что ошибка — в отмеченных линиях. "
                    "Это подсказка, а не измерение: проверь это место глазами.", "marks": {"draw": [b["line"] for b in jb]}})
    # лишние линии: далеко от всех рёбер, но не ошибка по общему суждению ребра — не молчать о них
    extra = r.get("extra", [])
    if extra:
        out.append(
            {
                "sev": 1,
                "kind": "extra",
                "title": "Лишняя линия: не ложится ни на одно ребро" if len(extra) == 1 else f"Лишние линии ({len(extra)}): не ложатся ни на одно ребро",
                "text": "Оранжевые линии далеко от всех рёбер предмета: посторонние штрихи, закорючки или линии, которые "
                "предмет при этой перспективе не объясняет. Если это рёбра — они нарисованы не там; если лишнее — убери.",
                "marks": {"warn": [e["line"] for e in extra]},
            }
        )
    # видимые рёбра без туши
    miss = r.get("missing", [])
    if miss:
        out.append(
            {
                "sev": 1,
                "kind": "missing",
                "title": "Ребро не нарисовано" if len(miss) == 1 else f"Не нарисовано рёбер: {len(miss)}",
                "text": "Эти рёбра видны, но на рисунке их нет (или они нарисованы не там). Пунктир — где они должны быть.",
                "marks": {"fix": [_seg(m["a"], m["b"]) for m in miss]},
            }
        )
    # двусмысленность: срез — или неверно нарисованный угол коробки
    alt = r.get("alt")
    if alt:
        Aa, Ba = np.array(alt["A"]), np.array(alt["B"])
        out.append(
            {
                "sev": 1,
                "kind": "ambiguous",
                "title": f"{KIND_RU.get(kind, kind).capitalize()} — или неверно нарисованный угол?",
                "text": "Рисунок объясняется и срезом, и обычной коробкой, у которой неточно нарисованы "
                f"{len(alt['bad'])} линии. Если срез не задуман — красным отмечены линии, пунктир показывает коробку, как надо. "
                "Если срез не задуман — выбери «Коробка» или «Куб» в «Что нарисовано»: тогда срезы не рассматриваются.",
                "marks": {"draw": [b["line"] for b in alt["bad"]], "fix": [_seg(Aa[b["edge"]], Ba[b["edge"]]) for b in alt["bad"]]},
            }
        )
    # пропорции
    d = np.array(r["dims"])
    ratio = float(d.max() / d.min())
    order = np.argsort(d)
    if cube_intent:
        med = float(np.median(d))
        # выбивается направление, которое дальше всех от двух других: длиннее или короче их
        longer = d.max() / med - 1 >= 1 - d.min() / med
        long_ax = int(order[-1] if longer else order[0])
        pct = round(100 * (d[long_ax] / med - 1 if longer else 1 - d[long_ax] / med))
        word = "длиннее" if longer else "короче"
        fam = _family_edges(r, long_ax)
        cm = r.get("cube_model")
        marks = {"fix": fam}
        how = f"Рёбра, отмеченные пунктиром, {word} остальных."
        if cm and cm["bad"]:
            # куб, как надо, при той же камере: красным — линии, которые с ним расходятся, зелёным — куда их перенести
            Ac, Bc = np.array(cm["A"]), np.array(cm["B"])
            marks = {"draw": [b["line"] for b in cm["bad"]], "fix": [_seg(a, b) for a, b in zip(Ac, Bc)]}
            how = "Зелёный пунктир — куб при той же перспективе; красным — линии, которые с ним расходятся."
        meter = _meter(r)
        if meter:
            marks = {**marks, "meter": meter}
            bad_m = [m for m in meter if not m["ok"]]
            # мерка — только у ближнего угла: при «не куб» с верными там рёбрами расходятся дальние
            ok_t = ": у ближнего угла рёбра верны, расходятся дальние" if r.get("not_cube") else ": все рёбра верны"
            out.append({"sev": 0, "kind": "meter", "title": "Мерка пропорций куба" + ("" if bad_m else ok_t),
                        "text": "Отметки на трёх рёбрах от ближнего угла: где каждое должно кончаться, чтобы получился настоящий куб "
                        "с тем же взглядом. «✓ верно» — ребро в пределах 6%. Щёлкни, чтобы увидеть отметки на рисунке.",
                        "marks": {"meter": meter}})
        if r.get("not_cube"):
            fix = "Укороти их (или удлини остальные). " if longer else "Удлини их (или укороти остальные). "
            out.append({"sev": 2, "kind": "cube", "title": f"Не куб: рёбра одного направления {word} на {pct}%", "text": f"Если восстановить предмет по перспективе, рёбра одного направления заметно {word} остальных — получается брусок, а не куб. " + fix + how, "marks": marks})
        elif r.get("cube_slight", ratio >= SLIGHT and r.get("cube_worse", 0) >= 2):
            out.append({"sev": 1, "kind": "cube_slight", "title": f"Куб немного {'вытянут' if longer else 'сплющен'} — на {pct}%", "text": "Небольшая неточность, но её видно. " + how, "marks": marks})
    elif r.get("boxes") and len(r["boxes"]) > 1:
        for k, bx in enumerate(r["boxes"]):
            db = np.array(bx["dims"])
            txt = " : ".join(f"{x:.2f}".replace(".", ",") for x in sorted(db / db.min()))
            out.append({"sev": 0, "kind": "proportions", "title": f"Коробка {k + 1}: пропорции {txt}", "text": "Длины рёбер коробки в пространстве (по перспективе рисунка).", "marks": {}})
    else:
        txt = " : ".join(f"{x:.2f}".replace(".", ",") for x in sorted(d / d.min()))
        out.append({"sev": 0, "kind": "proportions", "title": f"Пропорции {txt}", "text": "Так соотносятся длины рёбер предмета в пространстве, если восстановить его по перспективе рисунка.", "marks": {}})
    rank = {"anchor_bad": -1, "anchor_fix": -1, "cube": 0, "own_camera": 0, "shape_bad": 0, "corner": 1, "line": 2, "missing": 3}
    out.sort(key=lambda i: (-i["sev"], rank.get(i["kind"], 5)))
    # «как надо» — предмет целиком при той же камере, проведённый по верным линиям рисунка: в каждом замечании
    # он виден бледнее (ребро замечания — ярче), а первым пунктом — весь сразу, со всеми неверными линиями и
    # стрелками, куда сдвинуть углы. Если задуман куб, а нарисован брусок, — как надо куб.
    vis = r.get("visible", [True] * len(A))
    Af, Bf, visf = A, B, vis
    cm = r.get("cube_model")
    if cube_intent and cm and r.get("not_cube"):
        Af, Bf, visf = np.array(cm["A"]), np.array(cm["B"]), cm["visible"]
    box_v = [_seg(a, b) for a, b, v in zip(Af, Bf, visf) if v]
    box_h = [_seg(a, b) for a, b, v in zip(Af, Bf, visf) if not v]
    for i in out:
        if i["sev"] >= 1:
            i["marks"]["box"], i["marks"]["boxh"] = box_v, box_h
    errs = [i for i in out if i["sev"] >= 1]
    if errs:
        draw_all = sorted({k for i in errs for k in i["marks"].get("draw", [])})
        arrows = [a for i in errs for a in i["marks"].get("arrow", [])]
        out.insert(
            0,
            {
                "sev": 0,
                "kind": "fix_all",
                "title": "Как надо: предмет целиком",
                "text": "Зелёный пунктир — тот же предмет без ошибок, проведённый по верным линиям рисунка (тонко — невидимые "
                "рёбра). Красное — что с ним разошлось; стрелки — куда сдвинуть углы. Перерисуй красное по пунктиру — и рисунок сойдётся.",
                "marks": {"draw": draw_all, "box": box_v, "boxh": box_h, "arrow": arrows},
            },
        )
    return out


def _family_edges(r: dict, axis: int) -> list:
    """Рёбра модели вдоль оси axis предмета (по направлению в пространстве — через поворот R)."""
    R = np.array(r["R"])
    f, p = r["f"], np.array(r["p"])
    ax = R[:, axis]
    out = []
    for a, b, v in zip(np.array(r["A"]), np.array(r["B"]), r["visible"]):
        if not v:
            continue
        # точка схода оси: если ребро идёт в неё — оно этого направления
        vp = np.r_[f * ax[:2] + p * ax[2], ax[2]]
        m = (a + b) / 2
        u = vp[:2] - m * vp[2]
        dvec = (b - a) / (np.linalg.norm(b - a) or 1)
        nu = np.linalg.norm(u)
        if nu > 1e-9 and abs(dvec[0] * u[1] - dvec[1] * u[0]) / nu < np.sin(np.radians(1.5)):
            out.append(_seg(a, b))
    return out


def explain_sheet(r: dict, cube_intent: bool = False) -> list[dict]:
    """Замечания по всему листу: у каждого предмета свои; obj — номер предмета (линии в marks.draw — его)."""
    objs = r["objects"] if "objects" in r else [r]
    out = []
    for k, o in enumerate(objs):
        for i in explain(o, cube_intent):
            i["obj"] = k
            if len(objs) > 1:
                i["title"] = f"{k + 1}. {i['title']}"
            out.append(i)
    if r.get("parts") and r.get("parts_angle", 0) > 0 and any(o.get("flag") for o in r.get("own_camera", [])):
        # разбор по частям: предметы вплотную с разными точками схода
        out.append({"sev": 2, "kind": "own_camera", "obj": 0,
                    "title": f"Части нарисованы с разными точками схода — как будто повёрнуты друг относительно друга на {r['parts_angle']:.0f}°",
                    "text": "Рисунок разобран по частям: общей перспективы для всех частей нет, каждая проверена отдельно. Если части "
                    "стоят ровно друг к другу (стенка и коробка рядом), их рёбра одного направления должны сходиться в одну точку схода, "
                    "а здесь они идут в разные. Если часть и правда стоит повёрнутой, это не ошибка.", "marks": {}})
    if len(objs) > 1:
        out.sort(key=lambda i: (i["kind"] != "fix_all", -i["sev"], i["obj"]))
    # тушь, которую проверка не учла: не «верно» и не «ошибка» — об этом надо сказать, а не молчать
    unk = r.get("unchecked") or []
    if unk:
        out.insert(
            1 if out and out[0]["kind"] == "fix_all" else 0,
            {
                "sev": 1,
                "kind": "unchecked",
                "title": "Не проверено мест: " + str(len(unk)),
                "text": "В оранжевых рамках — штрихи, которые проверка не смогла сопоставить ни с одним ребром: кривые, "
                "слишком короткие, лишние или отброшенные как помарка. Они не считаются ни верными, ни ошибкой. Если это рёбра — "
                "перерисуй их одной ровной линией и проверь ещё раз.",
                "marks": {"rect": [u["bbox"] for u in unk]},
                "obj": 0,
            },
        )
    return out
