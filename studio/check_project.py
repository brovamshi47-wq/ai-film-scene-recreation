"""Run with Blender -b project.blend --python-exit-code 1 -P studio/check_project.py."""
import bpy, tempfile
from pathlib import Path
s=bpy.context.scene
assert s.name=='01 | Animation'
assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
assert bpy.data.sounds[0].packed_file
assert len(bpy.data.armatures[0].bones)>=14
edit=bpy.data.scenes['02 | Caption and sound edit']
assert len(edit.sequence_editor.strips)>=3
assert s.frame_end==edit.frame_end and s.render.fps==24
with tempfile.TemporaryDirectory() as tmp:
    for m in s.timeline_markers:
        s.frame_set(m.frame)
        assert s.camera==m.camera
        s.render.filepath=str(Path(tmp)/f'{m.frame}.png')
        bpy.ops.render.render(write_still=True)
        assert Path(s.render.filepath).stat().st_size>2500
    edit.render.filepath=str(Path(tmp)/'edit.png')
    bpy.ops.render.render(scene=edit.name,write_still=True)
    assert Path(edit.render.filepath).stat().st_size>2500
print('Verified rig, packed assets, cameras, animation and edit render')
