"""Original sets and animation controls for Blender 5, in meters."""
from math import pi,sin,cos,radians as rad
import math,random,json
from pathlib import Path
from collections import defaultdict
import numpy as np
import bpy,bmesh
from mathutils import Vector,Matrix,Quaternion

DIR=Path(__file__).resolve().parent
ASSET=DIR/'assets'
STAGE=''
MATS={}
def mat(code,gloss=.03,emit=0,mode=0):
    if code in MATS: return MATS[code]
    color=[(int(code[i:i+2],16)/255)**2.2 for i in (0,2,4)]+[1.]
    m=bpy.data.materials.new(code)
    m.diffuse_color=color
    m['gloss']=gloss
    m['emission']=float(emit)
    m['mode']=mode
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=color
    p.inputs['Emission Color'].default_value=color
    p.inputs['Emission Strength'].default_value=emit
    p.inputs['Roughness'].default_value=max(.08,.64-gloss*.52)
    MATS[code]=m
    return m

def stage(name):
    global STAGE
    STAGE=name
    if name not in bpy.data.collections:
        bpy.context.scene.collection.children.link(bpy.data.collections.new(name))

def item(name,data=None,p=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,data)
    bpy.data.collections[STAGE].objects.link(o)
    o['stage']=STAGE
    if parent:o.parent=parent
    o.location=p
    if data is None:o.empty_display_size=.1
    return o

def mesh(name,p,vertices,faces,color,parent=None,smooth=True):
    data=bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces)
    data.update()
    data.materials.append(mat(color))
    if smooth: data.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    return item(name,data,p,parent)

def shape(name,p,size,color,form='box',parent=None,rot=(0,0,0),bevel=.015):
    data=bpy.data.meshes.new(name)
    bm=bmesh.new()
    if form=='ball':
        bmesh.ops.create_uvsphere(bm,u_segments=24,v_segments=16,radius=.5)
    elif form=='box':
        bmesh.ops.create_cube(bm,size=1)
    else:
        bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=32,radius1=.5,radius2=.5 if form=='can' else .04,depth=1)
    bmesh.ops.scale(bm,vec=Vector(size),verts=list(bm.verts))
    if form!='ball' and bevel:
        bmesh.ops.bevel(bm,geom=list(bm.edges),offset=min(bevel,min(size)*.2),segments=3,affect='EDGES',clamp_overlap=True)
    for f in bm.faces:f.smooth=form=='ball' or (form!='box' and len(f.verts)==4)
    bm.to_mesh(data)
    bm.free()
    data.materials.append(mat(color))
    o=item(name,data,p,parent)
    o.rotation_euler=rot
    return o

def ball(p,size,color,parent=None,name='Sphere'):
    return shape(name,p,size,color,'ball',parent)

def beam(a,b,width,color,name='Bar',parent=None):
    a,b=Vector(a),Vector(b)
    o=shape(name,(a+b)*.5,(width,width,(a-b).length),color,'can',parent,bevel=0)
    o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
    return o

def key(o,f,p=None,r=None,scale=None):
    for attr,value in (('location',p),('rotation_euler',r),('scale',scale)):
        if value is not None:
            setattr(o,attr,value)
            o.keyframe_insert(data_path=attr,frame=f)

def headgear(rig,bone,name):
    b=rig.data.bones[bone]
    obj=item(name,parent=rig)
    obj.parent_type='BONE'
    obj.parent_bone=bone
    obj.matrix_parent_inverse=(b.matrix_local @ Matrix.Translation((0,b.length,0))).inverted()
    return obj

