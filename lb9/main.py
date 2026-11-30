"""Лабораторная работа 9. Вариант 33."""
import math
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageDraw, ImageFont, ImageTk

folder = Path(__file__).resolve().parent
W, H = 650, 480
LEFT, TOP, BOTTOM, RIGHT = 1, 2, 4, 8
EPS = 0.01
img = None
example = [(180,160,360,260), (50,200,600,200), (300,30,300,460),
           (60,80,610,430), (40,30,550,60), (30,150,200,20),
           (150,100,500,100), (50,200,250,0),
           (250,250,250,250), (80,400,80,400)]
try:
    FONT = ImageFont.truetype("arial.ttf", 15)
except OSError:
    FONT = ImageFont.load_default()


def region_code(x, y, window):
    left, top, right, bottom = window
    code = 0
    if x < left:
        code |= LEFT
    elif x > right:
        code |= RIGHT
    if y < top:
        code |= TOP
    elif y > bottom:
        code |= BOTTOM
    return code


def cohen_sutherland(segment, window):
    x1, y1, x2, y2 = segment
    left, top, right, bottom = window
    while True:
        c1 = region_code(x1, y1, window)
        c2 = region_code(x2, y2, window)
        if (c1 | c2) == 0:
            return x1, y1, x2, y2
        if c1 & c2:
            return None
        code = c1 if c1 else c2
        if code & TOP:
            x = x1 + (x2 - x1) * (top - y1) / (y2 - y1)
            y = top
        elif code & BOTTOM:
            x = x1 + (x2 - x1) * (bottom - y1) / (y2 - y1)
            y = bottom
        elif code & RIGHT:
            y = y1 + (y2 - y1) * (right - x1) / (x2 - x1)
            x = right
        else:
            y = y1 + (y2 - y1) * (left - x1) / (x2 - x1)
            x = left
        if code == c1:
            x1, y1 = x, y
        else:
            x2, y2 = x, y


def midpoint(segment, window):
    left, top, right, bottom = window
    visible = []

    def divide(x1, y1, x2, y2):
        c1 = region_code(x1, y1, window)
        c2 = region_code(x2, y2, window)
        if (c1 | c2) == 0:
            visible.append((x1, y1, x2, y2))
            return
        if c1 & c2:
            return
        x, y = (x1 + x2) / 2, (y1 + y2) / 2
        if max(abs(x2 - x1), abs(y2 - y1)) <= EPS:
            # Проверка у угла: прямая должна касаться или пересекать окно.
            sides = [(x2-x1)*(cy-y1) - (y2-y1)*(cx-x1)
                     for cx in (left, right) for cy in (top, bottom)]
            if min(sides) <= 0 <= max(sides):
                x = max(left, min(right, x))
                y = max(top, min(bottom, y))
                visible.append((x, y, x, y))
            return
        divide(x1, y1, x, y)
        divide(x, y, x2, y2)

    divide(*segment)
    if visible:
        return visible[0][:2] + visible[-1][2:]
    return None


def draw_scene(segments, window, clipped=False):
    image = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle(window, outline="red", width=1)
    for segment in segments:
        if segment is None:
            continue
        x1, y1, x2, y2 = segment
        draw.line((x1, y1, x2, y2), fill="blue" if clipped else "gray", width=2)
        if max(abs(x1-x2), abs(y1-y2)) < EPS:
            draw.ellipse((x1-2,y1-2,x1+2,y1+2), fill="blue" if clipped else "gray")
    return image


