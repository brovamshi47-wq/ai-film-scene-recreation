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

def marine(underwater):
    """A wave field or a submerged reef, with independently animated marine life."""
    import random
    rng=random.Random(179)
    if not underwater:
        plane,drops=w.water((0,0,.22))
        plane.scale=(4,4,1.6)
        for drop,*_ in drops:drop.hide_render=True
        for i in range(7):
            w.shape('Island',(i*1.5-5,6,-.1),(3,3,rng.uniform(.8,2.6)),'447769','cone')
        return plane
    w.shape('Seabed',(0,0,-.15),(15,15,.3),'BFBC8E')
    w.shape('Reef blue',(0,4,2),(15,.1,9),'076585')
    for i in range(40):
        x=rng.uniform(-4,4);y=rng.uniform(.4,3.3)
        w.ball((x,y,.11),(1,.65,.54),rng.choice(['4A6863','397E8D','396676']),name='Rock')
        for j in range(4):
            w.beam((x,y,.2),(x+.25*sin(j),y+.1*cos(j),rng.uniform(.35,1.16)),
                   .058,rng.choice(['EF7657','146D54','1EA699']),'Coral')
    fish=w.item('Reef fish')
    w.ball((0,0,0),(.59,.18,.3),'F5A623',fish,'Fish')
    for sign in (-1,1):
        w.ball((.185,.065*sign,.04),(.046,.028,.046),'112233',fish,'Eye')
        w.ball((-.29,0,sign*.053),(.16,.04,.17),'F35727',fish,'Tail')
    for x in [-.12,.014,.112]:
        w.ball((x,0,0),(.05,.184,.309-.3*abs(x)),'FFF1B3',fish,'Marking')
    return fish


def extra(plan,out):
    places={}
    for row in plan:
        kind=row['kind']
        if kind not in ['ocean','underwater','lab','bedroom','hospital','historical','forest','vehicle','aircraft','anatomy','image','mountain','house','room']:continue
        if kind not in places:
            w.stage(kind)
            root=w.item('Set origin')
            anchor=400+65*len(places)
            rig=None; heart=None
            if kind in ('ocean','underwater'):heart=marine(kind=='underwater')
            elif kind=='anatomy':heart=anatomy()
            elif kind=='image':relief(out/'reference.png')
            else:
                w.environment(kind)
                if kind not in ('vehicle','aircraft'):
                    rig=w.human(row.get('person','female')=='female',row.get('outfit','blue'))
                    if row.get('motion')=='sit':
                        w.shape('Seat',(0,.06,.335),(.44,.42,.074),'894C33')
                        for side in (-1,1):
                            w.beam((.174*side,0,.326),(.174*side,0,0),.057,'744231','Chair leg')
            for ob in list(bpy.data.collections[kind].objects):
                if not ob.parent and ob!=root:ob.parent=root
            root.location.x=anchor
            places[kind]=(anchor,rig,heart)
        anchor,rig,heart=places[kind]
        w.stage(kind)
        a,b=row['start'],row['end']
        focus=(0,0,1.1)
        if kind in ('ocean','underwater'):
            w.camera(row,(anchor,0,0),(-.44,-2.94,1.36),(0,0,.94),43,(.54,-2.71,1.07),(0,0,1.02))
            for j in range(17):
                f=round(a+(b-a)*j/16)
                if kind=='underwater':
                    w.key(heart,f,(-.54+j*.068,-.2,1.14+.08*sin(j*.76)),(0,.1*sin(j),.17*cos(2*j)))
                else:
                    for n,key in enumerate(list(heart.data.shape_keys.key_blocks)[1:]):
                        key.value=float(n==j%5)
                        key.keyframe_insert(data_path='value',frame=f)
        elif kind in ('vehicle','aircraft'):
            if kind=='aircraft':
                w.camera(row,(anchor,0,0),(6,-6,4.5),(0,1,1.32),36,(2.9,-6.7,3.8),(0,1,1.32))
            else:
                w.camera(row,(anchor,0,0),(4,-7,3.4),(0,1,.9),43,(-1,-6.6,2.9),(0,1,.93))
        elif kind=='anatomy':
            w.camera(row,(anchor,0,0),(-.55,-2,.97),focus,45,(.31,-1.16,1.33),focus)
            for f in range(a,b+1,2):
                k=1+.108*max(0,sin(2*pi*1.2*f/bpy.context.scene.render.fps))**3
                w.key(heart,f,scale=(k,k,k))
        elif kind=='image':
            w.camera(row,(anchor,0,0),(-1.25,-6,1.42),focus,46,(1.08,-5.42,1.22),focus)
        else:
            lens=32 if kind in ('historical','house','hospital','bedroom','lab') else 40
            w.camera(row,(anchor,0,0),(-1.01,-3.6,1.48),focus,lens,(.74,-3.28,1.13),focus)
            for j in range(17):
                t=j/16
                w.pose(rig,round(a+(b-a)*t),t,row.get('motion','float'),0,.18+.25*sin(t*pi),6*sin(t*4))