def human(female=True,outfit='coral'):
    label='Mira' if female else 'Arun'
    root=item(label+' | trajectory')
    rig=item(label+' | FK',bpy.data.armatures.new(label),parent=root)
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
    gender='female' if female else 'male'
    t=np.loadtxt(ASSET/f'caucasian-{gender}-young.target.gz')
    v[t[:,0].astype(int)]+=t[:,1:]
    v=v[:,[0,2,1]]*[.1,-.1,.1]
    v[:,2]-=v[groups['joint-ground'],2].mean()
    joints=lambda key:v[groups[key]].mean(0)
    def point(data):
        return joints(data['cube_name']) if 'cube_name' in data else v[data['vertex_indices']].mean(0)
    rig_data=json.loads((ASSET/'rig.mixamo.json').read_text())['bones']
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bones=rig.data.edit_bones
    for n,data in rig_data.items():
        b=bones.new(n.split(':')[1]); b.head=point(data['head']);b.tail=point(data['tail'])
    for n,data in rig_data.items():
        if data['parent']:bones[n.split(':')[1]].parent=bones[data['parent'].split(':')[1]]
    bpy.ops.object.mode_set(mode='OBJECT')
    weights=json.loads((ASSET/'weights.mixamo.json').read_text())['weights']
    eye=joints('joint-l-eye')
    neck=rig.data.bones['Neck'].head_local.z
    hip=joints('joint-pelvis')[2]
    shoulder=joints('joint-l-shoulder')
    elbow=joints('joint-l-elbow')
    wrist=joints('joint-l-hand')
    head=headgear(rig,'Head','Head accessories')
    skin='C98159' if female else 'AA654A'
    hair='271829'
    shirt={'coral':'F24F35','blue':'2367AE','lab':'E8F3FF','green':'13897B'}.get(outfit,'ED7537')
    pants='1C2D48'
    assigned=defaultdict(list)
    colors={'Skin':skin,'Hair':hair,'Shirt':shirt,'Trousers':pants,'Lips':'9D4541','Shoes':'F4EEE6','Sole':'15243C','Belt':'304764'}
    for face in faces:
        x,y,z=v[face].mean(0)
        x=abs(x)
        region='Skin'
        if z<.105:region='Shoes' if z>.027 else 'Sole'
        elif z<hip+.068 and x<wrist[0]-.082:region='Trousers' if z<hip+.038 else 'Belt'
        elif z<neck-.01 and x<elbow[0]-.014 and z>hip+.038:region='Shirt'
        elif -.074<z-eye[2]<-.05 and y<eye[1]-.026 and (x/.023)**2+((z-eye[2]+.062)/.008)**2<1:region='Lips'
        if z>eye[2]+.063+(eye[1]-y)*.68 and z>eye[2]-.056:region='Hair'
        if region=='Shirt' and x<.112 and z<1.31*shoulder[2]/1.274:continue
        assigned[region].append(face)
    # Tailored warm-up jacket over the ribcage, with ribbing, seams and a zipper.
    torso=headgear(rig,'Spine1','Jacket control')
    h=shoulder[2]/1.274
    profile=[(.852,.173,.138,-.038),(.878,.179,.138,-.039),(.895,.168,.14,-.044),
             (.95,.164,.135,-.05),(1.04,.155,.128,-.055),(1.10,.16,.128,-.054),
             (1.17,.168,.133,-.052),(1.235,.18,.124,-.037),(1.286,.17,.113,-.026),
             (1.32,.151,.091,-.02),(1.35,.086,.085,-.018),(1.375,.082,.078,-.02)]
    n=40
    seam=[]
    for i,(z,w,d,y) in enumerate(profile):
        seam.append((0,(y-d-.003)*h,z*h))
        if i==0:continue
        points=[]
        for Z,W,D,Y in profile[i-1:i+1]:
            for j in range(n):
                u=2*pi*j/n
                points.append((W*sin(u)*h,(Y-D*cos(u))*h,Z*h))
        color='A12E27' if i in (1,11) and outfit=='coral' else shirt
        if i in (1,11):
            mesh('Jacket trim', (0,0,0),points,[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)],color,torso)
        if i==2:panels=points[:n]
        if 2<=i<=10:panels+=points[n:]
        if i==10:
            mesh('Fitted jacket',(0,0,0),panels,[(k+j,k+(j+1)%n,k+n+(j+1)%n,k+n+j) for k in range(0,len(panels)-n,n) for j in range(n)],shirt,torso)
        beam(seam[i-1],seam[i],.006,'FFC796','Zipper',torso)
    shape('Zipper pull',(0,-.104*h,1.343*h),(.015,.016,.042),'FDE7C9',parent=torso)
    for side,sign in [('Left',1),('Right',-1)]:
        arm=headgear(rig,side+'Arm','Sleeve control')
        a=Vector((sign*shoulder[0],shoulder[1],shoulder[2]))
        e=Vector((sign*elbow[0],elbow[1],elbow[2]))
        ball(a,(.135*h,.149*h,.14*h),shirt,arm,'Shoulder')
        beam(a,a.lerp(e,.89),.139*h,shirt,'Sleeve',arm)
        beam(a.lerp(e,.68),a.lerp(e,.8),.142*h,'FFE5B6','Band',arm)
        beam(a.lerp(e,.89),a.lerp(e,.99),.137*h,'1B354B','Cuff',arm)
    shape('Team patch',(.088*h,-.156*h,1.196*h),(.052,.013,.036),'1E3343',parent=torso,rot=(0,0,.39))
    shape('Team patch stripe',(.088*h,-.164*h,1.2*h),(.038,.008,.009),'FDE7C9',parent=torso,rot=(0,.13,.39))

    for tag,polys in assigned.items():
        ix=sorted(set(i for face in polys for i in face))
        remap={idx:i for i,idx in enumerate(ix)}
        pts=v[ix].copy()
        # Thicken the tailored panels, keep clothes continuous over the waist.
        if tag in ('Trousers','Belt','Shirt'):
            for i,(x,y,z) in enumerate(pts):
                if abs(x)<.21:
                    pts[i,1]=(y+.016)*1.06-.016
                    if tag=='Shirt':pts[i,1]=y*.65
                    if hip-.21<z<hip+.04 and abs(x)<.072 and y<-.04:pts[i,1]=-.121
        if tag=='Shoes':pts[:,1]*=1.05
        ob=mesh(label+' | '+tag,(0,0,0),pts,[[remap[x] for x in poly] for poly in polys],colors[tag],rig)
        ob['deform']=True
        for bone,entries in weights.items():
            group=ob.vertex_groups.new(name=bone.split(':')[1])
            for index,w in entries:
                if index in remap:group.add([remap[index]],w,'REPLACE')
        if tag in ('Lips','Skin'):
            ob.shape_key_add(name='Basis')
            jaw=ob.shape_key_add(name='Jaw opening')
            smile=ob.shape_key_add(name='Smile')
            for i,(x,y,z) in enumerate(pts):
                dz=z-eye[2]
                if abs(x)<.043 and y<eye[1]-.013 and -.107<dz<-.051:
                    jaw.data[i].co.z-=.012*min(1,max(0,(-dz-.061)*200))
                    smile.data[i].co.z+=.005*min(1,abs(x)/.025)*max(0,1-abs(dz+.063)/.018)
        mod=ob.modifiers.new('Weighted skin','ARMATURE')
        mod.object=rig
    # Eyes, brows and lashes follow the head. Gaze and lids have independent keys.
    eyes=[];brows=[]
    for sign in [-1,1]:
        a,b,c=eye
        a*=sign
        pivot=item('Eye control',p=(a,b-.005,c),parent=head)
        eyes.append(pivot)
        ball((0,0,0),(.025,.026,.024),'F9ECE0',pivot,'Sclera')
        ball((0,-.0122,.0004),(.012,.003,.012),'54352A',pivot,'Iris')
        ball((0,-.0138,.0005),(.006,.0015,.006),'11111D',pivot,'Pupil')
        ball((-.002,-.0148,.002),(.002,.001,.002),'FFFFFF',pivot,'Catchlight')
        brow=ball((a,b-.023,c+.019),(.034,.005,.0045),hair,head,'Eyebrow')
        brow.rotation_euler.y=.11*sign
        brows.append(brow)
        ball((sign*.074,b+.072,c-.028),(.012,.014,.018),'FFCD67',head,'Earring')
    top=v[:13380,2].max()
    ball((0,eye[1]+.084,top-.059),(.184,.211,.154),hair,head,'Hair cap')
    ball((0,eye[1]+.135,top-.113),(.174,.137,.199),hair,head,'Hair back')
    for sign in [-1,1]:
        ball((.073*sign,eye[1]+.038,top-.082),(.036,.094,.131),hair,head,'Temple hair')
    if female:
        ball((0,eye[1]+.185,top-.045),(.127,.139,.129),hair,head,'Hair bun')
        ball((0,eye[1]+.165,top-.049),(.138,.04,.121),'F3B333',head,'Hair tie')
    for side in ['Left','Right']:
        boot=headgear(rig,side+'Foot','Trainer mount')
        x,y,z=joints('joint-'+side[0].lower()+'-ankle')
        shape('Sneaker',(x,y-.046,.058),(.122,.272,.091),'E8E8EA',parent=boot,bevel=.04)
        shape('Runner sole',(x,y-.046,.015),(.127,.278,.036),'213751',parent=boot)
        shape('Toe band',(x,y-.158,.071),(.123,.033,.053),'FFAC22',parent=boot)
    return root,rig,eyes,brows

