"""Additional editable educational set templates and image-backed depth mesh."""
import math
from math import sin,cos,pi
from pathlib import Path
import numpy as np
import bpy
from PIL import Image
import world as w

def anatomy():
    bone='F7E6C5'
    for j in range(24):
        w.ball((0,.09,.66+.031*j),(.075,.074,.042),bone,name='Vertebra')
    w.ball((0,.06,1.55),(.23,.22,.27),bone,name='Cranium')
    w.shape('Jaw',(0,-.006,1.442),(.143,.128,.083),bone,bevel=.032)
    for sign in (-1,1):
        w.ball((.051*sign,-.044,1.549),(.066,.036,.063),'463C39',name='Socket')
        w.ball((.08*sign,0,.68),(.18,.115,.165),bone,name='Pelvis')
        w.beam((0,.06,1.33),(.228*sign,0,1.35),.035,bone,'Clavicle')
        for start,end in [((.22,0,1.34),(.296,0,1.03)),((.296,0,1.03),(.32,-.042,.78)),
                          ((.107,0,.623),(.121,-.013,.326)),((.121,-.013,.326),(.135,.01,.025))]:
            a=(start[0]*sign,*start[1:]);b=(end[0]*sign,*end[1:])
            w.beam(a,b,.035,bone,'Long bone')
            for p in (a,b):w.ball(p,(.062,.066,.066),bone,name='Epiphysis')
        for j in range(10):
            z=1.304-.034*j
            for i in range(9):
                def point(k):
                    return (sign*(.18-.002*(j-5)**2)*sin(k*.29),.122*cos(k*.29),z-.042*sin(k*.22))
                w.beam(point(i),point(i+1),.012,bone,'Rib')
        w.ball((sign*.095,-.014,1.146),(.153,.174,.295),'DB7D79',name='Lung')
        w.beam((0,0,1.32),(sign*.09,-.089,1.2),.027,'FFE6CF','Bronchus')
    w.beam((0,0,1.4),(0,0,1.32),.039,'EEE7DB','Trachea')
    w.ball((-.052,0,.911),(.211,.135,.121),'A5463B',name='Liver')
    heart=w.item('Heart | systole',p=(.03,-.138,1.091))
    for side in [-1,1]:
        w.ball((.024*side,0,.016),(.072,.068,.093),'C81F2F',heart,'Ventricle')
    w.ball((.014,.002,-.019),(.083,.069,.089),'CF2437',heart,'Apex')
    for i in (-1,1):w.beam((.015*i,0,.015),(.017*i,0,.095),.021,'E43128' if i==1 else '4E8EBF','Vessel',heart)
    return heart

def relief(path):
    image=Image.open(path).convert('RGB')
    image.thumbnail((146,160))
    nx,ny=image.size
    w.mat('8C91C5',.02,.38,4)
    xyz=[]
    pixels=np.array(image.convert('L'))/255.
    for y in range(ny):
        for x in range(nx):
            xyz.append(((x-nx/2)*min(2/nx,3.3/ny),-.27*pixels[y,x],1+(ny/2-y)*min(2/nx,3.3/ny)))
    quads=[]
    for i in range(ny-1):
        for j in range(nx-1):
            k=i*nx+j
            quads.append((k,k+nx,k+nx+1,k+1))
    obj=w.mesh('Image relief',(0,0,0),xyz,quads,'8C91C5')
    uv=obj.data.uv_layers.new(name='Source photograph')
    for loop in obj.data.loops:
        k=loop.vertex_index
        uv.data[loop.index].uv=((k%nx+.5)/nx,1-(k//nx+.5)/ny)
    tree=obj.data.materials[0].node_tree
    tex=tree.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(path))
    tree.links.new(tex.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])
    return obj

def extra(plan,out):
    places={}
    for row in plan:
        kind=row['kind']
        if kind not in ['lab','bedroom','hospital','historical','forest','vehicle','aircraft','anatomy','image','mountain','house','room']:continue
        if kind not in places:
            w.stage(kind)
            root=w.item('Set origin')
            anchor=400+65*len(places)
            rig=None; heart=None
            if kind=='anatomy':heart=anatomy()
            elif kind=='image':relief(out/'reference.png')
            else:
                w.environment(kind)
                rig=w.human(row.get('person','female')=='female',row.get('outfit','blue'))
            for ob in list(bpy.data.collections[kind].objects):
                if not ob.parent and ob!=root:ob.parent=root
            root.location.x=anchor
            places[kind]=(anchor,rig,heart)
        anchor,rig,heart=places[kind]
        w.stage(kind)
        a,b=row['start'],row['end']
        focus=(0,0,1.1)
        if kind=='anatomy':
            w.camera(row,(anchor,0,0),(-.55,-2,.97),focus,45,(.31,-1.16,1.33),focus)
            for f in range(a,b+1,2):
                k=1+.108*max(0,sin(2*pi*1.2*f/bpy.context.scene.render.fps))**3
                w.key(heart,f,scale=(k,k,k))
        elif kind=='image':
            w.camera(row,(anchor,0,0),(-1.25,-6,1.42),focus,46,(1.08,-5.42,1.22),focus)
        else:
            w.camera(row,(anchor,0,0),(-1.01,-3.6,1.48),focus,44,(.74,-3.28,1.13),focus)
            for j in range(17):
                t=j/16
                w.pose(rig,round(a+(b-a)*t),t,row.get('motion','float'),0,.18+.25*sin(t*pi),6*sin(t*4))
