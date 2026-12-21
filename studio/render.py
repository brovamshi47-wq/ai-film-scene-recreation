import bpy,sys,time,json
from pathlib import Path
folder=Path(bpy.data.filepath).parent
s=bpy.context.scene
frames=folder/'frames'
frames.mkdir(exist_ok=True)
for i in map(int,sys.argv[sys.argv.index('--')+2:]):
    t=time.monotonic()
    s.frame_set(i)
    s.render.filepath=str(frames/'pending.png')
    bpy.ops.render.render(write_still=True)
    (frames/'pending.png').replace(frames/f'f{i:04}.png')
    with (folder/'frames.jsonl').open('a') as log:
        print(json.dumps(dict(frame=i,elapsed=time.monotonic()-t)),file=log)