def joint(rig,name,angles,f):
    b=rig.pose.bones[name]
    rot=b.bone.matrix_local.to_quaternion()
    from mathutils import Euler
    q=Euler(tuple(rad(v) for v in angles)).to_quaternion()
    b.rotation_quaternion=rot.inverted()@q@rot
    b.keyframe_insert(data_path='rotation_quaternion',frame=f)

def pose(actor,f,t,move='float',rise=0,gesture=0,turn=0):
    root,rig,eyes,brows=actor
    gait=sin(t*math.tau*2)
    running=move=='run'
    walk=move in ('walk','run')
    sit=move=='sit'
    up=sin(t*pi)
    if move=='jump':rise=.58*4*t*(1-t)
    if move=='fall':rise=.8*(1-t*t)
    key(root,f,(0,0,rise+(.04*abs(gait) if walk else 0)-(.39 if sit else 0)),(0,0,rad(turn)))
    joint(rig,'Spine1',(-5 if running else 2*up,2*up,gesture*6),f)
    joint(rig,'Head',(-6+13*gesture,-4*up,8*sin(t*4)+gesture*9),f)
    for i,(side,sign) in enumerate([('Left',1),('Right',-1)]):
        wave=gait*sign
        arm=28-gesture*32-4*up*sign
        joint(rig,side+'Arm',(-16*wave if walk else -7,sign*arm,-sign*6),f)
        joint(rig,side+'ForeArm',(-22 if running else -9-gesture*19,sign*4,sign*14),f)
        joint(rig,side+'UpLeg',(-83 if sit else (-wave*(36 if running else 23) if walk else -3*gesture),sign*4,0),f)
        joint(rig,side+'Leg',(85 if sit else max(0,wave)*54 if walk else 6*gesture,0,0),f)
        for finger in ('Index','Middle','Ring','Pinky'):
            for part in [1,2,3]:
                joint(rig,side+'Hand'+finger+str(part),(-5-6*gesture,0,-sign*4),f)
        eyes[i].rotation_euler.z=rad(8*sin(5*t))
        eyes[i].keyframe_insert(data_path='rotation_euler',frame=f)
        eyes[i].scale.z=.1 if abs(t-.375)<.015 else 1
        eyes[i].keyframe_insert(data_path='scale',frame=f)
        brows[i].rotation_euler.y=sign*(.11+.15*gesture)
        brows[i].keyframe_insert(data_path='rotation_euler',frame=f)

