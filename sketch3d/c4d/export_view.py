"""Выгрузка вида из Cinema 4D: камера, размер рендера и выделенные предметы — для проверки рисунков по референсу.

Как пользоваться (Cinema 4D R21 и новее):
1. Открой сцену с кубом (или другим предметом) и камерой, с которой рисуешь.
2. Выдели предмет(ы) в менеджере объектов. Ничего не выделено — выгрузятся все видимые предметы, кроме камер и света.
3. Extensions → Script Manager → вставь этот файл (или File → Import Script) → Execute.
4. Рядом со сценой (или на рабочем столе, если сцена не сохранена) появится файл «<сцена>_view.json».
5. Отрендерь кадр (Render → Render to Picture Viewer) и сохрани PNG — это чистый референс без гизмо.
   Его и файл .json пришли вместе со своим рисунком.

Что в файле: размер рендера; камера (матрица, угол обзора по горизонтали и вертикали, фокусное расстояние,
размер кадра, сдвиг плёнки, тип проекции); для каждого предмета — имя, точки в мировых координатах и полигоны.
Координаты — как в Cinema 4D: ось Y вверх, камера смотрит вдоль своей оси Z.
"""
import json
import os

import c4d


def vec(v):
    return [v.x, v.y, v.z]


def mat(m):
    return {"off": vec(m.off), "v1": vec(m.v1), "v2": vec(m.v2), "v3": vec(m.v3)}


def polygon_objects(op, doc):
    """Текущее состояние предмета (примитив, генератор, деформеры) как полигональные объекты с мировыми матрицами."""
    res = c4d.utils.SendModelingCommand(
        command=c4d.MCOMMAND_CURRENTSTATETOOBJECT,
        list=[op],
        mode=c4d.MODELINGCOMMANDMODE_ALL,
        bc=c4d.BaseContainer(),
        doc=doc,
    )
    if not res:
        return []
    root = res[0] if isinstance(res, list) else res
    out = []

    def walk(o, parent_mg):
        while o:
            mg = parent_mg * o.GetMl()
            if isinstance(o, c4d.PolygonObject):
                out.append((o, mg))
            walk(o.GetDown(), mg)
            o = o.GetNext()

    # корень результата стоит там же, где исходный предмет
    first = root
    mg0 = op.GetMg()
    if isinstance(first, c4d.PolygonObject):
        out.append((first, mg0))
    walk(first.GetDown(), mg0)
    return out


def export_object(op, doc):
    items = []
    for po, mg in polygon_objects(op, doc):
        pts = [vec(mg * p) for p in po.GetAllPoints()]
        polys = []
        for p in po.GetAllPolygons():
            polys.append([p.a, p.b, p.c] if p.c == p.d else [p.a, p.b, p.c, p.d])
        items.append({"name": op.GetName(), "points": pts, "polygons": polys})
    return items


def main():
    doc = c4d.documents.GetActiveDocument()
    bd = doc.GetActiveBaseDraw()
    cam = bd.GetSceneCamera(doc) or bd.GetEditorCamera()
    rd = doc.GetActiveRenderData()
    sel = doc.GetActiveObjects(c4d.GETACTIVEOBJECTFLAGS_NONE)
    if not sel:
        sel = []
        o = doc.GetFirstObject()
        while o:
            if not o.CheckType(c4d.Ocamera) and not o.CheckType(c4d.Olight):
                sel.append(o)
            o = o.GetNext()
    objects = []
    for op in sel:
        objects += export_object(op, doc)

    def get(param, default=None):
        try:
            return cam[param]
        except Exception:
            return default

    data = {
        "app": "Cinema 4D",
        "version": c4d.GetC4DVersion(),
        "render": {"width": int(rd[c4d.RDATA_XRES]), "height": int(rd[c4d.RDATA_YRES])},
        "camera": {
            "name": cam.GetName(),
            "mg": mat(cam.GetMg()),
            "projection": get(c4d.CAMERA_PROJECTION, 0),
            "fov_h": get(c4d.CAMERAOBJECT_FOV),
            "fov_v": get(c4d.CAMERAOBJECT_FOV_VERTICAL),
            "focal_mm": get(c4d.CAMERA_FOCUS),
            "aperture_mm": get(c4d.CAMERAOBJECT_APERTURE),
            "film_offset_x": get(c4d.CAMERAOBJECT_FILM_OFFSET_X, 0.0),
            "film_offset_y": get(c4d.CAMERAOBJECT_FILM_OFFSET_Y, 0.0),
        },
        "objects": objects,
    }
    folder = doc.GetDocumentPath() or c4d.storage.GeGetC4DPath(c4d.C4D_PATH_DESKTOP)
    name = os.path.splitext(doc.GetDocumentName() or "scene")[0] + "_view.json"
    path = os.path.join(folder, name)
    with open(path, "w") as f:
        json.dump(data, f, indent=1)
    c4d.gui.MessageDialog("Сохранено: " + path + "\nПредметов: " + str(len(objects)))


if __name__ == "__main__":
    main()
