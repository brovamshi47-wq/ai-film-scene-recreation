"""Model, move and photograph an original enlarged ballpoint assembly in Blender."""
import math
from math import sin,cos,pi,tau
import numpy as np
import bpy
from mathutils import Vector,Quaternion
from world import stage,item,mat,mesh,key,shape

BRASS,STEEL,RESIN,INK,BLUE,PAPER,TRACE='EBA651 B4C3D4 103844 0938D1 163CCE F6EAD1 56DEFF'.split()
R=.5

def turned(parent,name,profile,color,arc=(0,tau),segments=112):
    """Lathe a radial profile. Separate end caps give sharp section edges."""
    verts=[];faces=[]
    a,b=arc
    n=len(profile)
    for j in range(segments+1):
        u=a+(b-a)*j/segments
        verts.extend((r*cos(u),r*sin(u),z) for r,z in profile)
        if j:
            for i in range(n):
                k=(j-1)*n+i
                l=(j-1)*n+(i+1)%n
                faces.append((k,k+n,l+n,l))
    ob=mesh(name,(0,0,0),verts,faces,color,parent)
    if b-a<tau:
        for u in (a,b):
            edge=[(r*cos(u),r*sin(u),z) for r,z in profile]
            mesh('Section | '+name,(0,0,0),edge,[tuple(range(n))],color,ob,False)
    return ob

def smooth(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)

def mechanism(root,cut):
    housing=item('Cartridge',parent=root)
    housing.rotation_euler.y=0 if cut else (.48 if root['stage']=='Finale' else .19)
    # Recess fits a 1-unit ball. Lip radius smaller than the ball's equator.
    outer=[(.452,-.238),(.47,-.241),(.493,-.226),(.55,-.10),(.57,-.026),
           (.60,.22),(.68,.58),(.91,1.55),(.91,1.57),(.888,1.59),(.892,1.625),
           (.929,1.65),(.968,1.81),(.974,1.86),(.974,1.89),(.961,1.91)]
    inner=[(.245,1.91),(.245,.56),(.27,.475)]
    inner+=[(.519*cos(t),.519*sin(t)) for t in np.linspace(1.035,-.465,22)]
    cover=item('Removable front',parent=housing)
    for parent,arc in ([(housing,(0,pi)),(cover,(pi,tau))] if cut else [(housing,(0,tau))]):
        turned(parent,'Spun brass',outer+inner,BRASS,arc)
        turned(parent,'Ferrule',[(1,1.91),(1.075,1.97),(1.08,2.18),(1.06,2.18),(.245,2.18),(.245,1.91)],STEEL,arc)
        turned(parent,'Teal barrel',[(1.07,2.18),(1.18,2.26),(1.21,2.35),(1.21,18),(.245,18),(.245,2.18)],RESIN,arc)
        for z in [2.47,2.58,3.38]:
            turned(parent,'Trim',[(1.21,z),(1.223,z+.01),(1.223,z+.051),(1.21,z+.06)],BRASS,arc)
    # High tessellation preserves curved highlights in extreme close-ups.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=112,ring_count=72,radius=R)
    sphere=bpy.context.object
    sphere.name='Writing ball'
    for c in list(sphere.users_collection):c.objects.unlink(sphere)
    bpy.data.collections[root['stage']].objects.link(sphere)
    sphere['stage']=root['stage']
    sphere.parent=root
    sphere.data.materials.append(mat(STEEL))
    sphere.data.polygons.foreach_set('use_smooth',np.ones(len(sphere.data.polygons),bool))
    if cut:
        turned(housing,'Ink supply',[(.236,.459),(.236,17),(.001,17),(.001,.51)],INK)
        # Thin wet strip across the exposed surface, on the advancing side.
        verts=[];faces=[]
        for j,t in enumerate(np.linspace(-.64,pi-.039,108)):
            for i,u in enumerate(np.linspace(-.39,.39,31)):
                r=.511
                verts.append((r*sin(t)*cos(u),r*sin(u),r*cos(t)*cos(u)))
                k=len(verts)-1
                if j and i:faces.append((k-32,k-31,k,k-1))
        mesh('Ink coat',(0,0,0),verts,faces,INK,housing)
    return sphere,cover

