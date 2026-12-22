from pathlib import Path
import json,sys,time,os,resource
from PIL import Image
import bpy
import world
from raster import Renderer

out=Path(sys.argv[1]).resolve()
width=int(sys.argv[2]); height=width*16//9
fps=int(sys.argv[3])
plan=json.loads((out/'beats.json').read_text())
if plan[0]['kind']=='stroke':
    import pen as world
    from optics import MacroRenderer as Renderer
start=time.monotonic()
file=out/'Gravity.blend'
if not file.exists() or 'build' in sys.argv[4:]: world.build(out,plan,width,height,fps)
else: bpy.ops.wm.open_mainfile(filepath=str(file))
scene=bpy.context.scene
folder=out/str(width)
folder.mkdir(exist_ok=True)
renderer=Renderer(width,height,out/'earth.png')
print(renderer.device,flush=True)
mid=[(row['start']+row['end'])//2 for row in plan]
frames=mid if 'preview' in sys.argv else list(range(1,scene.frame_end+1))
count=0
for f in frames:
    path=folder/f'{f:04d}.jpg'
    if path.exists() and 'build' not in sys.argv:
        try:
            with Image.open(path) as img:
                img.load()
                if img.size==(width,height) and img.convert("L").getextrema()[1]>20:continue
        except Exception: pass
    tick=time.monotonic()
    image=renderer.draw(f)
    if image.mean()<2 or image.std()<4:raise ValueError(f'Empty frame {f}')
    Image.fromarray(image).save(folder/'temp.jpg',quality=96,subsampling=0)
    (folder/'temp.jpg').replace(path)
    count+=1
    with (out/'log.jsonl').open('a') as log: print(json.dumps({'frame':f,'width':width,'elapsed':time.monotonic()-tick}),file=log)
    if f%50==0: print(f,round(time.monotonic()-start,1),flush=True)
me=resource.getrusage(resource.RUSAGE_SELF)
stats=dict(width=width,frames=count,elapsed=time.monotonic()-start,cpu=me.ru_stime+me.ru_utime,rss_kib=me.ru_maxrss,device=renderer.device)
print(stats)
with (out/'runs.jsonl').open('a') as file:print(json.dumps(stats),file=file)
