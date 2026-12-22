"""Blender animation and resumable CPU passes. Use a fresh folder for new edits."""
from motion import *
from anatomy import diagram
import os,time,resource
def light(focus):
    for pos,power,area,color in [((-.7,-1,1.35),43,.74,(1,.84,.71)),((1,.32,.44),36,.6,(.64,.9,1))]:
        d=bpy.data.lights.new('Softbox','AREA')
        d.energy=power;d.size=area;d.color=color
        l=item('Softbox',d,V(pos)+V(focus))
        l.rotation_euler=(-V(pos)).to_track_quat('-Z','Y').to_euler()
def build(out,plan):
    sc=setup()
    a=make();cast(a)
    light((0,-.08,1.48))
    for row in plan[:4]+plan[-3:]:hero(row)
    bpy.data.collections['Portrait'].asset_mark()
    bpy.data.texts.new('Rig notes').write('Alex | Body is the weighted FK skeleton. Edit the shape keys on Alex | Dermis. Eye and brow pivots, mandible, gum and camera paths have separate keys. First 148 frames include pickup, chewing and swallowing. The last 116 include gestures and smile. Clear animation on a duplicate before reuse.')
    sc.frame_set(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Character.blend'),compress=True)
    diagram(plan)
    for i,name in enumerate(['GI','Peristalsis'],1):
        stage(name);light((0,0,0))
        parent=item(name+' | Offset')
        parent.location.x=i*12
        for ob in bpy.data.collections[name].objects:
            if ob!=parent and ob.parent is None:
                ob.parent=parent
                if ob.type=='CAMERA':ob['center']=V(ob['center'])+parent.location
    sc.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Gravity.blend'),compress=True)
def run(out,w,mode):
    out=out.resolve()
    plan=json.loads((out/'beats.json').read_text())
    start=time.monotonic()
    if mode=='proof':build(out,plan)
    else:bpy.ops.wm.open_mainfile(filepath=str(out/'Gravity.blend'))
    folder=out/str(w);folder.mkdir(exist_ok=True)
    count=0
    raster_width=720 if w==360 else 1080
    lens=Lens(raster_width,raster_width*16//9)
    frames=range(1,721)
    if mode=='proof':frames=[5,23,38,71,87,130,176,223,306,386,431,465,524,586,630,698]
    board=[]
    for f in frames:
        file=folder/f'{f:04}.jpg'
        if mode!='proof' and file.exists():
            try:
                with Image.open(file) as image:
                    image.load()
                    if image.size==(w,w*16//9) and image.convert('L').getextrema()[1]>40:continue
            except OSError:pass
        pic=Image.fromarray(lens.draw(f))
        if raster_width>w:pic=pic.resize((w,w*16//9),Image.Resampling.LANCZOS)
        if mode=='proof':board.append(np.asarray(pic.resize((180,320))))
        else:
            pic.save(folder/'current.jpg',quality=96,subsampling=0)
            (folder/'current.jpg').replace(file)
        count+=1
        if count%48==0:print(count,round(time.monotonic()-start,2),flush=True)
    if mode=='proof':Image.fromarray(np.vstack([np.hstack(board[j:j+4]) for j in range(0,len(board),4)])).save(out/'Proof.jpg',quality=95)
    me=resource.getrusage(resource.RUSAGE_SELF)
    stats=dict(internal_width=raster_width,mode=mode,width=w,frames=count,elapsed=time.monotonic()-start,cpu=me.ru_utime+me.ru_stime,rss_kib=me.ru_maxrss,device=lens.device)
    with (out/'performance.jsonl').open('a') as h:print(json.dumps(stats),file=h)
    print(stats)
if __name__=='__main__':run(Path(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
