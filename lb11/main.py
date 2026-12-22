"""Лабораторная работа 11. Вариант 33."""
import math
import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageDraw, ImageFont, ImageTk

folder=Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parent))
from lb15.obj_export import save_obj
W,H=500,500
img=None
shape=None
names=['Гексаэдр','Октаэдр']
FONT=ImageFont.truetype('arial.ttf',17)


def solid(kind):
    if kind==0:
        vertices=[(x/math.sqrt(3),y/math.sqrt(3),z/math.sqrt(3))
                  for x in (-1,1) for y in (-1,1) for z in (-1,1)]
        edges=[(i,j) for i,a in enumerate(vertices) for j,b in enumerate(vertices)
               if i<j and sum(x!=y for x,y in zip(a,b))==1]
    else:
        vertices=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
        edges=[(i,j) for i,a in enumerate(vertices) for j,b in enumerate(vertices)
               if i<j and sum(x*y for x,y in zip(a,b))==0]
    return vertices,edges


def view(vertices,theta,phi,rho):
    theta,phi=math.radians(theta),math.radians(phi)
    st,ct=math.sin(theta),math.cos(theta)
    sp,cp=math.sin(phi),math.cos(phi)
    return [(-st*x+ct*y, -cp*ct*x-cp*st*y+sp*z,
             rho-sp*ct*x-sp*st*y-cp*z) for x,y,z in vertices]


def project(points,d,perspective):
    if any(z<=0 for x,y,z in points):
        raise ValueError('Объект должен находиться перед наблюдателем')
    return [(d*x/z,d*y/z) if perspective else (x,y) for x,y,z in points]


def render(kind,theta,phi,rho,d,scale,labels=True):
    vertices,edges=solid(kind)
    points=view(vertices,theta,phi,rho)
    image=Image.new('RGB',(W*2,H),'white');draw=ImageDraw.Draw(image)
    for index,perspective in enumerate([False,True]):
        projected=project(points,d,perspective)
        screen=[(index*W+W/2+scale*x,H/2-scale*y) for x,y in projected]
        if any(not (index*W+20<=x<(index+1)*W-20 and 45<=y<H-20) for x,y in screen):
            raise ValueError('Проекция выходит за холст. Уменьшите масштаб или расстояние d')
        draw.text((index*W+15,15),'Центральная проекция' if perspective else 'Ортогональная проекция',font=FONT,fill='black')
        for i,j in edges:
            draw.line((screen[i],screen[j]),fill='blue',width=2)
        for i,(x,y) in enumerate(screen):
            draw.ellipse((x-3,y-3,x+3,y+3),fill='black')
            if labels:draw.text((x+5,y+5),str(i+1),font=FONT,fill='black')
    draw.line((W,0,W,H),fill='gray')
    text=f'{names[kind]}: вершин {len(vertices)}, ребер {len(edges)}. '+f'Глубина от {min(p[2] for p in points):.3f} до {max(p[2] for p in points):.3f}.'
    return image,text


def build():
    global img, shape
    try:
        theta,phi,rho,d,scale=[float(entry.get()) for entry in entries]
        if not all(math.isfinite(v) for v in [theta,phi,rho,d,scale]):
            raise ValueError('Параметры должны быть конечными числами')
        if not (0<=phi<=180 and 1.1<rho<=100 and 0<d<rho-1 and 10<=scale<=500):
            raise ValueError('φ: 0-180; ρ: больше 1.1 и до 100; 0 < d < ρ-1; масштаб: 10-500')
        img,text=render(selector.current(),theta,phi,rho,d,scale,show_labels.get())
        shape=selector.current()
        picture.photo=ImageTk.PhotoImage(img);picture.config(image=picture.photo)
        status.config(text=text)
    except ValueError as error:
        messagebox.showerror('Ошибка',str(error))


def obj_model(kind):
    vertices, _ = solid(kind)
    if kind == 0:
        faces = [[0,1,3,2], [4,6,7,5], [0,4,5,1],
                 [2,3,7,6], [0,2,6,4], [1,5,7,3]]
        return "Cube", vertices, faces
    faces = []
    for x in (0, 1):
        for y in (2, 3):
            for z in (4, 5):
                face = [x, y, z]
                if (x+y+z) % 2:
                    face.reverse()
                faces.append(face)
    return "Octahedron", vertices, faces


def export_obj():
    if shape is not None:
        save_obj([obj_model(shape)], folder)


def save_img(pbm=False):
    if img is None:return
    extension='.pbm' if pbm else '.png'
    path=filedialog.asksaveasfilename(initialdir=folder,initialfile='result'+extension,
        defaultextension=extension,filetypes=[('PBM P1' if pbm else 'PNG','*'+extension)])
    if path:
        try:
            if pbm:
                gray=img.convert('L')
                with open(path,'w',encoding='ascii') as file:
                    file.write(f'P1\n{img.width} {img.height}\n')
                    for y in range(img.height):
                        row=['1' if gray.getpixel((x,y))<128 else '0' for x in range(img.width)]
                        for start in range(0,len(row),35):file.write(' '.join(row[start:start+35])+'\n')
            else:img.save(path,format='PNG')
        except OSError:messagebox.showerror('Ошибка','Не удалось сохранить изображение')


def main():
    global entries, selector, picture, status, show_labels
    root=tk.Tk();root.title('Лабораторная работа 11. Вариант 33.')
    top=tk.Frame(root);top.pack(pady=8)
    selector=ttk.Combobox(top,values=names,state='readonly',width=12)
    selector.current(0);selector.pack(side=tk.LEFT,padx=5)
    entries=[]
    for label,value in [('θ','35'),('φ','65'),('ρ','5'),('d','3.5'),('Масштаб','190')]:
        tk.Label(top,text=label).pack(side=tk.LEFT)
        entry=tk.Entry(top,width=6);entry.insert(0,value);entry.pack(side=tk.LEFT,padx=3)
        entries.append(entry)
    tk.Button(top,text='Построить',command=build).pack(side=tk.LEFT,padx=4)
    tk.Button(top,text='PNG',command=save_img).pack(side=tk.LEFT,padx=4)
    tk.Button(top,text='PBM',command=lambda: save_img(True)).pack(side=tk.LEFT,padx=4)
    tk.Button(top,text='OBJ',command=export_obj).pack(side=tk.LEFT,padx=4)
    show_labels=tk.BooleanVar(value=True)
    tk.Checkbutton(root,text='Номера вершин',variable=show_labels,command=build).pack()
    tk.Label(root,text='θ - азимут, φ - угол от оси Z (градусы); ρ - расстояние до центра, d - до экрана.').pack()
    picture=tk.Label(root);picture.pack(padx=8,pady=8)
    status=tk.Label(root);status.pack(pady=5)
    build();root.mainloop()


if __name__=='__main__':main()
