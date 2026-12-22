"""Run locally or from manual Actions. No online media service is used."""
from pathlib import Path
import argparse,fcntl,hashlib,sys,os,json,re,subprocess,shutil,time
from urllib.parse import urlparse
import numpy as np
import cv2,soundfile as sf
from speech import HERE,timeline
from lesson import research,annotate,select
from master import encode
sys.path.insert(0,str(HERE.parent/'studio'))
from reference import analyze,features
from textures import create
from engine import save
from film import match_luma,split

def local(value,out,label):
    if not value:return None
    if value.startswith('https://'):
        url=urlparse(value)
        if url.netloc!='raw.githubusercontent.com' or url.query or url.fragment:
            raise ValueError('Only public raw.githubusercontent.com URLs accepted. Keep private files local.')
        dest=out/(label+Path(url.path).suffix)
        subprocess.run(['curl','-fsS','--max-time','120','--max-filesize','104857600',value,'-o',dest],check=True)
        return dest
    p=Path(value).resolve()
    if os.getenv('GITHUB_ACTIONS')=='true' and not p.is_relative_to(HERE.parent/'films'):
        raise ValueError('Use public media under films/ or public raw GitHub URLs.')
    if not p.is_file() or p.stat().st_size>104857600:raise ValueError('Missing file or larger than 100 MiB')
    return p

def assets(out):
    for name in ['sky.png','earth.png']:
        target=out/name
        if not target.exists():
            reusable=HERE.parent/'build/astronaut'/name
            if reusable.exists():shutil.copyfile(reusable,target)
            else:create(out);break

