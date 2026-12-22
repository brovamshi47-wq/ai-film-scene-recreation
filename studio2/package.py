"""Portable editable animation plus a subtitle and sound edit, saved separately."""
from pathlib import Path
import bpy,json,sys,re

out=Path(sys.argv[1]).resolve()
width=int(sys.argv[2])
bpy.ops.wm.open_mainfile(filepath=str(out/'Gravity.blend'))
s=bpy.context.scene
rows=json.loads((out/'beats.json').read_text())
assert len(s.timeline_markers)==len(rows)
assert all(img.packed_file for img in bpy.data.images if img.source=='FILE')
for rig in bpy.data.armatures:
    assert len(rig.bones)>=50 and all(b.length>.000001 for b in rig.bones)
for marker in s.timeline_markers:
    s.frame_set(marker.frame)
    assert s.camera==marker.camera
s.frame_set(1)
# Map longitude explicitly. A packed image alone does not create UVs.
import math
if 'Earth' in bpy.data.objects:
    globe=bpy.data.objects['Earth'].data
    uv=globe.uv_layers.new(name='Geographic')
    for face in globe.polygons:
        samples=[]
        for idx in face.loop_indices:
            x,y,z=globe.vertices[globe.loops[idx].vertex_index].co.normalized()
            samples.append((.5+math.atan2(y,x)/math.tau,.5+math.asin(max(-1,min(1,z)))/math.pi))
        crossing=max(u for u,v in samples)-min(u for u,v in samples)>.5
        for idx,(u,v) in zip(face.loop_indices,samples):
            uv.data[idx].uv=(u+1 if crossing and u<.5 else u,v)
    # Camera-visible star field in the orbital shots, sky in other shots.
    s.world.use_nodes=True
    tree=s.world.node_tree
    background=tree.nodes['Background']
    environment=tree.nodes.new('ShaderNodeTexEnvironment')
    environment.image=bpy.data.images.load(str(out/'sky.png'))
    switch=tree.nodes.new('ShaderNodeMixRGB')
    switch.inputs[1].default_value=(.32,.6,.91,1)
    tree.links.new(environment.outputs[0],switch.inputs[2])
    light=tree.nodes.new('ShaderNodeLightPath')
    mix=tree.nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value=(.29,.37,.51,1)
    tree.links.new(light.outputs['Is Camera Ray'],mix.inputs[0])
    tree.links.new(switch.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],background.inputs[0])
    last=0
    for marker in sorted(s.timeline_markers,key=lambda m:m.frame):
        for f,value in [(marker.frame-1,last),(marker.frame,float(marker.camera['stage']=='orbit'))]:
            switch.inputs[0].default_value=value
            switch.inputs[0].keyframe_insert(data_path='default_value',frame=f)
            last=value
    s.frame_set(1)

if '--library' in sys.argv:
    s.name='Film Studio | Library'
    for c in bpy.data.collections:
        if c.objects: c.asset_mark()
    bpy.data.texts.new('README').write('The timeline samples 15 sets. Each camera holds 48 frames. Append a named collection in your production copy. Environment origins are spaced apart to keep sets independent. Attribution and source terms are in ASSETS.md.')
    bpy.data.texts.new('ASSETS.md').write(Path(__file__).with_name('ASSETS.md').read_text())
    bpy.ops.file.pack_all()
    for im in bpy.data.images:
        if im.packed_file:im.filepath='//'+im.name
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Library.blend'),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(out/'Library.blend'))
    assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
    print('Library verified',len(bpy.data.armatures),'rigs')
    sys.exit(0)

s.name='01 | Animation'
edit=bpy.data.scenes.new('02 | Sound and text')
edit.frame_end=s.frame_end
edit.render.fps=s.render.fps
for sc in (s,edit):
    sc.render.resolution_x=width
    sc.render.resolution_y=width*16//9
    sc.render.resolution_percentage=100
    sc.render.filepath='//frames/'
ed=edit.sequence_editor_create()
strips=ed.strips
strips.new_scene('Shot cameras',s,1,1)
voice=strips.new_sound('Narration, score and effects',str(out/'soundtrack.wav'),2,1)
for j,group in enumerate((out/'Captions.srt').read_text().strip().split('\n\n')):
    parts=group.splitlines()
    def parse(t):
        h,m,a,b=map(int,re.split('[:,]',t))
        return round((3600*h+60*m+a+b/1000)*s.render.fps)+1
    start,end=map(parse,parts[1].split(' --> '))
    if end<=start:continue
    kwargs=dict(length=end-start) if 'length' in strips.new_effect.__doc__.splitlines()[0] else dict(frame_end=end)
    text=strips.new_effect('Caption %03d'%j,'TEXT',3,start,**kwargs)
    text.text=' '.join(parts[2:])
    text.font_size=round(width*.056)
    above=any(r['kind']=='feed' and r['start']<=start<=r['end'] for r in rows)
    text.location=(.5,.82 if above else .18)
    text.use_shadow=True
    text.blend_type='ALPHA_OVER'
for file in ['Captions.srt','Words.json','Transcript.txt','beats.json','Research.json']:
    if (out/file).exists():bpy.data.texts.new(file).write((out/file).read_text())
bpy.data.texts.new('README').write('01 contains the 3D source. Open 02 in Video Editing for editable captions and sound. The final MP4 uses a separate CPU shader and word highlights. Rebuild with studio2 for that look.')
bpy.ops.file.pack_all()
voice.sound.filepath='//soundtrack.wav'
for im in bpy.data.images:
    if im.packed_file:im.filepath='//'+im.name
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Studio.blend'),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(out/'Studio.blend'))
assert bpy.data.sounds[0].packed_file and all(x.packed_file for x in bpy.data.images if x.source=='FILE')
print('Packed project validated')