def trail(path):
    """Key the ink front at the contact point, keeping the topology stable."""
    xy=np.array([p[:2] for f,p in path])
    vec=np.gradient(xy,axis=0)
    norm=vec[:,::-1]*[-1,1]
    norm/=np.maximum(.0001,np.linalg.norm(norm,axis=1,keepdims=True))
    # Preserve the local tangent through the point of a heart.
    angles=np.linspace(0,pi,13)
    xyz=np.zeros((len(xy),len(angles),3))
    xyz[:,:,:2]=xy[:,None,:]+norm[:,None,:]*.158*np.cos(angles)[None,:,None]
    xyz[:,:,2]=.002+.012*np.sin(angles)
    faces=[]
    for i in range(1,len(xy)):
        for j in range(12):
            k=13*i+j
            faces.append((k-13,k,k+1,k-12))
    ob=mesh('Wet stroke',(0,0,0),xyz.reshape(-1,3).tolist(),faces,BLUE)
    ob['deform']=True
    ob.shape_key_add(name='Full path')
    for i,(f,p) in enumerate(path):
        if f<1:continue
        shape=ob.shape_key_add(name='Contact %04d'%f,from_mix=False)
        a=xyz.copy()
        a[i+1:]=a[i]
        shape.data.foreach_set('co',a.astype('f').ravel())
        for offset in ([-1,0,1] if i>0 else [0,1]):
            shape.value=float(offset==0)
            shape.keyframe_insert(data_path='value',frame=f+offset)

def camera(row):
    name='%03d | '%row['start']+row['kind']
    d=bpy.data.cameras.new(name)
    d.sensor_fit='VERTICAL';d.sensor_height=36;d.lens=61;d.clip_end=62;d.clip_start=.025
    d.dof.use_dof=True;d.dof.aperture_fstop=1.6
    cam=item(name,d)
    s=bpy.context.scene
    s.timeline_markers.new(name,frame=row['start']).camera=cam
    if not s.camera:s.camera=cam
    return cam

def expose(cam,f,target,view,height,roll,focus):
    pos=Vector(target)+Vector(view).normalized()*height*cam.data.lens/36
    q=(Vector(target)-pos).to_track_quat('-Z','Y')
    q=q@Quaternion((0,0,1),roll)
    key(cam,f,pos,q.to_euler())
    cam.data.dof.focus_distance=(pos-Vector(focus)).dot(q@Vector((0,0,1)))
    cam.data.dof.keyframe_insert(data_path='focus_distance',frame=f)

