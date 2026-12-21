"""Build an editable, keyframed Blender 5 film. Run inside Blender."""
import bpy, bmesh, json, sys, math
from math import sin, cos, pi, radians as rad
from mathutils import Vector, Matrix
from pathlib import Path

folder = Path(sys.argv[sys.argv.index('--')+1]).resolve()
plan = json.loads((folder/'plan.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.device = 'CPU'
s.cycles.samples = plan.get('samples', 5)
s.cycles.max_bounces = 0
s.cycles.diffuse_bounces = 0
s.cycles.use_denoising = False
s.cycles.use_adaptive_sampling = False
s.cycles.seed = 13
s.render.use_persistent_data = True
s.render.resolution_x, s.render.resolution_y = 360,640
s.render.resolution_percentage = 100
s.render.fps = 24
s.frame_start, s.frame_end = 1,plan['shots'][-1]['end']
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGB'
s.render.filepath = '//frames/f'
s.view_settings.view_transform = 'AgX'
s.view_settings.look = 'AgX - Medium High Contrast'
s.world = bpy.data.worlds.new('Night')
s.world.color = (.009,.018,.045)
bpy.context.preferences.filepaths.save_version = 0

def rgb(h):
    return [((int(h[i:i+2],16)/255)**2.2) for i in (0,2,4)] + [1]

def material(name, h, metal=0, emit=0, rough=.38):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.cycles.emission_sampling='NONE'
    shader=m.node_tree.nodes.get('Principled BSDF')
    m.diffuse_color=rgb(h)
    for key,val in [('Base Color',rgb(h)),('Metallic',metal),('Roughness',rough),
                    ('Emission Color',rgb(h)),('Emission Strength',emit)]:
        shader.inputs[key].default_value=val
    return m

def mapped(name,filename,glow):
    m=material(name,'FFFFFF',emit=glow,rough=.85)
    n=m.node_tree.nodes
    link=m.node_tree.links.new
    bs=n.get('Principled BSDF')
    tex=n.new('ShaderNodeTexImage')
    tex.location=(-620,220)
    tex.image=bpy.data.images.load(str(folder/filename))
    link(tex.outputs[0],bs.inputs['Emission Color'])
    link(tex.outputs[0],bs.inputs['Base Color'])
    if filename=='earth.png':
        edge=n.new('ShaderNodeLayerWeight')
        edge.location=(-900,-240)
        ramp=n.new('ShaderNodeValToRGB')
        ramp.location=(-650,-180)
        ramp.color_ramp.elements[0].position=.46
        ramp.color_ramp.elements[1].position=1
        ramp.color_ramp.elements[1].color=(.15,.88,2.3,1)
        link(edge.outputs['Facing'],ramp.inputs[0])
        mix=n.new('ShaderNodeMixRGB')
        mix.location=(-280,160)
        mix.blend_type='ADD'
        mix.inputs[0].default_value=1
        link(tex.outputs[0],mix.inputs[1])
        link(ramp.outputs[0],mix.inputs[2])
        link(mix.outputs[0],bs.inputs['Emission Color'])
    return m

shell=material('Ivory ceramic','E8F1FB',.15)
cloth=material('Woven pressure liner','BACADA')
trim=material('Graphite seals','162739',.36)
black=material('Boot tread','0A1624')
silver=material('Brushed alloy','91ABC1',.65)
orange=material('Safety stripe',plan['accent'],.13,.16)
ice=material('Telemetry','4BE9FF',.1,3)
lamps=material('Headlights','EFFAFF',.1,5)
blue=material('Photovoltaic cells','123087',.3,.38)
gold=material('Gold foil','FFAC39',.55,.2)
visor=material('Sun shield','F59837',.44,.28,.21)
nt=visor.node_tree
tex=nt.nodes.new('ShaderNodeTexCoord')
tex.location=(-900,0)
sep=nt.nodes.new('ShaderNodeSeparateXYZ')
sep.location=(-660,0)
ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.location=(-400,0)
ramp.color_ramp.elements[0].color=rgb('632106')
ramp.color_ramp.elements[1].color=rgb('3E1608')
for at,h in [(.12,'F08518'),(.31,'FFBD52'),(.405,'FFF1AF'),(.42,'BB4E0E'),(.48,'512713'),(.73,'150F17'),(.9,'40210E')]:
    ramp.color_ramp.elements.new(at).color=rgb(h)
nt.links.new(tex.outputs['Generated'],sep.inputs[0])
nt.links.new(sep.outputs['Z'],ramp.inputs[0])
for k in ('Base Color','Emission Color'):
    nt.links.new(ramp.outputs[0],nt.nodes['Principled BSDF'].inputs[k])

def obj(name, data=None, p=(0,0,0), parent=None):
    ob=bpy.data.objects.new(name,data)
    s.collection.objects.link(ob)
    ob.parent=parent
    ob.location=p
    if data is None: ob.empty_display_size=.11
    return ob

def shape(parent,name,p,d,m,kind='box',bevel=.018,rot=(0,0,0)):
    mesh=bpy.data.meshes.new(name)
    bm=bmesh.new()
    if kind=='sphere':
        bmesh.ops.create_uvsphere(bm,u_segments=36,v_segments=24,radius=.5)
    elif kind=='ring':
        bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=40,radius1=.5,radius2=.5,depth=1)
    else:
        bmesh.ops.create_cube(bm,size=1)
    bmesh.ops.scale(bm,vec=Vector(d),verts=list(bm.verts))
    for f in bm.faces: f.smooth=kind=='sphere' or (kind=='ring' and len(f.verts)==4)
    bm.to_mesh(mesh)
    bm.free()
    a=obj(name,mesh,p,parent)
    mesh.materials.append(m)
    a.rotation_euler=rot
    if bevel and kind!='sphere':
        mod=a.modifiers.new('Rounded edges','BEVEL')
        mod.width=min(bevel,min(d)*.34)
        mod.segments=3
        mod.harden_normals=True
    return a

def ell(parent,p,d,m,label='Pressure suit'):
    return shape(parent,label,p,d,m,'sphere')

def ring(parent,p,d,h,m,rot=(0,0,0),label='Lock ring'):
    return shape(parent,label,p,(d,d,h),m,'ring',.009,rot)

def key(a,f,loc=None,rot=None):
    if loc is not None:
        a.location=loc
        a.keyframe_insert(data_path='location',frame=f)
    if rot is not None:
        a.rotation_euler=[rad(x) for x in rot]
        a.keyframe_insert(data_path='rotation_euler',frame=f)

def astronaut():
    root=obj('EVA | drift control')
    rig=obj('Pilot | FK suit',bpy.data.armatures.new('Human joints'),parent=root)
    rig.show_in_front=True
    rig.data.display_type='STICK'
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    def bone(name,p,q,par=None):
        b=rig.data.edit_bones.new(name)
        b.head,b.tail=p,q
        if par: b.parent=rig.data.edit_bones[par]
    bone('Spine',(0,0,0),(0,0,.6))
    bone('Head',(0,0,.61),(0,0,1.12),'Spine')
    for x,side in [(-1,'.R'),(1,'.L')]:
        for name,y,z,end,par in [('Arm',.385,.49,.05,'Spine'),('Elbow',.385,.05,-.32,'Arm'),('Hand',.385,-.32,-.51,'Elbow'),('Hip',.157,-.10,-.61,'Spine'),('Knee',.157,-.61,-1.1,'Hip'),('Foot',.157,-1.1,-1.26,'Knee')]:
            bone(name+side,(x*y,0,z),(x*y,0,end),par if par=='Spine' else par+side)
    bpy.ops.object.mode_set(mode='OBJECT')
    def attach(name):
        b=rig.data.bones[name]
        a=obj(name+' | mount',p=b.head_local,parent=rig)
        a.parent_type='BONE'
        a.parent_bone=name
        a.matrix_parent_inverse=(b.matrix_local @ Matrix.Translation((0,b.length,0))).inverted()
        return a
    body=attach('Spine')
    head=attach('Head')
    shape(body,'Life support pack',(0,.28,.31),(.67,.36,.92),shell,bevel=.083)
    shape(body,'Oxygen tank cover',(0,.29,.61),(.71,.36,.13),orange)
    shape(body,'Pressure jacket',(0,0,.25),(.62,.48,.77),cloth,bevel=.16)
    ell(body,(0,0,-.056),(.61,.47,.41),cloth)
    shape(body,'Waist harness',(0,0,.02),(.646,.51,.11),trim,bevel=.04)
    shape(body,'Buckle',(0,-.269,.02),(.19,.045,.095),silver)
    for z,d,h,m in [(.58,.59,.11,trim),(.64,.603,.065,silver),(.663,.59,.04,orange)]:
        ring(body,(0,0,z),d,h,m)
    ell(head,(0,0,.34),(.77,.743,.79),shell,'Helmet')
    ell(head,(0,-.126,.344),(.747,.64,.67),trim,'Visor gasket')
    ell(head,(0,-.155,.344),(.714,.624,.605),visor,'Gold visor')
    shape(head,'Forehead guard',(0,-.234,.648),(.30,.115,.071),shell)
    shape(head,'Helmet beacon',(0,-.295,.65),(.13,.015,.019),ice)
    for sign in [-1,1]:
        for x,d,m in [(.356,.267,trim),(.389,.224,shell),(.415,.15,silver)]:
            ring(head,(x*sign,0,.34),d,.036,m,(0,pi/2,0),'Radio')
        shape(head,'Floodlight',(sign*.316,-.212,.516),(.114,.161,.129),trim,bevel=.031)
        shape(head,'Lamp',(sign*.316,-.296,.516),(.084,.014,.083),lamps)
        shape(body,'Strap',(.221*sign,-.208,.329),(.087,.073,.5),shell)
        ring(body,(.21*sign,-.249,.135),.102,.077,trim,(pi/2,0,0))
        ring(body,(.21*sign,-.298,.135),.065,.027,orange,(pi/2,0,0))
    shape(body,'Instrument module',(0,-.259,.337),(.36,.139,.312),shell,bevel=.036)
    shape(body,'Display',(0,-.334,.371),(.301,.023,.144),trim)
    for i in range(7):
        shape(body,'Oxygen level',(-.112+i*.036,-.349,.38),(.021,.009,.059),ice if i<5 else silver)
    for i in range(3):
        ring(body,(-.099+i*.097,-.344,.244),.049,.029,[orange,trim,trim][i],(pi/2,0,0))
    for x,side in [(-1,'.R'),(1,'.L')]:
        a,e,h,l,k,foot=[attach(n+side) for n in ('Arm','Elbow','Hand','Hip','Knee','Foot')]
        for seg,length,d in [(a,.44,.227),(e,.37,.21),(l,.51,.292),(k,.49,.261)]:
            ell(seg,(0,0,-length*.5),(d,d*1.1,length*1.34),cloth)
            for i in range(6):
                z=-length*(.15+i*.14)
                v=d*(1+.035*sin(i*3.8))
                ell(seg,(0,0,z),(v,v*1.04,.144),shell if i%3 else cloth)
            ring(seg,(0,0,-length*.9),d*.93,.07,trim)
        ell(a,(0,0,-.025),(.273,.31,.3),shell)
        ring(a,(0,0,-.109),.267,.069,orange)
        ring(a,(0,0,-.165),.247,.021,trim)
        shape(a,'Mission patch',(0,-.145,-.009),(.115,.021,.094),trim)
        shape(a,'Insignia',(0,-.158,-.009),(.081,.008,.025),orange,rot=(0,-.35,0))
        ring(e,(0,0,-.297),.213,.056,orange)
        ring(e,(0,0,-.352),.206,.044,silver)
        ell(h,(0,-.015,-.074),(.164,.194,.236),shell)
        for j in range(4):
            ell(h,(x*.012,-.082+j*.044,-.182+abs(j-1.5)*.02),(.096,.056,.151),cloth)
        ell(h,(-x*.064,-.083,-.079),(.079,.103,.143),trim)
        shape(l,'Tool pocket',(0,-.143,-.231),(.218,.08,.256),shell,bevel=.032)
        shape(l,'Pocket flap',(0,-.189,-.156),(.222,.019,.078),silver)
        ell(k,(0,-.081,-.016),(.263,.204,.228),shell)
        ring(k,(0,0,-.372),.272,.064,orange)
        shape(foot,'Boot',(0,-.063,-.025),(.271,.443,.248),shell,bevel=.078)
        shape(foot,'Sole',(0,-.07,-.147),(.285,.459,.079),trim)
        for j in range(6):
            shape(foot,'Tread',(0,-.249+j*.07,-.187),(.239,.036,.023),black)
    for b in rig.pose.bones: b.rotation_mode='XYZ'
    return root,rig

def station(anchor):
    # Optical model with Earth at the origin. The circular path lies in the XZ plane.
    orbit=obj('Orbit | common free fall',parent=anchor)
    hub=obj('Station',(None),(0,0,9.55),orbit)
    ring(hub,(0,0,0),1.04,2.4,shell,label='Pressurized module')
    for y in [-1,1]:
        ring(hub,(0,0,y*.81),1.06,.185,orange)
        ring(hub,(0,0,y*1.23),.67,.24,silver)
        shape(hub,'Solar wing truss',(y*2.25,0,0),(4,.22,.22),gold)
        for j in range(2):
            x=y*(1.65+j*1.43)
            shape(hub,'Solar panel',(x,0,0),(1.32,.1,3.26),blue)
            for i in range(9):
                shape(hub,'Cell line',(x,-.062,-1.6+.4*i),(1.32,.033,.038),silver)
            for i in [-1,0,1]:
                shape(hub,'Bus bar',(x+.63*i,-.062,0),(.04,.03,3.24),silver)
    ring(hub,(0,-.42,0),.797,.53,trim,(pi/2,0,0))
    ring(hub,(0,-.71,0),.611,.068,ice,(pi/2,0,0))
    for i in range(90):
        a=2*pi*i/90
        shape(anchor,'Orbit guide',(9.55*sin(a),.37,9.55*cos(a)),(.371,.061,.061),ice,rot=(0,a,0))
    shape(hub,'Gravity vector',(0,-.7,-2.38),(.16,.14,1.78),orange)
    for sign in (-1,1):
        shape(hub,'Arrow',(sign*.259,-.7,-3.01),(.16,.14,.86),orange,rot=(0,sign*.73,0))
    return orbit

def light(name,direction,energy,h):
    d=bpy.data.lights.new(name,'SUN')
    d.energy=energy
    d.color=rgb(h)[:3]
    d.angle=rad(3)
    ob=obj(name,d,p=direction)
    ob.rotation_euler=Vector(direction).to_track_quat('Z','Y').to_euler()

def sphere(name,center,radius,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=112,ring_count=64,radius=radius,location=center)
    ob=bpy.context.object
    ob.name=name
    ob.data.materials.append(m)
    for poly in ob.data.polygons: poly.use_smooth=True
    return ob

def sky():
    m=mapped('Starlight','sky.png',1.4)
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0,0,0,1)
    ob=sphere('Celestial sphere',(0,0,0),300,m)
    ob.visible_shadow=False
    ob.visible_diffuse=False
    ob.visible_glossy=False

