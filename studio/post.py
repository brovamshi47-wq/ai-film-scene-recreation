"""Local speech, caption typesetting, synthetic score, mux and decoded-media checks."""
import json, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
import cv2
import soundfile as sf
import pyloudnorm as pyln
from PIL import Image, ImageDraw, ImageFont
from engine import frame,save

RATE=48000
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

def command(*args,**options):
    return subprocess.run(['ffmpeg','-nostdin','-v','error','-y',*args],check=True,**options)

def speech(words,voice='slt'):
    if voice not in ('slt','rms','awb','kal16'): raise ValueError('Unknown Flite voice')
    with tempfile.TemporaryDirectory() as temp:
        Path(temp,'text.txt').write_text(words)
        command('-f','lavfi','-i',f'flite=textfile=text.txt:voice={voice}','-ar',str(RATE),'voice.wav',cwd=temp)
        samples,_=sf.read(Path(temp,'voice.wav'))
        if not len(samples) or max(abs(samples))<.005: raise ValueError('Empty speech')
        return samples

def stamp(f):
    ms=round(f*1000/24)
    return f'{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}'

def audio(out,script,total):
    narration=np.zeros(total*2000)
    entries=[]
    for i,line in enumerate(script):
        voice=speech(line['text'],line.get('voice','slt'))
        duration=(line['end']-line['start']+1)/24
        speed=max(1,len(voice)/RATE/(duration-.18))
        if speed>1.38: raise ValueError('Too much speech for this shot. Shorten: '+line['text'])
        if speed>1:
            voice=np.frombuffer(command('-f','f32le','-ar',str(RATE),'-i','pipe:0','-af',
                f'atempo={speed:.5f}','-f','f32le','pipe:1',input=voice.astype('f').tobytes(),
                stdout=subprocess.PIPE).stdout,dtype='f')
        start=(line['start']-1)*2000+max(0,round((duration*RATE-len(voice))*.38))
        narration[start:start+len(voice)] = voice*(.8/max(abs(voice)))
        entries.append(f"{i+1}\n{stamp(line['start']-1)} --> {stamp(line['end'])}\n"+line['text']+'\n')
    (out/'captions.srt').write_text('\n'.join(entries))
    t=np.arange(len(narration))/RATE
    score=np.zeros_like(t)
    for j,f in enumerate([110,164.814,220,277.183,329.628,493.883]):
        score+=.009*np.sin(2*np.pi*f*t+.7*np.sin(t*1.6+j))*(1+.5*np.cos(t*1.8+j))
    for i,line in enumerate(script):
        u=t-(line['start']-1)/24
        f=[659.255,493.883,880][i%3]
        score+=.023*np.sin(2*np.pi*f*u)*np.exp(-np.maximum(u,0)*2.1)*np.clip(35*u,0,1)
    score*=np.clip(t*3,0,1)*np.clip((total/24-t)*1.6,0,1)
    mix=narration+score
    meter=pyln.Meter(RATE)
    mix=pyln.normalize.loudness(mix,meter.integrated_loudness(mix),-16)
    mix*=min(1,.86/np.max(abs(mix)))
    sf.write(out/'soundtrack.wav',mix,RATE)

def caption(line):
    size=2
    layer=Image.new('RGBA',(720,1280))
    d=ImageDraw.Draw(layer)
    for y in range(391,640):
        d.line((0,2*y,720,2*y),fill=(2,8,20,round(225*min(1,(y-391)/164))),width=2)
    lines=line.get('lines')
    for pt in range(24,12,-1):
        font=ImageFont.truetype(FONT,pt*size)
        if not line.get('lines'):
            lines=['']
            for word in line['text'].split():
                if font.getlength((lines[-1]+' '+word).strip())>620: lines.append(word)
                else: lines[-1]=(lines[-1]+' '+word).strip()
        if len(lines)<=3 and all(font.getlength(x)<=636 for x in lines): break
    if len(lines)>3 or any(font.getlength(x)>636 for x in lines):
        raise ValueError('Caption too long')
    for n,txt in enumerate(lines):
        y=511+(n-(len(lines)-1)/2)*(pt+7)
        d.text((360,y*2),txt,anchor='mm',font=font,stroke_width=3,stroke_fill=(1,8,17,190),
               fill='#74F1FF' if n==line.get('highlight',len(lines)-1) else '#FFFFFF')
    return np.asarray(layer.resize((360,640),Image.Resampling.LANCZOS),dtype='f')

def compose(out,i,overlay,gain=1.0):
    bgr=cv2.imread(str(frame(out,i)))
    # Remove isolated sample noise without smoothing silhouette edges.
    median=cv2.medianBlur(bgr,3)
    diff=np.abs(bgr.astype('f')-median)
    bgr=np.where(diff>38,.8*median+.2*bgr,bgr)
    alpha=overlay[:,:,3:]/255
    return np.clip(bgr[:,:,::-1]*gain*(1-alpha)+overlay[:,:,:3]*alpha,0,255).astype('uint8')

def finish(out,script):
    total=script[-1]['end']
    audio(out,script,total)
    path=out/'pending.mp4'
    args=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','360x640','-r','24',
          '-i','pipe:0','-i',str(out/'soundtrack.wav'),'-c:v','libx264','-crf','16','-pix_fmt','yuv420p',
          '-preset','medium','-movflags','+faststart','-c:a','aac','-b:a','160k',str(path)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for line in script:
            overlay=caption(line)
            for i in range(line['start'],line['end']+1):
                proc.stdin.write(compose(out,i,overlay,line.get('gain',1)).tobytes())
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('Encoding failed')
    report=verify(path,total)
    path.replace(out/'film.mp4')
    save(out/'verification.json',report)
    print(report)

def verify(path,total):
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))
    v,a=meta['streams'][:2]
    if (v['width'],v['height'],v['avg_frame_rate'],v['codec_name'],a['codec_name'])!=(360,640,'24/1','h264','aac'):
        raise ValueError('Unexpected format')
    if any(abs(float(stream['duration'])-total/24)>.04 for stream in (v,a)):
        raise ValueError('Unexpected duration')
    clip=cv2.VideoCapture(str(path))
    prev=None
    brightness=[]
    diffs=[]
    while True:
        ok,im=clip.read()
        if not ok: break
        gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)[:435]
        brightness.append(gray.mean())
        if prev is not None: diffs.append(cv2.absdiff(gray,prev).mean())
        prev=gray
    clip.release()
    audio_bytes=command('-i',str(path),'-f','f32le','-ar',str(RATE),'-ac','1','pipe:1',stdout=subprocess.PIPE).stdout
    sound=np.frombuffer(audio_bytes,dtype='f')
    level=pyln.Meter(RATE).integrated_loudness(sound)
    if len(brightness)!=total or min(brightness)<3 or min(diffs)<.01 or not -32<level<-9 or abs(sound).max()>=1:
        raise ValueError(f'Media QC: {len(brightness)} frames, {min(brightness)=}, {min(diffs)=}, {level=}')
    return dict(frames=total,seconds=total/24,format='H.264 360x640 24fps + AAC',min_luma=float(min(brightness)),
                min_frame_change=float(min(diffs)),lufs=float(level),peak=float(abs(sound).max()))
