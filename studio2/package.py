"""Portable editable animation plus a subtitle and sound edit, saved separately."""
from pathlib import Path
import bpy,json,sys,re

out=Path(sys.argv[1]).resolve()
width=int(sys.argv[2])
bpy.ops.wm.open_mainfile(filepath=str(out/'Gravity.blend'))
s=bpy.context.scene
assert len(s.timeline_markers)==len(json.loads((out/'beats.json').read_text()))
assert all(img.packed_file for img in bpy.data.images if img.source=='FILE')
for rig in bpy.data.armatures:
    assert len(rig.bones)>=50 and all(b.length>.000001 for b in rig.bones)
for marker in s.timeline_markers:
    s.frame_set(marker.frame)
    assert s.camera==marker.camera
s.frame_set(1)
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
    text.location=(.5,.18)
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
