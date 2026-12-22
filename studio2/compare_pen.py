"""Controlled A/B light and surface study. Only an original ballpoint project is used."""
import json,sys
from pathlib import Path
import bpy
from PIL import Image,ImageDraw
import numpy as np
from raster import Renderer
from optics import MacroRenderer

def check(project):
    out=project.parent
    bpy.ops.wm.open_mainfile(filepath=str(project))
    sc=bpy.data.scenes['01 | Animation']
    assert bpy.context.scene==sc and len(sc.timeline_markers)==6
    assert bpy.data.sounds[0].packed_file
    assert all(ob.data.materials[0] for ob in sc.objects if ob.type=='MESH')
    rows=json.loads(bpy.data.texts['beats.json'].as_string())
    root=sc.objects['Point 1']
    sphere=next(o for o in root.children if o.name.startswith('Writing ball'))
    errors=[]
    for f in range(rows[1]['start'],rows[4]['end']+1):
        sc.frame_set(f)
        assert abs(root.location.z-.5)<1e-5
        curr=root.location.x,sphere.rotation_quaternion.copy()
        if f!=rows[1]['start']:
            dx=curr[0]-prev[0]
            assert dx>=0
            angle=(curr[1]@prev[1].inverted()).to_euler().y
            errors.append(abs(dx-.5*angle))
        prev=curr
    assert max(errors)<.0001
    # Planet texture is inactive. Use a neutral placeholder to make this standalone.
    blank=out/'unused-white.png'
    Image.new('RGB',(4,4),'white').save(blank)
    old=Renderer(360,640,blank)
    sample=[rows[0]['start']+5,rows[3]['start']+20,rows[4]['end']-10]
    board=Image.new('RGB',(1080,1340),'#0b1a29')
    d=ImageDraw.Draw(board)
    stats=[]
    baseline=[]
    for f in sample:
        sc.frame_set(f)
        cam=sc.camera
        p=next(o for o in sc.objects if o.get('stage')==cam['stage'] and o.name.startswith('Point '))
        cam['center']=p.location
        cam['haze']=0.
        # Legacy special effects IDs 1-4 mean Earth, water, sky or an image.
        modes=[(m,m.get('mode')) for m in bpy.data.materials if 'mode' in m]
        for m,value in modes:m['mode']=0
        baseline.append(old.draw(f).copy())
        for m,value in modes:m['mode']=value
    new=MacroRenderer(360,640)
    for i,f in enumerate(sample):
        a=baseline[i]
        b=new.draw(f)
        record={'frame':f}
        for j,(pixels,label) in enumerate([(a,'02   STANDARD'),(b,'03   MACRO')]):
            photo=Image.fromarray(pixels)
            board.paste(photo,(i*360,j*670+30))
            d.text((i*360+14,j*670+9),f'{label}     /     FRAME {f:03d}',fill='#f2d6a0')
            low,high=np.percentile(np.asarray(photo.convert('L')),[5,95])
            record[label.split()[0]]=dict(p05=low,p95=high,span=high-low)
        stats.append(record)
    board.save(out/'Comparison.jpg',quality=95)
    (out/'Comparison.json').write_text(json.dumps(dict(rolling_intervals=len(errors),max_rolling_error=max(errors),frames=stats),indent=2))

if __name__=='__main__':check(Path(sys.argv[1]).resolve())
