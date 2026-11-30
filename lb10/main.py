"""Лабораторная работа 10. Вариант 33."""
import math
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageDraw, ImageFont, ImageTk

folder = Path(__file__).resolve().parent
W, H = 900, 500
img = None
names = ['Квадратичная Безье', 'Кубическая Безье', 'Чайкин']
example = [(80,360), (180,60), (320,350), (440,80), (560,350), (680,60), (820,360)]
FONT = ImageFont.truetype('arial.ttf', 16)


def mix(a, b, t):
    return tuple((1-t)*x + t*y for x,y in zip(a,b))


def casteljau(points, t):
    levels = [list(points)]
    while len(levels[-1]) > 1:
        row = levels[-1]
        levels.append([mix(a,b,t) for a,b in zip(row,row[1:])])
    return levels


def subdivide(points, t, depth):
    if depth == 0:
        return [points]
    levels = casteljau(points,t)
    left = [row[0] for row in levels]
    right = [row[-1] for row in reversed(levels)]
    return subdivide(left,t,depth-1) + subdivide(right,t,depth-1)


def chaikin(points, depth, closed=False):
    points = list(points)
    for step in range(depth):
        pairs = list(zip(points,points[1:]))
        if closed:
            pairs.append((points[-1],points[0]))
        result = [] if closed else [points[0]]
        for a,b in pairs:
            result.extend([mix(a,b,0.25),mix(a,b,0.75)])
        if not closed:
            result.append(points[-1])
        points = result
    return points


def render(points, mode, t, depth, original=True, refined=True, closed=False):
    image = Image.new('RGB',(W,H),'white')
    draw = ImageDraw.Draw(image)
    log = []
    def line(row, color, width=1, loop=False, dots=False):
        if len(row)>1:
            draw.line(row + [row[0]] if loop else row,fill=color,width=width)
        if dots:
            for x,y in row:
                draw.ellipse((x-3,y-3,x+3,y+3),fill=color)
    if original:
        line(points,'gray',loop=closed and mode==2,dots=True)
        for i,(x,y) in enumerate(points):
            draw.text((x+5,y+5),f'P{i}',font=FONT,fill='black')
    if mode==2:
        result = chaikin(points,depth,closed)
        line(result,'blue',2,closed,refined)
        log.append(f'Чайкин: исходных точек {len(points)}, после {depth} шагов: {len(result)}')
    else:
        degree = mode+2
        pieces = [points[i:i+degree+1] for i in range(0,len(points)-1,degree)]
        for number,piece in enumerate(pieces,1):
            curve = [casteljau(piece,i/200)[-1][0] for i in range(201)]
            line(curve,'red',2)
            polygons = subdivide(piece,t,depth)
            if refined:
                for polygon in polygons:
                    line(polygon,'blue',dots=True)
            levels = casteljau(piece,t)
            log.append(f'Дуга {number}, степень {len(piece)-1}, t={t}, частей: {len(polygons)}')
            for i,row in enumerate(levels[1:],1):
                line(row,'green',dots=True)
                log.append(f'  Уровень {i}: '+ '; '.join(f'({x:.3f}, {y:.3f})' for x,y in row))
        log.append('Красная - кривая; синяя - уточненные полигоны; зеленая - построение при t.')
        if (len(points)-1)%degree:
            log.append('Последняя неполная дуга имеет меньшую степень.')
    draw.text((12,12),f'{names[mode]}. Разбиений: {depth}',font=FONT,fill='black')
    return image, '\n'.join(log)


