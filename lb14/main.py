"""Лабораторная работа 14. Вариант 33."""
import math
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from PIL import Image, ImageDraw, ImageTk

W, H = 660, 460
FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER.parent))
from lb15.obj_export import save_obj
NAMES = ["Призма", "Параллелепипед 1", "Параллелепипед 2"]
COLORS = [(51, 142, 194), (218, 112, 62), (90, 163, 109)]
POSITIONS = [(-0.9, 0.1, 0.3), (0.25, 0, -0.5), (1.1, 0.15, 0.75)]
image = None


def prism(base, length):
    n = len(base)
    vertices = [(x, y, z) for z in (-length/2, length/2) for x, y in base]
    faces = [list(reversed(range(n))), list(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append([i, j, j+n, i+n])
    return vertices, faces


def make_scene(positions):
    shapes = [
        prism([(-0.85, -0.75), (0.85, -0.75), (0, 0.9)], 1.8),
        prism([(-1, -0.7), (1, -0.7), (1, 0.7), (-1, 0.7)], 1.25),
        prism([(-0.65, -0.9), (0.65, -0.9), (0.65, 0.9), (-0.65, 0.9)], 1.2),
    ]
    return [(name, [tuple(a+b for a, b in zip(p, shift)) for p in vertices],
             faces, color)
            for name, (vertices, faces), shift, color
            in zip(NAMES, shapes, positions, COLORS)]


def project(point, scale):
    x, y, z = point
    c, s = math.cos(0.52), math.sin(0.52)
    x, z = c*x - s*z, s*x + c*z
    c, s = math.cos(0.32), math.sin(0.32)
    y, z = c*y - s*z, s*y + c*z
    return W/2 + scale*x, H/2 - scale*y, z


def cross(a, b, x, y):
    return (b[0]-a[0])*(y-a[1]) - (b[1]-a[1])*(x-a[0])


def triangle(pixels, depth, object_depth, points, border, color):
    a, b, c = points
    area = cross(a, b, c[0], c[1])
    if abs(area) < 1e-10:
        return
    pairs = [(b, c), (c, a), (a, b)]
    # Предельные барицентрические веса для расстояния 1 пиксель до ребра.
    limits = [math.hypot(p[0]-q[0], p[1]-q[1])/abs(area) if show else -1
              for (p, q), show in zip(pairs, border)]
    xmin = max(0, math.floor(min(p[0] for p in points)))
    xmax = min(W-1, math.ceil(max(p[0] for p in points)))
    ymin = max(0, math.floor(min(p[1] for p in points)))
    ymax = min(H-1, math.ceil(max(p[1] for p in points)))
    for y in range(ymin, ymax+1):
        for x in range(xmin, xmax+1):
            u = cross(b, c, x+0.5, y+0.5)/area
            v = cross(c, a, x+0.5, y+0.5)/area
            w = 1-u-v
            if min(u, v, w) < -1e-10:
                continue
            z = u*a[2] + v*b[2] + w*c[2]
            i = y*W+x
            if z > object_depth[i]:
                object_depth[i] = z
            if z > depth[i]:
                depth[i] = z
                edge = u <= limits[0] or v <= limits[1] or w <= limits[2]
                pixels[x, y] = (28, 41, 52) if edge else color


def background(scale):
    canvas = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(canvas)
    for i in range(-5, 6):
        for a, b in [((i, 0, -5), (i, 0, 5)), ((-5, 0, i), (5, 0, i))]:
            draw.line((project(a, scale)[:2], project(b, scale)[:2]), fill="#DCE3EA")
    for axis, end, color in [("X", (3, 0, 0), "#AB2F2A"),
                             ("Y", (0, 2.6, 0), "#257137"),
                             ("Z", (0, 0, 3), "#274D9D")]:
        tip = project(end, scale)[:2]
        draw.line((project((0, 0, 0), scale)[:2], tip), fill=color, width=2)
        draw.text(tip, axis, fill=color)
    return canvas


def render(scene, scale):
    canvas = background(scale)
    pixels = canvas.load()
    depth = [-math.inf]*(W*H)
    layers = []
    for name, vertices, faces, color in scene:
        projected = [project(p, scale) for p in vertices]
        own_depth = [-math.inf]*(W*H)
        for index, face in enumerate(faces):
            shade = [0.61, 0.92, 0.78, 0.68, 0.83, 1][index]
            ink = tuple(round(v*shade) for v in color)
            for j in range(1, len(face)-1):
                points = [projected[face[k]] for k in (0, j, j+1)]
                triangle(pixels, depth, own_depth, points,
                         (True, j == len(face)-2, j == 1), ink)
        layers.append((name, own_depth))
    return canvas, depth, layers


def build():
    global image, depth, layers, scene
    try:
        positions = [tuple(float(field.get()) for field in row) for row in entries]
        scale = float(scale_entry.get())
        if not 25 <= scale <= 140 or any(not -8 <= x <= 8 for p in positions for x in p):
            raise ValueError("Масштаб от 25 до 140, смещения от -8 до 8.")
        new_scene = make_scene(positions)
        image, depth, layers = render(new_scene, scale)
        scene = new_scene
        canvas.photo = ImageTk.PhotoImage(image)
        canvas.configure(image=canvas.photo)
        inspect_pixel(W//2, H//2)
    except ValueError as error:
        messagebox.showerror("Проверьте ввод", str(error))


def inspect_pixel(x, y):
    if not (0 <= x < W and 0 <= y < H):
        return
    i = y*W+x
    crop = image.crop((x-5, y-5, x+6, y+6)).resize((132, 132), Image.Resampling.NEAREST)
    ImageDraw.Draw(crop).rectangle((60, 60, 71, 71), outline="#D82427", width=2)
    zoom.photo = ImageTk.PhotoImage(crop)
    zoom.configure(image=zoom.photo)
    rows = [f"Пиксель ({x}, {y})"]
    winner_index = next((j for j, (_, values) in enumerate(layers)
                         if math.isfinite(values[i]) and values[i] == depth[i]), None)
    for j, (name, values) in enumerate(layers):
        z = values[i]
        value = f"{z:.4f}" if math.isfinite(z) else "нет покрытия"
        winner = "  *" if j == winner_index else ""
        rows.append(f"{name}: {value}{winner}")
    rows.append("Z-буфер: " + (f"{depth[i]:.4f}" if math.isfinite(depth[i]) else "фон"))
    details.configure(text="\n".join(rows))


def save_png():
    path = filedialog.asksaveasfilename(initialdir=FOLDER, initialfile="result.png",
                                       defaultextension=".png", filetypes=[("PNG", "*.png")])
    if path and image is not None:
        try:
            image.save(path)
        except OSError as error:
            messagebox.showerror("Ошибка сохранения", str(error))


def export_obj():
    if image is not None:
        objects = [(name, vertices, faces) for name, (_, vertices, faces, _) in
                   zip(["Prism", "Box_1", "Box_2"], scene)]
        save_obj(objects, FOLDER)


def main():
    global entries, scale_entry, canvas, zoom, details
    root = tk.Tk()
    root.title("Лабораторная работа 14. Вариант 33.")
    inputs = tk.Frame(root)
    inputs.pack(pady=5)
    for column, title in enumerate(["Смещение", "X", "Y", "Z"]):
        tk.Label(inputs, text=title).grid(row=0, column=column)
    entries = []
    for i, (name, shift) in enumerate(zip(NAMES, POSITIONS), 1):
        tk.Label(inputs, text=name).grid(row=i, column=0, sticky="w")
        row = []
        for j, value in enumerate(shift, 1):
            field = tk.Entry(inputs, width=7)
            field.insert(0, str(value))
            field.grid(row=i, column=j, padx=3)
            row.append(field)
        entries.append(row)
    tk.Label(inputs, text="Масштаб").grid(row=1, column=4, padx=5)
    scale_entry = tk.Entry(inputs, width=7)
    scale_entry.insert(0, "90")
    scale_entry.grid(row=1, column=5)
    tk.Button(inputs, text="Построить", command=build).grid(row=2, column=4, padx=5)
    tk.Button(inputs, text="PNG", command=save_png).grid(row=2, column=5)
    tk.Button(inputs, text="OBJ", command=export_obj).grid(row=3, column=5)
    body = tk.Frame(root)
    body.pack(padx=8, pady=5)
    canvas = tk.Label(body, borderwidth=0, padx=0, pady=0)
    canvas.pack(side=tk.LEFT)
    canvas.bind("<Button-1>", lambda event: inspect_pixel(event.x, event.y))
    panel = tk.Frame(body)
    panel.pack(side=tk.LEFT, padx=12)
    tk.Label(panel, text="Щелкните по растру").pack()
    zoom = tk.Label(panel)
    zoom.pack(pady=6)
    details = tk.Label(panel, width=32, justify=tk.LEFT)
    details.pack()
    build()
    root.mainloop()


if __name__ == "__main__":
    main()
