"""Validate the packed projects, the gestures and the peristalsis keyframes."""
from direct import *
def check(out):
    report={}
    for name in ('Character','Walk','Studio'):
        bpy.ops.wm.open_mainfile(filepath=str(out/(name+'.blend')))
        sc=bpy.context.scene
        rig=sc.objects['Alex | Body']
        skin=sc.objects['Alex | Dermis']
        assert len(rig.data.bones)>=52 and all(b.length>.00001 for b in rig.data.bones)
        assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
        assert all(o.data.materials[0] for o in sc.objects if o.type=='MESH')
        assert skin.modifiers['Weighted skeleton'].object==rig
        assert len(skin.data.shape_keys.key_blocks)>=14
        assert sc.render.fps==24 and sc.frame_end==(48 if name=='Walk' else 720)
        markers=sorted(sc.timeline_markers,key=lambda m:m.frame)
        for m in markers:
            sc.frame_set(m.frame)
            assert sc.camera==m.camera
        sc.frame_set(1)
        info=dict(bones=len(rig.data.bones),morphs=len(skin.data.shape_keys.key_blocks)-1,
                  mesh_vertices=len(skin.data.vertices),evaluated_vertices=len(skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices),
                  camera_markers=len(markers),frames=sc.frame_end)
        if name=='Studio':
            assert len(markers)==14
            assert bpy.data.sounds[0].packed_file
            edit=bpy.data.scenes['02 | Sound and text']
            info['caption_strips']=sum(strip.type=='TEXT' for strip in edit.sequence_editor.strips)
            assert info['caption_strips']==31
            for f,tag,minimum in [(22,'mouth-open',.54),(24,'eye-right-closure',.9),
                (34,'Bolus -1',.90),(37,'Masticate',.9),(72,'Swallow',.95),(709,'mouth-corner-puller',.88)]:
                sc.frame_set(f)
                assert skin.data.shape_keys.key_blocks[tag].value>minimum,tag
            sc.frame_set(472)
            inner=next(o for o in sc.objects if o.name.startswith('Intestinal segment | Mucosa'))
            assert inner.data.shape_keys.key_blocks['Wave 472'].value>.95
            info['animation_checks']=['opening','blink','cheek','jaw','swallow','smile','contraction']
        report[name]=info
    (out/'Rig.json').write_text(json.dumps(report,indent=2))
    print(report)
if __name__=='__main__':check(Path(sys.argv[1]).resolve())