def environment(kind,seed=77):
    rng=random.Random(seed)
    if kind in ('room','bedroom','house','hospital','lab','historical'):
        shape('Oak floor',(0,0,-.108),(8,9,.14),'B49779')
        shape('Wall',(0,3,1.68),(8,.12,3.7),'9BBABE' if kind!='historical' else 'CC9770')
        for i in range(9):
            shape('Parquet',(0,-4+i,-.035),(8,.006,.005),'775538',bevel=0)
        for x in (-2.35,2.35):
            shape('Window',(x,2.92,1.82),(2,.08,2.27),'A6E8FF')
            for dx in (-1,0,1):
                shape('Mullion',(x+dx,2.85,1.82),(.08,.1,2.4),'EFF4EB')
            shape('Sill',(x,2.8,.67),(2.21,.25,.09),'FFFFFF')
        if kind in ('hospital','bedroom','house'):
            shape('Bed',(1.4,1.54,.41),(1.62,2.18,.52),'EEE7DB',bevel=.12)
            shape('Duvet',(1.4,1.21,.68),(1.67,1.61,.24),'469897')
            ball((1.4,2.3,.72),(1.12,.62,.27),'EFF4EB')
        if kind in ('hospital','lab'):
            for size in [(.18,.11,.57),(.57,.11,.18)]:shape('Medical sign',(-.72,2.87,2.26),size,'D94437')
            for i in range(6): shape('Vial',(-1.35+i*.11,1.42,1.12),(.09,.09,.32),'159EAA','can')
            shape('Bench',(-1.12,1.5,.49),(1.5,.94,.94),'EFF4EB')
        if kind=='historical':
            for i in (-1,1):
                shape('Column',(1.02*i,.8,1.62),(.49,.49,3.27),'EFE2BC','can')
                shape('Capital',(1.02*i,.8,3.2),(.79,.79,.27),'F1D7AB')
        return
    forest=kind in ('forest','mountain')
    shape('Ground',(0,2,-.082),(50,48,.13),'549574' if forest else 'A3ACAA')
    if not forest:
        for x in range(-5,6):shape('Paving joint',(x*.8,1,-.012),(.008,12,.007),'6F797B',bevel=0)
        for i in range(-4,6):shape('Paving joint',(0,i*.8,-.011),(13,.008,.007),'6F797B',bevel=0)
    for i in range(15):
        x=rng.uniform(-16,16); y=rng.uniform(8,21);h=rng.uniform(3,11)
        if forest:
            shape('Peak',(x,y,1),(8,9,h),'607D84','cone')
        else:
            color=rng.choice(['6689A1','D0B7A2','B2BBC2','9CB9BF','D67E62'])
            shape('Tower',(x,y,h*.5),(1.78,2,h),color)
            for j in range(int(h/.76)):
                shape('Window band',(x,y-1.02,.57+j*.76),(1.52,.05,.38),'2E526A',bevel=0)
    for i in range(14 if forest else 7):
        x=(-1 if i%2 else 1)*rng.uniform(.98,4.5)
        y=rng.uniform(2.4,6)
        h=rng.uniform(1.48,2.67)
        beam((x,y,0),(x,y,h),.139,'624539','Tree')
        for j in range(9):
            a=j*2.4
            ball((x+.51*cos(a),y+.42*sin(a),h+rng.uniform(-.11,.67)),(.89,.93,.92),rng.choice(['2D705A','47934D','8AA839']),name='Canopy')
    if not forest:
        shape('Planter',(0,3.1,.16),(13,.56,.39),'DED9C8')
        shape('Hedge',(0,3.2,.54),(13,.53,.59),'307759',bevel=.14)
    if kind=='vehicle':
        shape('Cabin',(0,1,.72),(2.8,1.12,.65),'E14634',bevel=.15)
        shape('Glass',(0,1,1.15),(1.62,1.06,.54),'285267',bevel=.23)
        shape('Roof',(0,1,1.421),(1.45,1.04,.06),'E14634')
        for sign in (-1,1):
            shape('Pillar',(.21,1+sign*.531,1.22),(.065,.053,.42),'242431')
            for x in (-.9,.9):
                shape('Wheel',(x,1+sign*.53,.34),(.68,.68,.22),'182430','can',rot=(pi/2,0,0))
                shape('Alloy',(x,1+sign*.65,.34),(.37,.37,.03),'9BABB3','can',rot=(pi/2,0,0))
            shape('Headlight',(1.401,1+.32*sign,.75),(.03,.32,.11),'FFF8DA')
    if kind=='aircraft':
        fuselage=item('Airplane',p=(0,1,1.32))
        ball((0,0,0),(3.6,.54,.58),'EBF2F8',fuselage,'Fuselage')
        ball((.78,0,.183),(.83,.42,.33),'24455C',fuselage,'Cockpit')
        for sign in (-1,1):
            shape('Wing',(0,1.03*sign,0),(.62,2.12,.092),'E3EAF1',parent=fuselage,rot=(0,0,sign*.18))
            ball((.16,.86*sign,-.16),(.79,.31,.31),'CC4E32',fuselage,'Engine')
            shape('Intake',(.5,.86*sign,-.16),(.24,.24,.09),'213041','can',fuselage,(0,pi/2,0))
            shape('Stabilizer',(-1.36,sign*.38,.12),(.32,.79,.063),'EE6A34',parent=fuselage)
            for j in range(6):
                ball((.39-.16*j,.25*sign,.082),(.088,.042,.084),'24455C',fuselage,'Porthole')
        shape('Tail',(-1.33,0,.36),(.42,.08,.73),'F78D22',parent=fuselage,rot=(0,-.4,0))