def build(out,plan,width,height,fps):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='CYCLES'
    s.cycles.samples=16
    s.render.fps=fps;s.frame_end=plan[-1]['end']
    s.render.resolution_x=width;s.render.resolution_y=height;s.render.resolution_percentage=100
    s.world=bpy.data.worlds.new('Blue hour')
    s.world.color=(.1,.18,.28)
    for mode,c in enumerate([BRASS,STEEL,RESIN,INK,BLUE,PAPER,TRACE],1):
        m=mat(c,.84 if mode<=4 else .1,.38 if mode==7 else 0,mode)
        if mode in [1,2]:
            bs=m.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Metallic'].default_value=.82
    for j,rows in enumerate([plan[:1],plan[1:5],plan[5:]]):
        stage(['Opening','Section','Finale'][j])
        origin=100*j
        root=item('Point %d'%j)
        sphere,cover=mechanism(root,j==1)
        shape('Cotton paper',(origin,0,-.11),(70,60,.22),PAPER,bevel=0)
        for xyz,power,size,tint in [((-4,-3,6),860,4,(1,.77,.52)),((3,2,4),630,2,(.55,.84,1))]:
            d=bpy.data.lights.new('Softbox','AREA')
            d.energy=power;d.size=size;d.color=tint
            lamp=item('Softbox',d,(origin+xyz[0],*xyz[1:]))
            lamp.rotation_euler=(-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
        path=[]
        spin=Quaternion()
        prev=None
        if j==1:
            # Time the moving cutaway to the spoken instruction.
            cues={w['word'].lower().strip('.,'):round(w['time']*fps)+1 for row in rows for w in row['words']}
            for f,p in [(cues['inside']-2,(0,0,0)),(cues['inside']+6,(-.12,-.96,.12)),(cues['tip']+4,(-4,-2,.35))]:
                key(cover,f,p)
            drops=[shape('Flow marker',(0,0,0),(.045,.042,.158),TRACE,'ball',root) for _ in range(6)]
        if j==0:
            path=[(-1,(x,0,0)) for x in np.linspace(-9,-5.1,12)]
        for row in rows:
            cam=camera(row)
            kind=row['kind']
            for f in range(row['start'],row['end']+1):
                u=(f-row['start'])/max(1,row['end']-row['start'])
                ease=smooth(u)
                h=0
                if j==0:
                    x,y=-5+7*u,0
                elif j==1:
                    x=origin+max(0,f-cues['write'])*1.36/fps
                    y=0
                else:
                    a=tau*min(1,u/.79)
                    x=origin+6.2*sin(a)**3
                    y=.386*(13*cos(a)-5*cos(2*a)-2*cos(3*a)-cos(4*a))
                    h=11*smooth((u-.792)/.17)
                if prev is not None and h==0:
                    dx,dy=x-prev[0],y-prev[1]
                    dist=math.hypot(dx,dy)
                    if dist>1e-7:spin=Quaternion((-dy,dx,0),dist/R)@spin
                if prev is None or math.hypot(x-prev[0],y-prev[1])>1e-6:
                    path.append((f,(x,y,0)))
                prev=x,y
                key(root,f,(x+1.12*h,y+.42*h,R+h))
                sphere.rotation_mode='QUATERNION'
                sphere.rotation_quaternion=spin
                sphere.keyframe_insert(data_path='rotation_quaternion',frame=f)
                focus=(x,y-.36,.44)
                if kind=='stroke':
                    expose(cam,f,(x-.18+.27*u,y,1.16-.82*ease),(-.7+.94*u,-1,.32-.292*u),5.9-4.03*ease,-.09+.17*u,focus)
                elif kind=='socket':
                    expose(cam,f,(x,y,.34+.88*ease),(.24-.53*ease,-1,.028+.152*ease),1.87+2.73*ease,.08-.12*ease,focus)
                elif kind=='feed':
                    expose(cam,f,(x,y,1.65-.89*ease),(-.22+.32*u,-1,.18+.22*u),2.15+.56*ease,-.09+.19*u,(x,-.19,1.62-.86*ease))
                elif kind=='roll':
                    expose(cam,f,(x+.025,y,.77-.29*u),(.10+.52*u,-1,.39-.2*u),2.76+.86*sin(pi*u),.10-.24*u,focus)
                elif kind=='transfer':
                    expose(cam,f,(x+.15-.48*ease,y,.29-.16*ease),(.72-1.66*u,-1,.13+.39*ease),1.65+.77*ease,-.06+.19*u,(x,y-.27,.145))
                else:
                    b=smooth(u/.79)
                    expose(cam,f,(x*(1-b)+origin*b,y*(1-b)-.7*b,.35),(-.32+.35*b,-.78+.61*b,.56+.8*b),3.4+25.7*b,.24*(1-b),(x,y,.02))
                if j==1:
                    for i,drop in enumerate(drops):
                        # Trace the feed first, then follow the ball at its surface speed.
                        progress=min(1.07,(f-cues['coats'])*1.36/fps)
                        t=(i*.905+progress+max(0,f-cues['write'])*1.36/fps)%5.43
                        if t<3.9:
                            p=(.044*sin(i*8),-.242,4.39-t)
                            rot=0
                        else:
                            rot=(t-3.9)/R
                            p=(.483*sin(rot),-.20,.483*cos(rot))
                        size=smooth((f-cues['tube']+6)/9)*smooth((5.43-t)*6)
                        if t>=3.9:size*=smooth((f-cues['write']+1)/6)
                        key(drop,f,p,(0,rot-pi/2 if t>=3.9 else 0,0),(size,)*3)
        if j==1:
            # The contact point stays dry until the straight movement starts.
            _,p=path[0]
            path[0]=(path[1][0]-1,p)
        trail(path)
    s.frame_set(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Gravity.blend'),compress=True)
