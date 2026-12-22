"""Portrait model in metres. CC0 MPFB topology and expression deltas."""
from pathlib import Path
import sys,json,math,random
import numpy as np
from collections import defaultdict
import bpy
from mathutils import Vector as V,Matrix,Quaternion,Euler
from mathutils.bvhtree import BVHTree
from math import cos,sin,pi,exp,tau
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'studio2'))
from world import mesh,item,shape,stage,headgear,key,mat,ASSET
SKIN='E7A27F';TOP='878DF0';HAIR='251F24';GUM='FF50AC'
def block(name,p,size,c,parent,form='ball',bevel=.002):
    return shape(name,p,size,c,form,parent,bevel=bevel)
def paint(ob,colors):
    data=ob.data
    attr=data.color_attributes.new(name='Albedo',type='FLOAT_COLOR',domain='POINT')
    attr.data.foreach_set('color',np.column_stack((colors,np.ones(len(colors)))).astype('f').ravel())
    m=ob.data.materials[0]
    if m.node_tree and not m.node_tree.nodes.get('Albedo'):
        n=m.node_tree.nodes.new('ShaderNodeVertexColor');n.layer_name='Albedo';n.name='Albedo'
        m.node_tree.links.new(n.outputs[0],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
def surface(ob,levels=1):
    m=ob.modifiers.new('Catmull Clark','SUBSURF')
    m.levels=levels;m.render_levels=2
    return ob
def spline(pts,n=7):
    p=np.array([pts[0],*pts,pts[-1]],float)
    u=np.arange(n)[:,None]/n
    return np.concatenate([.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u**2+(3*b-a-3*c+d)*u**3) for a,b,c,d in zip(p,p[1:],p[2:],p[3:])]+[p[-1:]])
def strand(verts,faces,pts,rad,sides=6,axis=(0,1,0)):
    pts=np.array(pts)
    d=np.gradient(pts,axis=0)
    def norm(v):return v/np.maximum(1e-10,np.linalg.norm(v,axis=1))[:,None]
    a=norm(np.cross(d,axis));b=norm(np.cross(d,a))
    theta=np.arange(sides)*tau/sides
    surf=pts[:,None,:]+(a[:,None,:]*np.cos(theta)[None,:,None]+b[:,None,:]*np.sin(theta)[None,:,None])*np.asarray(rad).reshape(-1,1,1)
    start=len(verts)
    verts.extend(surf.reshape(-1,3))
    for i in range(start,start+(len(pts)-1)*sides,sides):
        for j in range(sides):
            k=i+j;l=i+(j+1)%sides
            faces.append((k,l,l+sides,k+sides))
def cord(name,pts,r,color,par,axis=(0,1,0)):
    v=[];f=[]
    strand(v,f,spline(pts),r,10,axis)
    return mesh(name,(0,0,0),v,f,color,par)