def globe(center):
    mat('234E96',0,0,1)
    root=item('Planet spin',p=center)
    earth=ball((0,0,0),(4,4,4),'234E96',root,'Earth')
    mesh0=earth.data
    bm=bmesh.new()
    bmesh.ops.create_uvsphere(bm,u_segments=96,v_segments=64,radius=2,calc_uvs=True)
    for f in bm.faces:f.smooth=True
    bm.to_mesh(mesh0);bm.free()
    shader=mesh0.materials[0].node_tree
    tex=shader.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(OUTPUT/'earth.png'))
    shader.links.new(tex.outputs[0],shader.nodes['Principled BSDF'].inputs['Base Color'])
    for j in range(80):
        a=j*pi/40
        beam((2.026*sin(a),-2.026*cos(a),0),(2.026*sin(a+.052),-2.026*cos(a+.052),0),.015,'FFE096','Equator',root)
    return root

def water(center):
    mat('0D91BE',.88,0,2)
    mat('59DDF9',1,.15,2)
    n=74
    vertices=[((i/n-.5)*5,(j/n-.5)*5,0) for j in range(n+1) for i in range(n+1)]
    faces=[]
    for j in range(n):
        for i in range(n):
            k=j*(n+1)+i
            faces.append((k,k+1,k+n+2,k+n+1))
    plane=mesh('Water | traveling ripples',center,vertices,faces,'0D91BE')
    plane['deform']=True
    plane.shape_key_add(name='Rest')
    for j in range(5):
        keydata=plane.shape_key_add(name='Wave %d'%j)
        for i,(x,y,z) in enumerate(vertices):
            rho=math.hypot(x,y)
            keydata.data[i].co.z=.052*sin(19*rho-j*1.7)/(1+rho)+.025*cos(8*x+4*y-j)+.033*sin(3*y+2*j)
    drops=[]
    rng=random.Random(734)
    for i in range(71):
        radius=rng.uniform(.008,.083) if i else .178
        p=rng.uniform(0,2*pi)
        v=rng.uniform(.11,.63)
        o=ball(center,(radius,radius,radius),'59DDF9',name='Free droplet')
        drops.append((o,v*cos(p),v*sin(p),rng.uniform(.51,1.63)))
    return plane,drops