def build():
    global img
    try:
        points = [tuple(map(float,line.split())) for line in coordinates.get('1.0','end').splitlines() if line.strip()]
        mode = selector.current()
        if not 3 <= len(points) <= 60 or any(len(p)!=2 for p in points):
            raise ValueError('Введите от 3 до 60 точек: одна строка x y')
        if mode==1 and len(points)<4:
            raise ValueError('Для кубической кривой нужны хотя бы 4 точки')
        if not all(math.isfinite(v) for p in points for v in p):
            raise ValueError('Координаты должны быть конечными числами')
        if any(not (25<=x<W-25 and 40<=y<H-25) for x,y in points):
            raise ValueError('Координаты: X от 25 до 874, Y от 40 до 474')
        t, depth = float(parameter.get()), int(iterations.get())
        if not 0<t<1 or not 0<=depth<=7:
            raise ValueError('Параметр t от 0 до 1, не включая границы; разбиений от 0 до 7')
        img, text = render(points,mode,t,depth,show_original.get(),show_refined.get(),closed.get())
        picture.photo = ImageTk.PhotoImage(img)
        picture.config(image=picture.photo)
        details.delete('1.0','end');details.insert('1.0',text)
    except ValueError as error:
        messagebox.showerror('Ошибка',str(error))


def step():
    try:
        value = int(iterations.get())
        if not 0<=value<7:
            raise ValueError('Для следующего шага задайте число разбиений от 0 до 6')
        iterations.delete(0,'end');iterations.insert(0,str(value+1))
        build()
    except ValueError as error:
        messagebox.showerror('Ошибка',str(error))


def save_img(pbm=False):
    if img is None:
        return
    extension = '.pbm' if pbm else '.png'
    path = filedialog.asksaveasfilename(initialdir=folder,initialfile='result'+extension,
        defaultextension=extension,filetypes=[('PBM P1' if pbm else 'PNG','*'+extension)])
    if path:
        try:
            if pbm:
                gray=img.convert('L')
                with open(path,'w',encoding='ascii') as file:
                    file.write(f'P1\n{img.width} {img.height}\n')
                    for y in range(img.height):
                        row=['1' if gray.getpixel((x,y))<128 else '0' for x in range(img.width)]
                        for start in range(0,len(row),35):
                            file.write(' '.join(row[start:start+35])+'\n')
            else:
                img.save(path,format='PNG')
        except OSError:
            messagebox.showerror('Ошибка','Не удалось сохранить изображение')


def main():
    global selector, parameter, iterations, coordinates, picture, details
    global show_original, show_refined, closed
    root=tk.Tk();root.title('Лабораторная работа 10. Вариант 33.')
    top=tk.Frame(root);top.pack(pady=5)
    selector=ttk.Combobox(top,values=names,state='readonly',width=24)
    selector.current(0);selector.pack(side=tk.LEFT,padx=5)
    entries=[]
    for label,value in [('t','0.5'),('Разбиений','1')]:
        tk.Label(top,text=label).pack(side=tk.LEFT)
        entry=tk.Entry(top,width=5);entry.insert(0,value);entry.pack(side=tk.LEFT,padx=4)
        entries.append(entry)
    parameter,iterations=entries
    for text,command in [('Построить',build),('Шаг',step),('PNG',save_img),('PBM',lambda: save_img(True))]:
        tk.Button(top,text=text,command=command).pack(side=tk.LEFT,padx=4)
    checks=tk.Frame(root);checks.pack()
    show_original=tk.BooleanVar(value=True);show_refined=tk.BooleanVar(value=True)
    closed=tk.BooleanVar(value=False)
    for text,variable in [('Исходные вершины',show_original),('Уточненные вершины',show_refined),('Замкнутый Чайкин',closed)]:
        tk.Checkbutton(checks,text=text,variable=variable,command=build).pack(side=tk.LEFT)
    tk.Label(root,text='Точки: одна строка x y. Безье: дуги по 3 или 4 точки с общим концом; остаток - дуга меньшей степени.').pack()
    coordinates=tk.Text(root,width=70,height=5);coordinates.pack()
    coordinates.insert('1.0','\n'.join(f'{x} {y}' for x,y in example))
    picture=tk.Label(root);picture.pack(padx=5,pady=5)
    details=tk.Text(root,width=110,height=5);details.pack(padx=5,pady=5)
    build();root.mainloop()


if __name__=='__main__':
    main()
