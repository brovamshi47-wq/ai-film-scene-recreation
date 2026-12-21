"""Command line entry point for the CPU film studio."""
import argparse, json, re, math, fcntl
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import numpy as np
import cv2
from engine import HERE, run, save, frame, blender, digest
from textures import create
from post import speech, finish, caption, compose, FONT
from reference import analyze,features

def split(text):
    parts=re.split(r'(?<=[.!?])\s+|\n+',text.strip())
    return [' '.join(p.split()[i:i+9]) for p in parts for i in range(0,len(p.split()),9)]

def choose(line,i):
    if re.search(r'planet|orbit|spacecraft|satellite|earth|gravity',line,re.I): return 'orbit'
    if re.search(r'ground|rock|moon|surface|landed|crater',line,re.I): return 'surface'
    return ['portrait','orbit','drift'][i%3]

def draft(args,out):
    if args.mode=='short' and not args.text:
        lines=json.loads((HERE/'astronaut.json').read_text())
        shots=[dict(start=l['start'],end=l['end'],type=k) for l,k in zip(lines,['portrait','orbit','drift'])]
        return {'shots':shots,'accent':'FF511B'},lines
    refs=[]
    if args.mode in ['image','video']:
        if not args.reference: raise ValueError('Provide --reference with a local file')
        refs=analyze(args.reference,args.mode,out)
        save(out/'analysis.json',refs)
    words=split(args.text or '')
    if not words and not refs: raise ValueError('Provide --text for story mode')
    lines,shots=[],[]
    start=1
    for i in range(max(len(refs),len(words))):
        data=refs[i%len(refs)] if refs else {}
        text=words[i] if i<len(words) else ('Light and shadow reveal the shape.' if args.mode=='image'
                else 'Watch the motion in this shot.')
        kind=choose(text,i)
        if args.mode=='video' and any(data['arm_samples']): kind='portrait'
        if args.mode=='image': kind='relief'
        length=max(len(speech(text))/48000+.42,data.get('duration',0))
        end=start+math.ceil(length*24)-1
        lines.append(dict(start=start,end=end,text=text))
        shot=dict(start=start,end=end,type=kind)
        if args.mode=='video':
            shot.update(tilt=data['tilt'],arm_samples=data['arm_samples'])
        shots.append(shot)
        start=end+1
    return dict(shots=shots,accent=refs[0]['accent'] if refs else 'FF511B',extended=True),lines

def match_luma(image,target):
    # Bounded feedback to keep highlights and the original shot readable.
    gain=1.0
    errors=[]
    for step in range(5):
        value=features(np.clip(image.astype('f')*gain,0,255).astype('uint8'))['luma']
        errors.append(round(value-target,2))
        if abs(errors[-1])<2 or step==4: break
        improved=float(np.clip(gain*(target/max(value,1))**.72,.72,1.32))
        if improved==gain: break
        gain=improved
    return gain,errors