def make():
    stage('Portrait')
    root=item('Alex | Root')
    rig=item('Alex | Body',bpy.data.armatures.new('Alex | Deform'),parent=root)
    rig.data.display_type='STICK'
    v=[];groups=defaultdict(list);faces=[]
    for line in (ASSET/'base.obj').read_text().splitlines():
        if line.startswith('g '):g=line.split()[1]
        if line.startswith('v '):v.append(line.split()[1:])
        if line.startswith('f '):
            face=[int(i.split('/')[0])-1 for i in line.split()[1:]]
            groups[g].extend(face)
            if g=='body':faces.append(face)
    v=np.asarray(v,float)
    t=np.loadtxt(ASSET/'caucasian-male-young.target.gz')
    v[t[:,0].astype(int)]+=t[:,1:]
    v=v[:,[0,2,1]]*[.1,-.1,.1]
    v[:,2]-=v[groups['joint-ground'],2].mean()
    initial=v.copy()
    x,y,z=v.T
    # Broaden the mandible, lift the tip and add cheek volume.
    G=lambda x:np.exp(-x*x)
    a=abs(x)
    head=np.clip((z-1.476)/.057,0,1)
    v[:,0]*=1+.077*head+.185*G((z-1.552)/.045)*G((y+.112)/.082)
    v[:,1]-=.006*G((z-1.539)/.023)*G(x/.039)*G((y+.143)/.042)+.005*G((z-1.604)/.021)*G((a-.044)/.023)*G((y+.14)/.042)
    v[:,2]+=.0035*G((z-1.601)/.015)*G(x/.02)*G((y+.17)/.024)
    def point(d):return v[groups[d['cube_name']] if 'cube_name' in d else d['vertex_indices']].mean(0)
    bones=json.loads((ASSET/'rig.mixamo.json').read_text())['bones']
    bpy.context.view_layer.objects.active=rig;rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n,d in bones.items():
        b=rig.data.edit_bones.new(n.split(':')[1]);b.head=point(d['head']);b.tail=point(d['tail'])
    for n,d in bones.items():
        if d['parent']:rig.data.edit_bones[n.split(':')[1]].parent=rig.data.edit_bones[d['parent'].split(':')[1]]
    bpy.ops.object.mode_set(mode='OBJECT')
    weights=json.loads((ASSET/'weights.mixamo.json').read_text())['weights']
    n=max(groups['body'])+1
    pts=v[:n].copy()
    raw=initial[:n]
    x,y,z=raw.T
    ob=mesh('Alex | Dermis',(0,0,0),pts,faces,SKIN,rig)
    ob['deform']=True
    colors=np.tile([.79,.413,.254],(n,1))
    def tone(c,m):
        colors[:]+=np.clip(m,0,1)[:,None]*(np.array(c)-colors)
    a=abs(x)
    front=np.clip((-y-.087)*25,0,1)
    tone([.96,.32,.226],front*.51*(G((a-.043)/.027)*G((z-1.609)/.018)+G(x/.024)*G((z-1.605)/.021)))
    tone([.28,.12,.085],front*.56*G((a-.031)/.025)*G((z-1.64)/.019))
    tone([.45,.28,.219],front*.4*G((z-1.554)/.041))
    tone([.56,.162,.137],front*np.clip(1.65-((z-1.571)/.009)**2-(a/.026)**2,0,1))
    tone([.106,.012,.019],(y>-.146)*(y<-.098)*(a<.023)*(abs(z-1.57)<.013))
    tone([.15,.044,.032],front*G((z-1.593)/.004)*G((a-.011)/.006))
    tree=BVHTree.FromPolygons(pts.tolist(),faces)
    rng=random.Random(3)
    for i,vert in enumerate(ob.data.vertices):
        if z[i]<1.50 or abs(x[i])>.11:continue
        normal=vert.normal
        if normal.length<.9:continue
        pos=vert.co+normal*.00028
        ao=0
        for _ in range(24):
            u=V((rng.gauss(0,1),rng.gauss(0,1),rng.gauss(0,1))).normalized()
            distance=tree.ray_cast(pos,(u+normal).normalized(),.035)[3]
            if distance:ao+=1-distance/.035
        colors[i]*=max(.26,1-ao/23.)
    # Matching knit underlay at the moving shoulder seams.
    tone([.16,.068,.053],.77*G((z-1.6445)/.0028)*G((a-.032)/.017)*front)
    colors[(z>1.322)&(z<1.504)&(a>.11)&(a<.223)]=[.247,.271,.875]
    paint(ob,colors)
    def bind(o,idx):
        for bone,entries in weights.items():
            group=o.vertex_groups.new(name=bone.split(':')[1])
            for i,w in entries:
                if i in idx:group.add([idx[i]],w,'REPLACE')
        mod=o.modifiers.new('Weighted skeleton','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
        o['deform']=True
        surface(o)
    ob.shape_key_add(name='Basis')
    def morph(name,delta):
        k=ob.shape_key_add(name=name,from_mix=False);k.value=0.
        k.data.foreach_set('co',(pts+delta).astype('f').ravel())
    for p in sorted((HERE/'expressions').glob('*.gz')):
        src=np.loadtxt(p);d=np.zeros_like(v)
        d[src[:,0].astype(int)]=src[:,[1,3,2]]*[.1077,-.1,.1]
        morph(p.stem,d[:n])
    for sign in [-1,1]:
        mass=G((x-.045*sign)/.023)*G((z-1.581)/.028)*G((y+.129)/.04)
        morph('Bolus '+str(sign),mass[:,None]*[.016*sign,-.006,.004])
    morph('Seal', (G(x/.025)*G((z-1.565)/.007)*G((y+.156)/.012))[:,None]*[0,-.0008,.0049])
    # Small lateral glide and depression, fading before the lip seal.
    mandible=G((z-1.538)/.034)*G(x/.063)*G((y+.143)/.055)*np.clip((1.571-z)/.016,0,1)
    morph('Masticate',mandible[:,None]*[-.003,.002,-.0068])
    morph('Swallow', (G(x/.025)*G((z-1.492)/.027)*G((y+.087)/.021))[:,None]*[0,-.009,.013])
    bind(ob,{i:i for i in range(n)})
    # A fitted garment shell follows the actual body weights.
    for tag,code in [('Crew neck',TOP),('Denim','242E4B'),('Shoes','302634')]:
        polys=[]
        for f in faces:
            X,Y,Z=pts[f].mean(0);X=abs(X)
            if tag=='Crew neck':
                if Z<.943 or Z>1.53 or (X>.211 and .76*(X-.19)-.66*(Z-1.4)>.152):continue
                if Z>1.452+.35*(Y+.024) and X<.086:continue
            elif tag=='Denim':
                if Z>1.002 or Z<.09 or X>.286:continue
            elif Z>.106:continue
            polys.append(f)
        ix=sorted({i for f in polys for i in f});remap={i:k for k,i in enumerate(ix)}
        p=pts[ix].copy()
        for j,i in enumerate(ix):
            p[j]+=np.array(ob.data.vertices[i].normal)*(.009 if tag=='Crew neck' else .006)
            if tag=='Crew neck' and abs(p[j,0])<.18:
                p[j,1]*=1.067
                if p[j,1]<-.06:p[j,1]-=.01*G((p[j,2]-1.18)/.11)
        if tag=='Crew neck':
            # Smooth and bind the open neckline to a continuous stitched collar.
            from collections import Counter
            edges=Counter(tuple(sorted((remap[a],remap[b]))) for face in polys for a,b in zip(face,face[1:]+face[:1]))
            boundary=set(k for e,total in edges.items() if total==1 for k in e if p[k,2]>1.385 and abs(p[k,0])<.12)
            for k in boundary:
                angle=math.atan2(p[k,0],-.025-p[k,1])
                p[k]=(.095*sin(angle),-.025-.099*cos(angle),1.467-.042*cos(angle))
            neck=headgear(rig,'Spine2','Neck ribbing')
            v0=[];f0=[]
            arc=np.linspace(0,2*pi,97)
            strand(v0,f0,list(zip(.095*np.sin(arc),-.025-.099*np.cos(arc),1.467-.042*np.cos(arc))),.005,10,(0,0,1))
            mesh('Binding',(0,0,0),v0,f0,TOP,neck)
            for j,(_,_,zz) in enumerate(p):
                if zz<.986:p[j,2]=.951+(zz-.949)*.28
        garment=mesh('Alex | '+tag,(0,0,0),p,[[remap[i] for i in f] for f in polys],code,rig)
        bind(garment,remap)
    for side,k in [('Right',-1),('Left',1)]:
        mount=headgear(rig,side+'Foot','Shoe mount')
        block('Upper',(k*.196,-.101,.061),(.138,.311,.112),'F7EEE2',mount,'box',.039)
        block('Outsole',(k*.196,-.101,.012),(.142,.315,.033),'6E73B7',mount,'box',.015)
        for j in range(4):
            block('Lace',(k*.196,-.103-.023*j,.117),(.093,.008,.005),'E2E9FF',mount,'box')
    skull=headgear(rig,'Head','Alex | Head mount')
    eyes=[];brows=[]
    for sign in [-1,1]:
        eye=item('Eye pivot',p=(.03158*sign,-.1300,1.640),parent=skull)
        eyes.append(eye)
        for name,r,pos,c in [('Sclera',(.034,.034,.034),(0,0,0),'F6EDE4'),('Iris',(.0135,.0032,.0135),(0,-.01615,0),'673616'),('Pupil',(.0075,.0017,.0075),(0,-.0174,0),'190E0E'),('Glint',(.0021,.001,.0021),(-.002,-.0183,.0026),'FFFFFF')]:
            surface(block(name,pos,r,c,eye))
        brow=item('Brow control',parent=skull)
        brows.append(brow)
        brows_mesh(brow,sign)
    groom(skull)
    # Teeth set back inside the mouth follow the lower jaw separately.
    lower=item('Mandible',parent=skull)
    for row in [0,1]:
        for i in range(-6,6):
            x=.0076*(i+.5)
            if abs(x)>.032:continue
            tooth=block('Incisor',(x,-.147+.006*row+23*x*x,1.5695-.012*row),(.00775+.0021*abs(x)/.03,.0054,.0104),'FFF5E4',lower if row else skull,'box',.0017)
            tooth.rotation_euler.z=math.atan(42*x)
    block('Mouth interior',(0,-.131,1.566),(.060,.014,.037),'410F1A',skull)
    return root,rig,ob,eyes,brows,lower,skull

def brows_mesh(brow,sign):
    rng=random.Random(78+sign)
    for color,count,rad in [('4F3933',185,.00088),('C3B8B3',118,.00032),('322426',110,.00038)]:
        verts=[];faces=[]
        for j in range(count):
            t=rng.random();x=.010+.041*t;tilt=rng.uniform(-.005,.005);base=rng.uniform(-.003,.003);depth=rng.uniform(-.0016,.0015)
            pts=[]
            for u in np.linspace(0,1,7):
                X=x+(.004+.01*t+tilt)*u
                z=1.657+base+.005*sin(t*pi)-.005*t*t+.004*(1-t)*sin(pi*u)+(u-.5)*(.011-.009*t-tilt*.36)+rng.uniform(-.00032,.00032)
                y=-.161+depth+.020*(X/.064)**3-.0016*sin(pi*u)-(.0009 if color=='C3B8B3' else 0)
                pts.append((X*sign,y,z))
            strand(verts,faces,pts,rad*np.linspace(1,.1,7),4)
        mesh('Salt and pepper',(0,0,0),verts,faces,color,brow)

def groom(skull):
    rng=random.Random(597)
    v=[];f=[]
    # Hairline recedes toward the temples and wraps around each ear.
    def scalp(a,t):
        A=abs(a)
        low=np.interp(A,[0,.63,.92,1.09,1.21,1.37,1.66,2.3,pi],[1.708,1.714,1.697,1.663,1.613,1.659,1.661,1.59,1.545])
        phi=math.acos(max(-.96,(low-1.657)/.121))*(1-t)
        return np.array([.089*sin(a)*sin(phi),-.050-.124*cos(a)*sin(phi),1.657+.121*cos(phi)])
    for i,a in enumerate(np.linspace(-pi,pi,120)):
        for j,t in enumerate(np.linspace(0,1,20)):
            v.append(scalp(a,t))
            if i*j:
                k=i*20+j;f.append((k-21,k-1,k,k-20))
    mesh('Swept hair | Foundation',(0,0,0),v,f,HAIR,skull)
    bundles=[]
    for sign in [-1,1]:
        for j in range(24):
            a=sign*(.83+j*.096)
            t=rng.uniform(.0,.19)
            pts=np.array([scalp(a+sign*u*.74,t+(.24+.09*cos(a))*sin(pi*u)+.1*u) for u in np.linspace(0,1,22)])
            bundles.append((pts,.006))
    for j in range(22):
        t=j/21
        p=[(.048,-.121+.108*t,1.697+.033*t),(.026,-.159+.122*t,1.731+.033*t),(-.019,-.162+.11*t,1.745+.033*t),(-.064,-.135+.089*t,1.727+.027*t),(-.079,-.079+.079*t,1.703+.011*t),(-.084,-.022+.049*t,1.679)]
        bundles.append((spline(p,5),.011))
    for j in range(20):
        t=j/19
        arc=[(.031,-.135+.17*t,1.735+.031*sin(pi*t)),(-.012,-.117+.17*t,1.774+.011*sin(pi*t)),(-.059,-.115+.17*t,1.746+.019*sin(pi*t)),(-.086,-.055+.109*t,1.704+.025*t),(-.082,-.03+.078*t,1.674)]
        bundles.append((spline(arc,6),.008))
    for j in range(15):
        t=j/14
        pts=[(.046,-.122+.09*t,1.707+.036*t),(.067,-.137+.096*t,1.714+.034*t),(.085,-.093+.07*t,1.689+.026*t),(.083,-.046+.05*t,1.662+.025*t)]
        bundles.append((spline(pts),.009))
    bundles.append((spline([(.038,-.145,1.721),(.008,-.163,1.726),(-.013,-.171,1.713),(-.024,-.173,1.689),(-.038,-.17,1.684),(-.046,-.165,1.691)],5),.0035))
    for c,number,width in [('261F23',1,1),('393134',10,.091),('5D5353',8,.039),('211A1E',10,.077)]:
        verts=[];faces=[]
        for pts,r in bundles:
            t=np.linspace(0,1,len(pts))
            for k in range(number):
                u=rng.random()*tau
                q=pts.copy()
                if number>1:
                    q+=r*np.column_stack((np.sin(u+t*2),np.cos(u+t*3),np.sin(u+t*4)))*(.83+rng.random()*.31)*(1-.66*t[:,None]**4)
                q[:,2]+=(.0065*np.sin(t*9+u)+.0012*np.cos(t*17+4*u))*np.sin(pi*t)
                if number>1:q[:,0]+=.0025*np.sin(u+11*t)
                strand(verts,faces,q,r*width*(.08+.88*np.sin(pi*t)**.52),9 if number==1 else 4,(.35,.58,1))
        mesh('Comb | '+c,(0,0,0),verts,faces,c,skull)
