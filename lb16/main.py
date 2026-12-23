"""Лабораторная работа 16. Вариант 33."""
import math
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from PIL import Image, ImageTk

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER.parent))
from lb14.main import W, H, triangle

model = image = None


def read_mtl(path):
    materials = {}
    name = None
    for row in path.read_text(encoding="utf-8-sig").splitlines():
        fields = row.split("#", 1)[0].split()
        if not fields:
            continue
        if fields[0] == "newmtl":
            name = " ".join(fields[1:])
            if not name:
                raise ValueError("У материала отсутствует имя.")
            materials[name] = (180, 180, 180)
        elif fields[0] == "Kd":
            values = list(map(float, fields[1:]))
            if name is None or len(values) != 3 or not all(0 <= v <= 1 for v in values):
                raise ValueError("Kd задается после newmtl тремя числами от 0 до 1.")
            materials[name] = tuple(round(v*255) for v in values)
    return materials


def read_obj(path):
    vertices, faces, materials = [], [], {}
    active = None
    for row in path.read_text(encoding="utf-8-sig").splitlines():
        text = row.split("#", 1)[0].strip()
        fields = text.split()
        if not fields:
            continue
        command = fields[0]
        if command == "mtllib":
            materials.update(read_mtl(path.parent / text.split(maxsplit=1)[1]))
        elif command == "usemtl":
            active = " ".join(fields[1:])
        elif command == "v":
            values = list(map(float, fields[1:]))
            if len(values) not in (3, 4) or not all(math.isfinite(v) for v in values):
                raise ValueError("Запись v должна содержать три координаты и необязательный вес.")
            if len(values) == 4:
                if values[3] == 0:
                    raise ValueError("Однородный вес вершины не может быть нулевым.")
                values = [v/values[3] for v in values[:3]]
            vertices.append(tuple(values))
        elif command == "f":
            indices = [int(token.split("/")[0]) for token in fields[1:]]
            if len(indices) < 3 or 0 in indices:
                raise ValueError("У грани должно быть хотя бы три ненулевых индекса.")
            face = [i-1 if i > 0 else len(vertices)+i for i in indices]
            if any(i < 0 or i >= len(vertices) for i in face):
                raise ValueError("Грань ссылается на отсутствующую вершину.")
            faces.append((face, active))
    if not vertices or not faces:
        raise ValueError("Файл должен содержать вершины и грани.")
    if any(name is not None and name not in materials for _, name in faces):
        raise ValueError("Материал usemtl отсутствует в подключенной библиотеке.")
    return vertices, faces, materials


def render(vertices, faces, materials, yaw, pitch):
    center = tuple((min(p[k] for p in vertices)+max(p[k] for p in vertices))/2
                   for k in range(3))
    radius = max(math.dist(p, center) for p in vertices)
    if radius == 0:
        raise ValueError("Все вершины совпадают.")
    scale = min(W, H)*0.43/radius
    yaw, pitch = math.radians(yaw), math.radians(pitch)
    projected = []
    for point in vertices:
        x, y, z = [v-c for v, c in zip(point, center)]
        x, z = math.cos(yaw)*x-math.sin(yaw)*z, math.sin(yaw)*x+math.cos(yaw)*z
        y, z = math.cos(pitch)*y-math.sin(pitch)*z, math.sin(pitch)*y+math.cos(pitch)*z
        projected.append((W/2+scale*x, H/2-scale*y, z))
    canvas = Image.new("RGB", (W, H), "white")
    depth = [-math.inf]*(W*H)
    own_depth = [-math.inf]*(W*H)
    for face, name in faces:
        color = materials.get(name, (180, 180, 180))
        for j in range(1, len(face)-1):
            points = [projected[face[k]] for k in (0, j, j+1)]
            triangle(canvas.load(), depth, own_depth, points,
                     (True, j == len(face)-2, j == 1), color)
    return canvas


def build():
    global image
    if model is None:
        return
    try:
        yaw, pitch = float(yaw_entry.get()), float(pitch_entry.get())
        if not all(math.isfinite(v) for v in [yaw, pitch]):
            raise ValueError("Углы должны быть конечными числами.")
        image = render(*model, yaw, pitch)
        preview.photo = ImageTk.PhotoImage(image)
        preview.configure(image=preview.photo)
    except ValueError as error:
        messagebox.showerror("Проверьте ввод", str(error))


def open_model(path=None):
    global model, image
    if path is None:
        path = filedialog.askopenfilename(initialdir=FOLDER, filetypes=[("OBJ", "*.obj")])
    if not path:
        return
    try:
        candidate = read_obj(Path(path))
        yaw, pitch = float(yaw_entry.get()), float(pitch_entry.get())
        if not all(math.isfinite(v) for v in [yaw, pitch]):
            raise ValueError("Углы должны быть конечными числами.")
        candidate_image = render(*candidate, yaw, pitch)
        model, image = candidate, candidate_image
        preview.photo = ImageTk.PhotoImage(image)
        preview.configure(image=preview.photo)
        vertices, faces, materials = model
        used = sorted({name for _, name in faces if name is not None})
        status.configure(text=f"{Path(path).name}. Вершин {len(vertices)}, граней {len(faces)}. "
                         + "Материалы: " + ", ".join(used))
    except (OSError, ValueError, IndexError) as error:
        messagebox.showerror("Ошибка чтения модели", str(error))


def save_png():
    if image is None:
        return
    path = filedialog.asksaveasfilename(initialdir=FOLDER, initialfile="result.png",
                                       defaultextension=".png", filetypes=[("PNG", "*.png")])
    if path:
        try:
            image.save(path, format="PNG")
        except OSError as error:
            messagebox.showerror("Ошибка сохранения", str(error))


def main():
    global yaw_entry, pitch_entry, preview, status
    root = tk.Tk()
    root.title("Лабораторная работа 16. Вариант 33.")
    controls = tk.Frame(root)
    controls.pack(pady=8)
    tk.Button(controls, text="Открыть OBJ", command=open_model).pack(side=tk.LEFT, padx=4)
    entries = []
    for text, value in [("Угол Y", "30"), ("Угол X", "18")]:
        tk.Label(controls, text=text).pack(side=tk.LEFT)
        field = tk.Entry(controls, width=6)
        field.insert(0, value)
        field.pack(side=tk.LEFT, padx=4)
        entries.append(field)
    yaw_entry, pitch_entry = entries
    tk.Button(controls, text="Построить", command=build).pack(side=tk.LEFT, padx=4)
    tk.Button(controls, text="PNG", command=save_png).pack(side=tk.LEFT, padx=4)
    preview = tk.Label(root)
    preview.pack(padx=8)
    status = tk.Label(root)
    status.pack(pady=8)
    open_model(FOLDER/"scene.obj")
    root.mainloop()


if __name__ == "__main__":
    main()