def build():
    global img
    try:
        count = int(count_entry.get())
        lines = [line.split() for line in coordinates.get("1.0", "end").splitlines() if line.strip()]
        if not 1 <= count <= 100 or len(lines) != count:
            raise ValueError("Количество отрезков от 1 до 100 должно совпадать с числом строк")
        if any(len(line) != 4 for line in lines):
            raise ValueError("В каждой строке нужны четыре координаты: x1 y1 x2 y2")
        segments = [tuple(map(float, line)) for line in lines]
        x, y, width, height = [float(entry.get()) for entry in window_entries]
        values = [value for segment in segments for value in segment] + [x,y,width,height]
        if not all(math.isfinite(value) and abs(value) <= 1000000 for value in values):
            raise ValueError("Координаты должны быть конечными числами от -1000000 до 1000000")
        if not (0 <= x < x+width < W and 0 <= y < y+height < H):
            raise ValueError("Окно положительного размера должно помещаться на холсте 650 x 480")
        window = (x, y, x+width, y+height)
        cohen = [cohen_sutherland(segment, window) for segment in segments]
        middle = [midpoint(segment, window) for segment in segments]
        panels = [draw_scene(segments, window), draw_scene(cohen, window, True),
                  draw_scene(middle, window, True)]
        img = Image.new("RGB", (W*3, H+30), "white")
        draw = ImageDraw.Draw(img)
        for i, (panel, title) in enumerate(zip(panels, titles)):
            img.paste(panel, (i*W, 30))
            draw.text((i*W+15, 7), title, font=FONT, fill="black")
            panel.thumbnail((310, 230))
            boxes[i].photo = ImageTk.PhotoImage(panel)
            boxes[i].config(image=boxes[i].photo)
        differences = [max(abs(a-b) for a,b in zip(first, second))
                       for first,second in zip(cohen,middle) if first is not None and second is not None]
        mismatches = sum((a is None) != (b is None) for a,b in zip(cohen,middle))
        status.config(text=f"Видимых: {sum(s is not None for s in cohen)} из {count}. "
                           f"Различий в видимости: {mismatches}. "
                           f"Максимальная разница координат: {max(differences, default=0):.5f}")
    except ValueError as error:
        messagebox.showerror("Ошибка", str(error))


def write_pbm(image, path):
    gray = image.convert("L")
    with open(path, "w", encoding="ascii") as file:
        file.write(f"P1\n{image.width} {image.height}\n")
        for y in range(image.height):
            row = ["1" if gray.getpixel((x,y)) < 128 else "0" for x in range(image.width)]
            for start in range(0,len(row),35):
                file.write(" ".join(row[start:start+35]) + "\n")


def save_img(pbm=False):
    if img is None:
        messagebox.showwarning("Ошибка", "Сначала постройте результат")
        return
    extension = ".pbm" if pbm else ".png"
    path = filedialog.asksaveasfilename(initialdir=folder, initialfile="result"+extension,
        defaultextension=extension, filetypes=[("PBM P1" if pbm else "PNG", "*"+extension)])
    if path:
        try:
            if pbm:
                write_pbm(img, path)
            else:
                img.save(path, format="PNG")
        except OSError:
            messagebox.showerror("Ошибка", "Не удалось сохранить изображение")


titles = ["Исходные отрезки", "Сазерленд-Коэн", "Разбиение средней точкой"]


def main():
    global count_entry, coordinates, window_entries, boxes, status
    root = tk.Tk()
    root.title("Лабораторная работа 9. Вариант 33.")
    top = tk.Frame(root)
    top.pack(pady=8)
    entries = []
    for label, value in [("Количество", "10"), ("X окна", "150"), ("Y окна", "100"),
                         ("Ширина", "350"), ("Высота", "250")]:
        tk.Label(top, text=label).pack(side=tk.LEFT)
        entry = tk.Entry(top, width=6)
        entry.insert(0, value)
        entry.pack(side=tk.LEFT, padx=3)
        entries.append(entry)
    count_entry, *window_entries = entries
    for text, command in [("Построить", build), ("PNG", save_img), ("PBM", lambda: save_img(True))]:
        tk.Button(top, text=text, command=command).pack(side=tk.LEFT, padx=4)
    tk.Label(root, text="Одна строка - один отрезок: x1 y1 x2 y2").pack()
    coordinates = tk.Text(root, width=50, height=10)
    coordinates.pack(padx=10, pady=5)
    coordinates.insert("1.0", "\n".join(" ".join(map(str, segment)) for segment in example))
    panels = tk.Frame(root)
    panels.pack(padx=10, pady=10)
    boxes = []
    for title in titles:
        frame = tk.Frame(panels)
        frame.pack(side=tk.LEFT, padx=5)
        tk.Label(frame, text=title).pack()
        box = tk.Label(frame, bg="white")
        box.pack()
        boxes.append(box)
    status = tk.Label(root, text="Граница окна включена в видимую область")
    status.pack(pady=5)
    build()
    root.mainloop()


if __name__ == "__main__":
    main()