def camera(name,start):
    c=obj(name,bpy.data.cameras.new(name))
    c.data.sensor_fit='VERTICAL'
    c.data.sensor_height=36
    c.data.clip_end=600
    s.timeline_markers.new(name,frame=start).camera=c
    if not s.camera: s.camera=c
    return c

def view(c,f,pos,target,lens,roll):
    c.location=pos
    c.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    c.rotation_euler.rotate_axis('Z',rad(roll))
    c.data.lens=lens
    c.data.keyframe_insert(data_path='lens',frame=f)
    for path in ('location','rotation_euler'): c.keyframe_insert(data_path=path,frame=f)

light('Sun | key',(-5,-4,7),6,'FFE8CB')
light('Earth | fill',(4,-5,1),1.6,'9BC7FF')
light('Limb | kicker',(3,4,3),7,'85CCFF')
sky()
earth=mapped('Blue Marble | atmosphere','earth.png',.39)
planet=sphere('Earth | horizon',(0,9,-7.45),7.86,earth)
planet2=sphere('Earth | orbital view',(70,0,0),6.7,earth)
for orb in (planet,planet2):
    key(orb,1,rot=(16,3,252))
    key(orb,s.frame_end,rot=(16,3,267))
orbit=station(obj('Orbital model',p=(70,0,0)))
root,rig=astronaut()
tool=obj('Floating socket driver')
ring(tool,(0,0,0),.045,.419,silver)
ring(tool,(0,0,-.087),.073,.199,orange)
for z in (-.185,-.009): ring(tool,(0,0,z),.077,.027,trim)
ring(tool,(0,0,.203),.119,.082,trim,(pi/2,0,0))
ring(tool,(0,-.051,.203),.071,.048,silver,(pi/2,0,0))
for i,shot in enumerate(plan['shots']):
    start,end=shot['start'],shot['end']
    kind=shot['type']
    c=camera('%02d | %s'%(i+1,kind),start)
    for f,t in [(start,0),(end,1)]:
        if kind=='orbit':
            key(orbit,f,rot=(0,-21+t*42,0))
            view(c,f,(72-5*t,-37+3*t,6-5*t),(70,0,1.65),40,-3+6*t)
            continue
        close=kind=='portrait'
        tilt=shot.get('tilt',0)
        if close:
            view(c,f,(1.58-1.87*t,-4.1-.37*t,.97-.74*t),(0,0,.46-.34*t),61-10*t,-6+7*t)
            key(root,f,(0,0,.02*t),(-6+6*t,9-19*t,7-10*t+tilt))
            key(tool,f,(4,0,0),(0,0,0))
        else:
            view(c,f,(-1.2+2.4*t,-5.37+t,.12+.46*t),(0,0,.04+.37*t),48+5*t,6-10*t)
            key(root,f,(-.17,0,.02+.06*t),(4,-15+26*t,-10+22*t+tilt))
            key(tool,f,(.67-.035*t,-.38,.46+.17*t),(16+50*t,33-83*t,15+73*t))
        def pose(name,angles):
            b=rig.pose.bones[name]
            b.rotation_euler=[rad(v) for v in angles]
            b.keyframe_insert(data_path='rotation_euler',frame=f)
        pose('Head',(5-t*6,0,(-9+17*t) if close else -21+15*t))
        for x,side in [(-1,'.R'),(1,'.L')]:
            opening=shot.get('arms',32)
            stretch=(opening+13*t if close else opening-11*t) if x<0 else (opening-14*t if close else 25+28*t)
            pose('Arm'+side,(-12+8*t,0,-x*stretch))
            pose('Elbow'+side,(-33+12*t if x<0 else -18-10*t,0,0))
            pose('Hand'+side,(6+10*t,0,9*x))
            pose('Hip'+side,(-17-12*x+6*t,0,-x*(9+6*t)))
            pose('Knee'+side,(32+14*x-9*t,0,0))
            pose('Foot'+side,(-6,0,0))
s.frame_set(1)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'film.blend'))
