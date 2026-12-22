"""Лабораторная работа 15. Вариант 33."""
from pathlib import Path
from tkinter import filedialog, messagebox


def write_obj(path, objects):
    offset = 1
    with open(path, "w", encoding="ascii", newline="\n") as file:
        file.write("# Wavefront OBJ\n")
        for name, vertices, faces in objects:
            file.write(f"o {name}\n")
            for x, y, z in vertices:
                file.write(f"v {x:.15g} {y:.15g} {z:.15g}\n")
            for face in faces:
                indices = " ".join(str(i + offset) for i in face)
                file.write(f"f {indices}\n")
            offset += len(vertices)


def save_obj(objects, folder):
    path = filedialog.asksaveasfilename(
        initialdir=folder, initialfile="model.obj",
        defaultextension=".obj", filetypes=[("Wavefront OBJ", "*.obj")])
    if path:
        try:
            write_obj(Path(path).with_suffix(".obj"), objects)
        except OSError as error:
            messagebox.showerror("Ошибка сохранения OBJ", str(error))
