"""Лабораторная работа 13. Вариант 33."""
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from fractions import Fraction
from math import ceil
from pathlib import Path
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter, ImageTk

W, H = 400, 320
FOLDER = Path(__file__).resolve().parent
SUBJECT = [(55, 55), (130, 55), (130, 225), (270, 225), (270, 55),
           (345, 55), (345, 280), (55, 280)]
WINDOW = [(22, 115), (212, 82), (375, 120), (350, 190), (58, 205)]
result = mask = None


def edges(points):
    return zip(points, points[1:] + points[:1])


def convex(points):
    if len(set(points)) != len(points):
        return False
    turns = set()
    for (ax, ay), (bx, by) in edges(points):
        for x, y in points:
            cross = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
            if cross:
                turns.add(cross > 0)
    return len(turns) == 1


def spans(points, y):
    """Интервалы внутри контура на высоте y + 0.5."""
    crossings = []
    for (ax, ay), (bx, by) in edges(points):
        if min(ay, by) <= y < max(ay, by):
            x = ax + Fraction((bx - ax) * (2*y + 1 - 2*ay), 2*(by - ay))
            crossings.append(x)
    crossings.sort()
    return list(zip(crossings[::2], crossings[1::2]))


def clip_mask(subject, window):
    if not convex(window):
        raise ValueError("Окно должно быть выпуклым, вершины вводятся по контуру.")
    image = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(image)
    half = Fraction(1, 2)
    for y in range(H):
        window_spans = spans(window, y)
        if not window_spans:
            continue
        left, right = window_spans[0]
        for start, end in spans(subject, y):
            first = max(0, ceil(max(start, left) - half))
            stop = min(W, ceil(min(end, right) - half))
            if first < stop:
                draw.line((first, y, stop - 1, y), fill=255)
    return image


def render(subject, window, color):
    clipped = clip_mask(subject, window)
    source = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(source)
    for points, ink in [(subject, "#193C63"), (window, "#A52D23")]:
        draw.line(points + points[:1], fill=ink, width=2)
        for x, y in points:
            draw.ellipse((x-2, y-2, x+2, y+2), fill=ink)

    # Граница состоит из пикселей маски, соседних с фоном.
    padded = Image.new("L", (W+2, H+2), 0)
    padded.paste(clipped, (1, 1))
    inner = padded.filter(ImageFilter.MinFilter(3)).crop((1, 1, W+1, H+1))
    border = ImageChops.subtract(clipped, inner)
    outline = Image.new("RGB", (W, H), "white")
    outline.paste("#193C63", (0, 0, W, H), border)
    filled = Image.new("RGB", (W, H), "white")
    filled.paste(color, (0, 0, W, H), clipped)
    return source, outline, filled, clipped


def read_points(widget):
    points = [tuple(map(int, row.split())) for row in
              widget.get("1.0", "end").splitlines() if row.strip()]
    if points and points[0] == points[-1]:
        points.pop()
    if not 3 <= len(points) <= 100 or any(len(p) != 2 for p in points):
        raise ValueError("Введите от 3 до 100 вершин, по одной паре X Y на строку.")
    if len(set(points)) < 3 or any(abs(c) > 10000 for p in points for c in p):
        raise ValueError("Нужны три разные вершины и координаты от -10000 до 10000.")
    return points


def build():
    global result, mask
    try:
        color = ImageColor.getrgb(color_entry.get().strip())
        if len(color) != 3:
            raise ValueError("Укажите цвет RGB, например #3984C6.")
        source, outline, result, mask = render(
            read_points(subject_text), read_points(window_text), color)
        for label, image in zip(previews, [source, outline, result]):
            label.photo = ImageTk.PhotoImage(image)
            label.configure(image=label.photo)
        count = mask.histogram()[255]
        status.configure(text=f"Пикселей в результате: {count}" if count else
                         "У пересечения нет пикселей для заливки.")
    except ValueError as error:
        messagebox.showerror("Проверьте ввод", str(error))


def pick_color():
    _, color = colorchooser.askcolor()
    if color:
        color_entry.delete(0, "end")
        color_entry.insert(0, color)
        build()


def save(pbm=False):
    if mask is None:
        return
    extension = ".pbm" if pbm else ".png"
    path = filedialog.asksaveasfilename(
        initialdir=FOLDER, initialfile="result"+extension,
        defaultextension=extension, filetypes=[("Растр", "*"+extension)])
    if not path:
        return
    try:
        if pbm:
            write_pbm(mask, path)
        else:
            result.save(path, format="PNG")
    except OSError as error:
        messagebox.showerror("Ошибка сохранения", str(error))


def write_pbm(image, path):
    bits = ["1" if value else "0" for value in image.tobytes()]
    with open(path, "w", encoding="ascii") as file:
        file.write(f"P1\n{image.width} {image.height}\n")
        for start in range(0, len(bits), 35):
            file.write(" ".join(bits[start:start+35]) + "\n")


def main():
    global subject_text, window_text, color_entry, previews, status
    root = tk.Tk()
    root.title("Лабораторная работа 13. Вариант 33.")
    inputs = tk.Frame(root)
    inputs.pack(pady=5)
    fields = []
    for title, points in [("Многоугольник", SUBJECT), ("Выпуклое окно", WINDOW)]:
        frame = tk.Frame(inputs)
        frame.pack(side=tk.LEFT, padx=8)
        tk.Label(frame, text=title + " (X Y по контуру)").pack()
        field = tk.Text(frame, width=26, height=8)
        field.insert("1.0", "\n".join(f"{x} {y}" for x, y in points))
        field.pack()
        fields.append(field)
    subject_text, window_text = fields
    buttons = tk.Frame(root)
    buttons.pack()
    color_entry = tk.Entry(buttons, width=11)
    color_entry.insert(0, "#3984C6")
    color_entry.pack(side=tk.LEFT)
    for title, action in [("Цвет", pick_color), ("Построить", build),
                          ("PNG", save), ("PBM", lambda: save(True))]:
        tk.Button(buttons, text=title, command=action).pack(side=tk.LEFT, padx=4)
    panels = tk.Frame(root)
    panels.pack(padx=6, pady=5)
    previews = []
    for title in ["Исходные контуры", "После отсечения", "Заливка"]:
        frame = tk.Frame(panels)
        frame.pack(side=tk.LEFT, padx=3)
        tk.Label(frame, text=title).pack()
        label = tk.Label(frame, relief="solid", borderwidth=1)
        label.pack()
        previews.append(label)
    status = tk.Label(root)
    status.pack(pady=5)
    build()
    root.mainloop()


if __name__ == "__main__":
    main()
