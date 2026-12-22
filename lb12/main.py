"""Лабораторная работа 12. Вариант 33."""
import math
import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageDraw, ImageFont, ImageTk

folder=Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parent))
from lb15.obj_export import save_obj
W,H=900,540
img=None
mesh=None
names=['Поверхность Безье','Поверхность Ду-Сабина']
FONT=ImageFont.truetype('arial.ttf',16)
cube=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
      (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
cube_faces=[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]


def average(points):
    return tuple(sum(p[k] for p in points)/len(points) for k in range(3))


def bezier_point(grid,u,v):
    n,m=len(grid)-1,len(grid[0])-1
    bu=[math.comb(n,i)*u**i*(1-u)**(n-i) for i in range(n+1)]
    bv=[math.comb(m,j)*v**j*(1-v)**(m-j) for j in range(m+1)]
    return tuple(sum(grid[i][j][k]*bu[i]*bv[j] for i in range(n+1) for j in range(m+1)) for k in range(3))


def bezier_mesh(points,rows,cols,divisions):
    grid=[points[i*cols:(i+1)*cols] for i in range(rows)]
    vertices=[bezier_point(grid,i/divisions,j/divisions)
              for i in range(divisions+1) for j in range(divisions+1)]
    faces=[]
    for i in range(divisions):
        for j in range(divisions):
            a=i*(divisions+1)+j
            faces.append([a,a+1,a+divisions+2,a+divisions+1])
    return vertices,faces


def mesh_edges(faces):
    edges={}
    for f,face in enumerate(faces):
        for a,b in zip(face,face[1:]+face[:1]):
            edges.setdefault(tuple(sorted((a,b))),[]).append((f,a,b))
    return edges


def check_mesh(points,faces):
    if not faces or any(len(face)<3 or len(set(face))!=len(face) for face in faces):
        raise ValueError('Каждой грани нужны минимум 3 разных номера вершин')
    if any(i<0 or i>=len(points) for face in faces for i in face):
        raise ValueError('Номер вершины в грани отсутствует в списке точек')
    edges=mesh_edges(faces)
    if any(len(adj)!=2 or adj[0][1:]!=adj[1][1:][::-1] for adj in edges.values()):
        raise ValueError('Нужна замкнутая сетка: каждое ребро входит в две грани с противоположным обходом')
    for vertex in range(len(points)):
        incident={f for f,face in enumerate(faces) if vertex in face}
        if len(incident)<3:
            raise ValueError('У каждой вершины должны сходиться хотя бы три грани')
        links={f:set() for f in incident}
        for (a,b),adj in edges.items():
            if vertex in (a,b):
                f,g=adj[0][0],adj[1][0];links[f].add(g);links[g].add(f)
        seen=set();pending=[next(iter(incident))]
        while pending:
            f=pending.pop()
            if f not in seen:seen.add(f);pending.extend(links[f]-seen)
        if seen!=incident or any(len(v)!=2 for v in links.values()):
            raise ValueError('Грани вокруг вершины должны образовывать один замкнутый веер')


def doo_sabin(points,faces):
    vertices=[];corners=[];new_faces=[]
    for face in faces:
        n=len(face);mapping={}
        for i,old in enumerate(face):
            weights=[(n+5)/(4*n) if i==j else (3+2*math.cos(2*math.pi*(i-j)/n))/(4*n) for j in range(n)]
            mapping[old]=len(vertices)
            vertices.append(tuple(sum(w*points[v][k] for w,v in zip(weights,face)) for k in range(3)))
        corners.append(mapping);new_faces.append([mapping[v] for v in face])
    around=[{} for p in points]
    for adj in mesh_edges(faces).values():
        f,a,b=adj[0];g=adj[1][0]
        new_faces.append([corners[f][b],corners[f][a],corners[g][a],corners[g][b]])
        around[a][g]=f;around[b][f]=g
    for vertex,links in enumerate(around):
        start=next(iter(links));f=start;face=[]
        while True:
            face.append(corners[f][vertex]);f=links[f]
            if f==start:break
        new_faces.append(face)
    return vertices,new_faces


def render(original,original_faces,vertices,faces,yaw,pitch,show_original=True,show_refined=True,title=''):
    yaw,pitch=math.radians(yaw),math.radians(pitch)
    center=average(original)
    def rotate(points):
        result=[]
        for p in points:
            x,y,z=[a-b for a,b in zip(p,center)]
            x,z=math.cos(yaw)*x+math.sin(yaw)*z,-math.sin(yaw)*x+math.cos(yaw)*z
            result.append((x, math.cos(pitch)*y-math.sin(pitch)*z))
        return result
    old=rotate(original);new=rotate(vertices)
    xmin,xmax=min(p[0] for p in old),max(p[0] for p in old)
    ymin,ymax=min(p[1] for p in old),max(p[1] for p in old)
    scale=min((W-120)/max(xmax-xmin,0.01),(H-120)/max(ymax-ymin,0.01))
    def screen(points):
        return [(W/2+scale*(x-(xmin+xmax)/2),H/2-scale*(y-(ymin+ymax)/2)) for x,y in points]
    image=Image.new('RGB',(W,H),'white');draw=ImageDraw.Draw(image)
    def draw_mesh(points,polygons,color,dots):
        for a,b in mesh_edges(polygons):draw.line((points[a],points[b]),fill=color,width=1)
        if dots:
            for x,y in points:draw.ellipse((x-2,y-2,x+2,y+2),fill=color)
    if show_original:draw_mesh(screen(old),original_faces,'gray',True)
    draw_mesh(screen(new),faces,'blue',show_refined)
    draw.text((12,10),title,font=FONT,fill='black')
    return image


def build():
    global img, mesh
    try:
        points=[tuple(map(float,line.split())) for line in coordinates.get('1.0','end').splitlines() if line.strip()]
        if not 4<=len(points)<=144 or any(len(p)!=3 for p in points):
            raise ValueError('Введите от 4 до 144 точек, по три координаты x y z')
        if not all(math.isfinite(v) and abs(v)<=10000 for p in points for v in p):
            raise ValueError('Координаты должны быть конечными числами от -10000 до 10000')
        depth=int(iterations.get());yaw=float(angle_x.get());pitch=float(angle_y.get())
        if not 0<=depth<=4 or not all(math.isfinite(v) for v in [yaw,pitch]):
            raise ValueError('Число разбиений от 0 до 4, углы должны быть конечными')
        mode=selector.current();log=[]
        if mode==0:
            rows,cols=int(row_entry.get()),int(col_entry.get())
            step=float(parameter.get())
            if not (2<=rows<=12 and 2<=cols<=12 and rows*cols==len(points)):
                raise ValueError('Массив от 2 x 2 до 12 x 12; число строк координат должно равняться произведению размеров')
            if not 0.05<=step<=1:
                raise ValueError('Шаг параметров от 0.05 до 1')
            divisions=math.ceil(1/step)*2**depth
            if divisions>128:raise ValueError('Слишком густая сетка: уменьшите число разбиений или увеличьте шаг')
            original_faces=[[i*cols+j,i*cols+j+1,(i+1)*cols+j+1,(i+1)*cols+j] for i in range(rows-1) for j in range(cols-1)]
            vertices,faces=bezier_mesh(points,rows,cols,divisions)
            log.append(f'Степени: {rows-1} и {cols-1}. Делений по каждому параметру: {divisions}; шаг {1/divisions:.6f}.')
            log.append(f'Точка при u=v=0.5: {bezier_point([points[i*cols:(i+1)*cols] for i in range(rows)],0.5,0.5)}')
        else:
            original_faces=[[int(v)-1 for v in line.split()] for line in face_input.get('1.0','end').splitlines() if line.strip()]
            if len(original_faces)>144:raise ValueError('Не более 144 исходных граней')
            check_mesh(points,original_faces)
            vertices,faces=points,original_faces
            for i in range(depth):
                previous=len(faces);vertices,faces=doo_sabin(vertices,faces)
                log.append(f'Шаг {i+1}: из {previous} граней получено {len(faces)}, точек {len(vertices)}.')
                log.append('Точки первой уточненной грани: '+ '; '.join(str(tuple(round(v,4) for v in vertices[j])) for j in faces[0]))
        img=render(points,original_faces,vertices,faces,yaw,pitch,show_original.get(),show_refined.get(),f'{names[mode]}. Разбиений: {depth}')
        mesh=("Bezier" if mode == 0 else "DooSabin", vertices, faces)
        picture.photo=ImageTk.PhotoImage(img);picture.config(image=picture.photo)
        details.delete('1.0','end');details.insert('1.0','\n'.join(log+[f'Результат: {len(vertices)} вершин, {len(faces)} граней.']))
    except ValueError as error:messagebox.showerror('Ошибка',str(error))


def example(event=None):
    mode=selector.current()
    points=cube if mode else [(i-1.5,j-1.5,1.8 if i in (1,2) and j in (1,2) else 0) for i in range(4) for j in range(4)]
    coordinates.delete('1.0','end');coordinates.insert('1.0','\n'.join(' '.join(map(str,p)) for p in points))
    face_input.delete('1.0','end')
    if mode:face_input.insert('1.0','\n'.join(' '.join(str(v+1) for v in face) for face in cube_faces))
    for entry,value in [(row_entry,4),(col_entry,4),(iterations,0)]:
        entry.delete(0,'end');entry.insert(0,str(value))
    build()


def step():
    try:
        n=int(iterations.get())
        if not 0<=n<4:raise ValueError('Для следующего шага задайте число от 0 до 3')
        iterations.delete(0,'end');iterations.insert(0,str(n+1));build()
    except ValueError as error:messagebox.showerror('Ошибка',str(error))


def export_obj():
    if mesh is not None:
        save_obj([mesh], folder)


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
    global selector, row_entry, col_entry, iterations, parameter, angle_x, angle_y
    global coordinates, face_input, picture, details, show_original, show_refined
    root=tk.Tk();root.title('Лабораторная работа 12. Вариант 33.')
    top=tk.Frame(root);top.pack(pady=5)
    selector=ttk.Combobox(top,values=names,state='readonly',width=25)
    selector.current(0);selector.pack(side=tk.LEFT,padx=4)
    entries=[]
    for label,value in [('Строк','4'),('Столбцов','4'),('Шаг u,v','0.25'),('Разбиений','0'),('Угол Y','25'),('Угол X','55')]:
        tk.Label(top,text=label).pack(side=tk.LEFT)
        entry=tk.Entry(top,width=5);entry.insert(0,value);entry.pack(side=tk.LEFT,padx=3);entries.append(entry)
    row_entry,col_entry,parameter,iterations,angle_x,angle_y=entries
    controls=tk.Frame(root);controls.pack()
    for text,command in [('Пример',example),('Построить',build),('Шаг',step),('PNG',save_img),('PBM',lambda: save_img(True))]:
        tk.Button(controls,text=text,command=command).pack(side=tk.LEFT,padx=4)
    tk.Button(controls,text='OBJ',command=export_obj).pack(side=tk.LEFT,padx=4)
    show_original=tk.BooleanVar(value=True);show_refined=tk.BooleanVar(value=True)
    for text,var in [('Исходные вершины',show_original),('Уточненные вершины',show_refined)]:
        tk.Checkbutton(controls,text=text,variable=var,command=build).pack(side=tk.LEFT)
    tk.Label(root,text='Слева точки x y z по строкам массива. Справа грани Ду-Сабина: номера точек с 1.').pack()
    fields=tk.Frame(root);fields.pack()
    coordinates=tk.Text(fields,width=56,height=5);coordinates.pack(side=tk.LEFT,padx=5)
    face_input=tk.Text(fields,width=40,height=5);face_input.pack(side=tk.LEFT,padx=5)
    picture=tk.Label(root);picture.pack(padx=5,pady=5)
    details=tk.Text(root,width=112,height=4);details.pack(padx=5,pady=4)
    selector.bind('<<ComboboxSelected>>',example)
    example();root.mainloop()


if __name__=='__main__':main()
