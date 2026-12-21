"""Extra templates sharing the astronaut scene's object and camera controls."""
import runpy
from pathlib import Path
# Load the base generator and retain its editable scene.
globals().update(runpy.run_path(str(Path(__file__).with_name('scene.py'))))

def relief():
    # A single view supports a textured height field, not hidden surface recovery.
    import numpy as np
    mat=mapped('Reference relief','reference.png',.38)
    image=mat.node_tree.nodes.get('Image Texture').image
    width,height=image.size
    w=min(4.25,6*width/height)
    h=w*height/width
    nx,ny=max(2,int(w*32)),max(2,int(h*32))
    px=np.empty(width*height*4,dtype='f')
    image.pixels.foreach_get(px)
    pixels=px.reshape(height,width,4)
    vertices=[]
    faces=[]
    uv=[]
    for j in range(ny+1):
        for i in range(nx+1):
            u,v=i/nx,j/ny
            x,y=int(u*(width-1)),int(v*(height-1))
            lum=np.mean(pixels[max(0,y-3):y+4,max(0,x-3):x+4,:3])
            vertices.append(((u-.5)*w,-.44*float(lum)**.6,(v-.5)*h))
            uv.append((u,v))
            if i and j:
                k=j*(nx+1)+i
                faces.append((k-nx-2,k-nx-1,k,k-1))
    mesh=bpy.data.meshes.new('Editable relief')
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    layer=mesh.uv_layers.new(name='Image UV')
    for loop in mesh.loops: layer.data[loop.index].uv=uv[loop.vertex_index]
    for poly in mesh.polygons: poly.use_smooth=True
    ob=obj('Reference | luminance relief',mesh,(140,0,.65))
    ob.data.materials.append(mat)
    ob.modifiers.new('Depth','SOLIDIFY').thickness=.1
    return ob

if any(shot['type']=='relief' for shot in plan['shots']): relief()
markers=sorted(s.timeline_markers,key=lambda m:m.frame)
for shot,marker in zip(plan['shots'],markers):
    c=marker.camera
    for f,t in [(shot['start'],0),(shot['end'],1)]:
        s.frame_set(f)
        if shot['type']=='relief':
            view(c,f,(137+6*t,-10+t,1.65-.95*t),(140,0,0),41,0)
        if shot['type']=='surface':
            view(c,f,(1.4-2*t,-5.6+t,.25+t),(0,0,.23),48,-2+t*4)
        if shot.get('zoom'):
            c.data.lens=max(12,c.data.lens*shot['zoom'])
            c.data.keyframe_insert(data_path='lens',frame=f)
    for j,angle in enumerate(shot.get('arm_samples',[])):
        if angle is None: continue
        f=round(shot['start']+(shot['end']-shot['start'])*j/2)
        s.frame_set(f)
        for side,sign in [('.R',1),('.L',-1)]:
            b=rig.pose.bones['Arm'+side]
            b.rotation_euler.z=rad(sign*angle)
            b.keyframe_insert(data_path='rotation_euler',frame=f)
if any(x['type']=='surface' for x in plan['shots']):
    import random
    rng=random.Random(39)
    soil=material('Lunar basalt','736A76')
    terrain=obj('Rocky landscape')
    shape(terrain,'Ground',(0,1,-1.65),(26,19,.32),soil)
    for j in range(78):
        r=rng.uniform(.19,1.68)
        ob=ell(terrain,(rng.uniform(-9,9),rng.uniform(2,7),-1.51),(r*1.7,r,r*1.8),soil,'Ridge')
        ob.rotation_euler.y=rng.uniform(-.5,.5)
    for shot in plan['shots']:
        for f in [shot['start'],shot['end']]:
            key(terrain,f,(0,0,0 if shot['type']=='surface' else -30))
            if shot['type']=='surface': key(tool,f,(5,0,0))
s.frame_set(1)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'film.blend'))