def storyboard(out,plan,lines,rendered=False,mode='short'):
    panels=[]
    comparisons=[]
    for i,(shot,line) in enumerate(zip(plan['shots'],lines)):
        mid=(shot['start']+shot['end'])//2
        if rendered:
            panel=Image.fromarray(compose(out,mid,caption(line))).resize((216,384))
        else:
            panel=Image.new('RGB',(216,384),'#08182B')
            d=ImageDraw.Draw(panel)
            if shot['type']=='orbit':
                d.ellipse((17,88,199,270),outline='cyan',width=2)
                d.ellipse((46,117,170,241),fill='#237BB1')
                d.rectangle((69,78,147,98),fill='#9FDBF2')
            elif shot['type']=='relief':
                panel.paste(ImageOps.contain(Image.open(out/'reference.png'),(208,250)),(4,54))
            else:
                d.ellipse((69,44,147,122),fill='white')
                d.ellipse((76,58,140,110),fill='#E59225')
                d.rounded_rectangle((68,119,148,212),radius=11,fill='white')
                for x in [-1,1]:
                    d.line((108+33*x,131,108+72*x,191),fill='white',width=18)
                    d.line((108+16*x,209,108+29*x,272),fill='white',width=22)
            panel.paste(Image.fromarray(caption(line).astype('uint8')).resize(panel.size),(0,0),
                        Image.fromarray(caption(line).astype('uint8')).resize(panel.size).getchannel('A'))
        d=ImageDraw.Draw(panel)
        d.text((9,9),f"{i+1:02d}   {shot['type'].upper()}   {shot['start']}–{shot['end']}",
               font=ImageFont.truetype(FONT,12),fill='white',stroke_width=1,stroke_fill='black')
        if rendered and mode in ('image','video'):
            refs=json.loads((out/'analysis.json').read_text())
            ref=i%len(refs)
            pic=out/('reference.png' if mode=='image' else f'ref-{ref}.jpg')
            before=ImageOps.pad(Image.open(pic),panel.size)
            raw=cv2.imread(str(frame(out,mid)))
            actual=features(raw)
            line['gain'],errors=match_luma(raw,refs[ref]['luma'])
            panel=Image.fromarray(compose(out,mid,caption(line),line['gain'])).resize((216,384))
            pair=Image.new('RGB',(432,384))
            pair.paste(before)
            pair.paste(panel,(216,0))
            panel=pair

            comparisons.append(dict(shot=i+1,luma_error_per_iteration=errors,gain=line['gain'],
                                    edge_center_delta=actual['edge_center']-refs[ref]['edge_center']))
        panels.append(panel)
    w,h=panels[0].size
    cols=min(3,len(panels))
    sheet=Image.new('RGB',(cols*w,h*math.ceil(len(panels)/cols)))
    for i,panel in enumerate(panels): sheet.paste(panel,((i%cols)*w,(i//cols)*h))
    sheet.save(out/('preview.jpg' if rendered else 'storyboard.jpg'),quality=94)
    if comparisons: save(out/'comparison.json',comparisons)

def main(args,out):
    edit=out/'studio.blend'
    mark=out/'edit.json'
    if edit.exists() and mark.exists() and digest([edit])!=json.loads(mark.read_text())['hash']:
        raise RuntimeError('Edited cut detected. Use a new --out folder to protect your work.')
    plan,lines=draft(args,out)
    if args.corrections:
        changes=json.loads(args.corrections.read_text())
        for key,values in changes.items():
            ix=int(key)-1
            if not 0<=ix<len(lines): raise ValueError('Invalid shot index')
            if not set(values)<=set(['type','tilt','arms','text','zoom']): raise ValueError('Invalid correction')
            if 'text' in values:
                text=values.pop('text')
                lines[ix].update(text=text)
                lines[ix].pop('lines',None)
            if 'type' in values and values['type'] not in ('portrait','drift','surface','orbit'):
                raise ValueError('Unknown template')
            plan['shots'][ix].update(values)
            if values: plan['extended']=True
    save(out/'script.json',lines)
    # Compare semantic content so changing indentation never invalidates a render.
    if not (out/'plan.json').exists() or json.loads((out/'plan.json').read_text())!=plan:
        save(out/'plan.json',plan)
    storyboard(out,plan,lines)
    if args.stage=='board': return
    if not (out/'sky.png').exists() or not (out/'earth.png').exists(): create(out)
    mids=[(sh['start']+sh['end'])//2 for sh in plan['shots']]
    run(out,mids if args.stage=='preview' else None)
    storyboard(out,plan,lines,True,args.mode)
    save(out/'script.json',lines)
    if args.stage=='film':
        finish(out,lines)
        blender(out,'edit')
        save(mark,{'hash':digest([edit])})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=['story','short','video','image'],default='short')
    p.add_argument('--text',help='Spoken sentences in English')
    p.add_argument('--reference',type=Path)
    p.add_argument('--out',type=Path)
    p.add_argument('--corrections',type=Path)
    p.add_argument('--stage',choices=['board','preview','film'],default='film')
    args=p.parse_args()
    name='astronaut' if args.mode=='short' and not args.text else args.mode
    out=(args.out or Path('build')/name).resolve()
    out.mkdir(parents=True,exist_ok=True)
    with (out/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        main(args,out)