def camera(shot,center,pos,target,lens,endpos,endtarget,roll=0):
    name='%03d '%shot['start']+shot['kind']
    d=bpy.data.cameras.new(name)
    d.sensor_fit='VERTICAL';d.sensor_height=36;d.lens=lens;d.clip_end=48
    cam=item(name,d)
    cam['center']=center
    cam['haze']=.048 if STAGE=='city' else 0.
    if STAGE=='orbit':cam['sun']=(-.68,-.37,.61)
    if shot.get('pan'):
        endpos=(endpos[0]+max(-.6,min(.6,shot['pan']/40)),*endpos[1:])
    for f,eye,to,slope in [(shot['start'],pos,target,roll),(shot['end'],endpos,endtarget,-roll*.32)]:
        cam.location=Vector(eye)+Vector(center)
        cam.rotation_euler=(Vector(to)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        cam.rotation_euler.rotate_axis('Z',rad(slope))
        key(cam,f,cam.location,cam.rotation_euler)
    s=bpy.context.scene
    s.timeline_markers.new(name,frame=shot['start']).camera=cam
    if not s.camera:s.camera=cam
    return cam

def build(out,plan,width,height,fps):
    global OUTPUT
    OUTPUT=out
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='CYCLES'
    s.cycles.samples=5;s.cycles.use_denoising=False
    s.render.fps=fps;s.frame_end=plan[-1]['end']
    s.render.resolution_x=width;s.render.resolution_y=height;s.render.resolution_percentage=100
    s.view_settings.view_transform='AgX'
    s.world=bpy.data.worlds.new('Sky')
    s.world.color=(.27,.38,.53)
    stage('city')
    light=bpy.data.lights.new('Afternoon sun','SUN')
    light.energy=3.6;light.angle=.068
    sun=item('Keylight',light)
    sun.rotation_euler=Vector((-.62,-.46,.85)).to_track_quat('Z','Y').to_euler()
    environment('city')
    actor=human(plan[0].get('person','female')=='female',plan[0].get('outfit','coral'))
    mat('FFB325',.23,.21)
    prop=ball((0,0,0),(.195,.195,.195),'FFB325',name='Ball')
    for j in range(3):
        ball((0,0,0),(.197,.197,.007),'E5E1C8',prop,'Inset').rotation_euler.y=pi*j/3
    stage('orbit')
    planet=globe((100,0,0))
    stage('scale')
    room=item('Studio',p=(200,0,0))
    shape('Polished wood',(200,0,-.079),(8,10,.16),'A17454')
    for i in range(-10,11):shape('Slat',(200+i*.23,0,.002),(.004,7,.003),'785137',bevel=0)
    shape('Scale',(200,0,.032),(.68,.74,.064),'25374B',bevel=.067)
    shape('Display',(200,-.251,.067),(.281,.14,.008),'0C1826')
    mat('61F8FD',.1,1.6)
    for i in range(3):
        x=199.923+.077*i
        for sign in [-1,1]:
            shape('LED',(x+sign*.024,-.25,.073),(.009,.087,.006),'61F8FD')
            shape('LED',(x,-.25+sign*.043,.073),(.049,.009,.006),'61F8FD')
    ball((200.039,-.305,.074),(.015,.015,.015),'61F8FD')
    for x in [199.847,200.153]:
        shape('Trainer sole',(x,0,.114),(.18,.343,.1),'15243C',bevel=.044)
        shape('Running shoe',(x,0,.172),(.17,.337,.112),'F6F1E5',bevel=.06)
        shape('Trouser',(x,.073,.617),(.158,.161,.887),'1C2D48','can')
        for j in range(4):shape('Laces',(x,-.05+j*.025,.234),(.115,.012,.014),'A6B0BC')
    stage('water')
    pool,drops=water((300,0,0))
    for j in range(13):
        shape('Pool tile',(298.2+j*.3,2.44,.075),(.292,.18,.24),'0E86A8')
        ball((298+j*.39,3.5,.31),(.8,.6,.71+.37*sin(j)),['326F60','64A477'][j%2],name='Background')
    shape('Pool ledge',(300,2.39,.245),(5,.31,.098),'FAEBC9')
    for row in plan:
        a,b=row['start'],row['end']
        kind=row['kind']
        if kind in ('ocean','underwater','lab','bedroom','hospital','historical','forest','vehicle','aircraft','anatomy','image','mountain','house','room'): continue
        if kind in ('spin','globe','path'):
            stage('orbit')
            wide=kind=='globe'
            camera(row,(100,0,0),(1.2,-10.7,2.2) if wide else (-2,-6.8,1.4),(0,0,.19),46,
                   (-.6,-8.9,.3) if wide else (1.6,-7.7,.18),(0,0,.3),-10 if wide else 3)
            if kind=='path':
                cam=bpy.data.objects['%03d '%a+kind]
                cam.data.lens=74
                for f,x in [(a,-1.6),(b,1.8)]:
                    pos=Vector((x,-5.9,.98))
                    key(cam,f,Vector((100,0,0))+pos,(Vector((0,0,-.24))-pos).to_track_quat('-Z','Y').to_euler())
            key(planet,a,r=(0,0,-.38+a*.004))
            key(planet,b,r=(0,0,.32+a*.004))
        elif kind=='scale':
            stage('scale')
            camera(row,(200,0,0),(.29,-.69,1.39),(0,-.11,.1),48,(-.08,-.55,.99),(0,-.17,.1),-5)
        elif kind=='water':
            stage('water')
            camera(row,(300,0,0),(-.68,-1.9,.93),(0,0,.49),42,(.69,-1.64,.61),(0,0,.55),-4)
            for q in range(9):
                t=q/8; f=round(a+(b-a)*t)
                for j in range(5):
                    block=pool.data.shape_keys.key_blocks[j+1]
                    block.value=float(j==q%5);block.keyframe_insert(data_path='value',frame=f)
                for j,(drop,x,y,z) in enumerate(drops):
                    r=.12+.69*t
                    key(drop,f,(300+x*r,y*r,.015+z*(.13+.63*t)),scale=(1,1,1+.24*sin(t*11+j)))
        else:
            stage('city')
            if kind=='gap':
                camera(row,(0,0,0),(-.42,-1.73,.35),(0,0,.33),58,(-.29,-1.72,.45),(0,0,.42),2)
            elif kind=='park' and row.get('motion','float')=='float':
                camera(row,(0,0,0),(.39,-1.76,1.38),(0,0,1.26),51,(-.15,-1.49,1.53),(0,0,1.29),-4)
            elif kind=='return':
                camera(row,(0,0,0),(-1.7,-3.64,1.42),(0,0,.94),46,(.3,-3.25,1.2),(0,0,.87),3)
            else:
                camera(row,(0,0,0),(.56,-3.61,.94),(0,0,1.01),46,(-1.4,-3.1,.61),(0,0,1.07),-4)
            for j in range(b-a+1):
                t=j/max(1,b-a); f=a+j
                rise=.4239*(.69*t)**2 if kind=='coast' else .4239*(.69+.31*min(1,t*1.53))**2 if kind=='gap' else 0
                if kind=='return':
                    dt=max(0,j/fps-.65)
                    rise=max(0,.424-4.9*dt**2)
                pose(actor,f,t,row.get('motion','float'),rise,.2+.61*math.sin(t*2.2) if kind!='return' else .72*(1-t),-9+15*t)
                ball_z=1.1+rise+.22*t
                if kind=='return':
                    ball_z=max(.1,1.74-4.9*dt**2)
                    if dt>.579:
                        u=dt-.579
                        ball_z=.1+max(0,2.5*u-4.9*u*u)
                if row.get('arm_samples'):
                    for sign,side in [(1,'Left'),(-1,'Right')]:
                        angle=np.interp(t,[0,.5,1],[a if a is not None else 30 for a in row['arm_samples']])
                        joint(actor[1],side+'Arm',(-7,sign*(40-angle),-sign*6),f)
                key(prop,f,(.48+.09*t,-.13,ball_z),(t,3*t,2*t))
    from sets import extra
    extra(plan,out)
    if any(row.get('talk') for row in plan):
        import wave
        with wave.open(str(out/'envelope.wav')) as wav:
            samples=np.frombuffer(wav.readframes(wav.getnframes()),dtype='<i2')/32768.
        for o in list(bpy.data.objects):
            if o.type!='MESH' or not o.data.shape_keys:continue
            jaw=o.data.shape_keys.key_blocks.get('Jaw opening')
            if jaw is None: continue
            smile=o.data.shape_keys.key_blocks['Smile']
            for row in plan:
                for f in range(row['start'],row['end']+1):
                    seg=samples[(f-1)*48000//fps:f*48000//fps]
                    jaw.value=min(1,float(np.sqrt(np.mean(seg**2)))*6) if len(seg) else 0.
                    jaw.keyframe_insert(data_path='value',frame=f)
                for f,val in [(row['start'],0),(row['end'],.58)]:
                    smile.value=val;smile.keyframe_insert(data_path='value',frame=f)
    s.frame_set(1)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Gravity.blend'),compress=True)
