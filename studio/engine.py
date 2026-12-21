"""Blender subprocess management, timings and restartable frames (Linux)."""
from pathlib import Path
import sys, time, os, subprocess, json, hashlib
from PIL import Image

HERE=Path(__file__).resolve().parent

def save(path, data):
    temp=path.with_suffix('.new')
    temp.write_text(json.dumps(data,indent=2))
    temp.replace(path)

def digest(paths):
    h=hashlib.sha256()
    for p in paths:
        h.update(p.read_bytes())
    return h.hexdigest()

def blender(out,script,frames=()):
    args=['blender','-b']
    if script in ('render','edit'): args.append(str(out/'film.blend'))
    args += ['-t','4','--python-exit-code','1','-P',str(HERE/(script+'.py')),'--',str(out),*map(str,frames)]
    start=time.monotonic()
    with (out/'blender.log').open('ab') as log:
        p=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
        _,status,usage=os.wait4(p.pid,0)
        p.returncode=os.waitstatus_to_exitcode(status)
    stats=dict(stage=script,requested=len(frames),wall_seconds=round(time.monotonic()-start,3),
               cpu_seconds=round(usage.ru_utime+usage.ru_stime,3),peak_rss_kib=usage.ru_maxrss,exit=p.returncode)
    with (out/'metrics.jsonl').open('a') as f: print(json.dumps(stats),file=f)
    print(stats,flush=True)
    if p.returncode:
        raise RuntimeError((out/'blender.log').read_text()[-1600:])

def valid(path):
    try:
        with Image.open(path) as im:
            im.load()
            return im.size==(360,640) and max(im.convert('L').getextrema())>28
    except (OSError,ValueError): return False

def frame(out,i):
    return out/'frames'/f'f{i:04}.png'

def run(out,selected=None):
    plan=json.loads((out/'plan.json').read_text())
    sources=[HERE/'scene.py',HERE/'render.py',out/'plan.json',out/'earth.png',out/'sky.png']
    extended=plan.get('extended',False)
    if extended: sources.append(HERE/'extended.py')
    if (out/'reference.png').exists(): sources.append(out/'reference.png')
    version=digest(sources)
    state=out/'checkpoint.json'
    last=json.loads(state.read_text()) if state.exists() else {}
    project=out/'film.blend'
    if project.exists() and last.get('project') and digest([project])!=last['project']:
        raise RuntimeError('Edited project detected. Use a new output folder to preserve edits.')
    if last.get('version')!=version or not project.exists():
        blender(out,'extended' if extended else 'scene')
        if (out/'frames').exists():
            (out/'frames').rename(out/('previous-'+str(time.time_ns())))
        last={'version':version,'project':digest([project])}
        save(state,last)
    if digest([project])!=last.get('project'):
        raise RuntimeError('Edited project detected. Use a new output folder to preserve edits.')
    wanted=selected or list(range(1,plan['shots'][-1]['end']+1))
    for attempt in range(2):
        need=[i for i in wanted if not valid(frame(out,i))]
        if not need: break
        try: blender(out,'render',need)
        except RuntimeError:
            if attempt: raise
    if any(not valid(frame(out,i)) for i in wanted):
        raise RuntimeError('Incomplete render. Rerun to resume.')
    last['verified_frames']=[i for i in range(1,plan['shots'][-1]['end']+1) if valid(frame(out,i))]
    save(state,last)

if __name__=='__main__':
    run(Path(sys.argv[1]).resolve())
