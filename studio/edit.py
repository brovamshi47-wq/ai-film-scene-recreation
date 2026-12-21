"""Add an editable cut without touching the clean, checkpointed source scene."""
import bpy, json
from pathlib import Path

folder=Path(bpy.data.filepath).parent
main=bpy.context.scene
main.name='01 | Animation'
edit=bpy.data.scenes.new('02 | Caption and sound edit')
edit.frame_end=main.frame_end
edit.render.fps=24
edit.render.resolution_x,edit.render.resolution_y=360,640
edit.render.resolution_percentage=100
edit.render.filepath='//edit-output/'
edit.view_settings.view_transform='Standard'
tracks=edit.sequence_editor_create().strips
tracks.new_scene('3D animation',main,1,1)
sound=tracks.new_sound('Voice and score',str(folder/'soundtrack.wav'),2,1)
script=json.loads((folder/'script.json').read_text())
for i,l in enumerate(script):
    lines=l.get('lines')
    if not lines:
        import textwrap
        lines=textwrap.wrap(l['text'],width=24)
    for j,txt in enumerate(lines):
        strip=tracks.new_effect(txt,'TEXT',3+j,l['start'],length=l['end']-l['start']+1)
        strip.text=txt
        strip.font_size=23
        strip.location=(.5,.22+((len(lines)-1)*.5-j)*.049)
        strip.color=(.23,.85,1,1) if j==l.get('highlight',len(lines)-1) else (1,1,1,1)
        strip.use_shadow=True
        strip.blend_type='ALPHA_OVER'
for name in ['captions.srt','script.json','plan.json']:
    bpy.data.texts.new(name).write((folder/name).read_text())
bpy.data.texts.new('READ ME').write(
    '01 | Animation contains the rig, lights, materials, cameras and keyframes.\n'
    '02 | Caption and sound edit contains a scene strip, editable titles and audio.\n'
    'The MP4 uses the Python caption renderer for precise typography and gradients.\n'
    'Earth texture derived from NASA Blue Marble Next Generation via basemap-data.\n')
bpy.ops.file.pack_all()
assert sound.sound.packed_file, 'Missing packed mix'
for im in bpy.data.images:
    if im.packed_file: im.filepath='//'+im.name
sound.sound.filepath='//soundtrack.wav'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'studio.blend'),compress=True)