def measure_reference(pic):
    gray=cv2.cvtColor(pic,cv2.COLOR_BGR2GRAY)
    small=cv2.resize(gray,(240,320))
    edges=cv2.Canny(small,60,135)
    contours,_=cv2.findContours(edges,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    lines=cv2.HoughLinesP(edges,1,np.pi/180,36,minLineLength=40,maxLineGap=6)
    boxes=[cv2.boundingRect(c) for c in contours if cv2.contourArea(c)>180]
    faces=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml').detectMultiScale(gray)
    h,w=small.shape
    return dict(face_candidates=len(faces),region_boxes_240x320=sorted(boxes,key=lambda x:-x[2]*x[3])[:8],
                lines=[] if lines is None else lines[:8,0].tolist(),
                key_direction='left' if small[:,:w//2].mean()>small[:,w//2:].mean() else 'right',
                highlight_fraction=float((gray>227).mean()),depth='Estimated from luminance. Occluded faces, material type and true scale unknown.')

def invoke(args):
    exe=os.getenv('BLENDER_PYTHON','/workspace/.film5/bin/python')
    if not Path(exe).exists():exe=sys.executable
    subprocess.run([exe,*map(str,args)],check=True)

def plan_film(args,out,voice,reference):
    refs=[]
    if args.mode in ['image','video']:
        if not reference:raise ValueError('Select a reference file')
        refs=analyze(reference,args.mode,out)
        if len(refs)>75:raise ValueError('Maximum 75 reference cuts')
        for i,ref in enumerate(refs):
            pic=cv2.imread(str(out/('reference.png' if args.mode=='image' else f'ref-{i}.jpg')))
            ref.update(measure_reference(pic))
        save(out/'Analysis.json',refs)
    if args.mode=='short' and not voice:
        beats=research(out,args.text or 'gravity',args.duration,online='gravity' in (args.text or 'gravity').lower())
    elif voice:beats=[]
    else:
        words=split(args.text)
        if not words:raise ValueError('Supply original narration as text or a voice file')
        beats=[(select(t,i),t) for i,t in enumerate(words)]
    if args.mode=='voice' and not voice:raise ValueError('A voice file is required. No voice is synthesized here.')
    rows=timeline(out,beats,args.duration,args.fps,voice,args.language)
    if rows[0].get("kind")=="stroke":
        for row in rows:row.pop("heard",None)
    annotate(rows)
    for i,row in enumerate(rows):
        row.update(lesson=args.mode=='short' and not voice and 'gravity' in (args.text or 'gravity').lower() and args.duration==30,
                   person=args.person,outfit=args.outfit,talk=bool(voice) or args.mode=='story')
        if args.mode=='image':row['kind']='image'
        if args.mode=='video':
            ref=refs[i%len(refs)]
            row.update(arm_samples=ref['arm_samples'],pan=ref['pan'])
            if any(ref['arm_samples']):row['kind']='park'
    if args.mode=='video' and not voice and len(refs)==len(rows):
        # Keep spoken words intact. Snap to a detected cut only within a silence.
        cumulative=0
        for i in range(1,len(rows)):
            cumulative+=refs[i-1]['duration']
            candidate=round(args.fps*args.duration*cumulative/sum(r['duration'] for r in refs))
            if rows[i-1]['words'][-1]['time']+.35<candidate/args.fps<=rows[i]['words'][0]['time']:
                rows[i-1]['end']=candidate
                rows[i]['start']=candidate+1
    audio,rate=sf.read(out/'voice.wav')
    sf.write(out/'envelope.wav',audio,rate)
    save(out/'beats.json',rows)
    return rows

def process(args,out):
    voice=local(args.voice,out,'voice-input')
    ref=local(args.image if args.mode=='image' else args.video,out,'reference-input')
    spec={k:v for k,v in vars(args).items() if k not in ('voice','image','video','out','resolution','subtitles','music','style','stage')}
    sig=hashlib.sha256(json.dumps(spec,sort_keys=True).encode())
    for p in [*sorted(HERE.glob('*.py')),*sorted(HERE.glob('*.json')),*sorted((HERE/'assets').glob('*')),voice,ref]:
        if p and p.is_file():sig.update(p.read_bytes())
    ident=sig.hexdigest()
    state=out/'checkpoint.json'
    if state.exists():
        last=json.loads(state.read_text())
        if last['id']!=ident:raise ValueError('Inputs changed. Use a separate output directory to preserve the previous project.')
    else:last={'id':ident,'done':[]}
    def mark(name):
        if name not in last['done']:last['done'].append(name)
        last['updated_unix']=time.time()
        last.pop('failed',None)
        save(state,last)
    if shutil.disk_usage(out).free < 3*1024**3:raise RuntimeError('Less than 3 GiB free')
    if not (args.mode=="short" and not voice and "ballpoint" in args.text.lower()):assets(out)
    try:
        if 'plan' in last['done'] and all((out/n).exists() for n in ['beats.json','voice.wav','envelope.wav']):
            rows=json.loads((out/'beats.json').read_text())
        else:
            rows=plan_film(args,out,voice,ref)
            mark('plan')
        if args.stage=='plan':return
        for w in sorted({360,args.resolution}):
            for attempt in range(2):
                try:
                    invoke([HERE/'draw.py',out,w,args.fps])
                    break
                except subprocess.CalledProcessError:
                    if attempt:raise
            mark(f'render-{w}')
            if (out/'Analysis.json').exists():
                refs=json.loads((out/'Analysis.json').read_text())
                comp=[]
                for i,row in enumerate(rows):
                    mid=(row['start']+row['end'])//2
                    sample=cv2.imread(str(out/str(w)/f'{mid:04}.jpg'))
                    target=refs[i%len(refs)]
                    row['gain'],residuals=match_luma(sample,target['luma'])
                    comp.append(dict(shot=i+1,iterations=residuals,edge_center_delta=features(sample)['edge_center']-target['edge_center']))
                    before=cv2.imread(str(out/('reference.png' if args.mode=='image' else f'ref-{i%len(refs)}.jpg')))
                    cv2.imwrite(str(out/f'comparison-{i}.jpg'),np.hstack([cv2.resize(before,(w,len(sample))),cv2.convertScaleAbs(sample,alpha=row['gain'])]))
                save(out/'comparison.json',comp)
            encode(out,w,args.fps,rows,args.language,args.subtitles=='on',args.music=='on',args.style)
            mark(f'checked-{w}')
            if args.stage=='preview':break
        invoke([HERE/'package.py',out,w])
        mark('export')
    except Exception as e:
        last['failed']=type(e).__name__
        save(state,last)
        raise

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key,options in dict(mode=['short','story','video','image','voice'],language=['en','hi','te'],
                            style=['cinematic','natural'],music=['on','off'],subtitles=['on','off'],
                            stage=['film','preview','plan'],person=['female','male'],outfit=['coral','blue','lab','green']).items():
        p.add_argument('--'+key,choices=options,default=options[0])
    for key in ['text','voice','image','video']:p.add_argument('--'+key,default='')
    p.add_argument('--out',type=Path,default=Path('build/production'))
    p.add_argument('--duration',type=int,choices=[10,15,30,60],default=30)
    p.add_argument('--fps',type=int,choices=[24,30],default=24)
    p.add_argument('--resolution',type=int,choices=[360,720,1080],default=720)
    args=p.parse_args()
    out=args.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    with (out/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        process(args,out)
