"""Speech-driven caption track, audio mastering, overlays and full decode QC."""
import json,math,subprocess,time
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np, cv2
import soundfile as sf
import pyloudnorm as pyln
from scipy.ndimage import gaussian_filter1d
from scipy.signal import resample_poly
from speech import RATE
cv2.setNumThreads(2)

def audio(out,plan,music=True):
    voice,_=sf.read(out/'voice.wav')
    t=np.arange(len(voice))/RATE
    speech_peak=float(max(abs(voice)))
    detector=gaussian_filter1d(np.abs(voice[::480]),8)
    duck=1-.72*np.clip(np.repeat(detector,480)[:len(voice)]*24,0,1)
    score=np.zeros_like(t)
    if music:
        for j,freq in enumerate([82.407,123.47,164.814,246.942,293.665,369.994]):
            score+=.016*np.sin(2*np.pi*freq*t+.28*np.sin(1.48*t+j))*(1+.54*np.sin(t*1.63+j))
        for j in range(math.ceil(t[-1]/.416)):
            k=int(j*.416*RATE); u=t[:min(RATE,len(t)-k)]
            score[k:k+len(u)]+=.038*np.sin(2*np.pi*[493.88,369.99,329.63,739.99,587.33,369.99][j%6]*u)*np.exp(-6*u)*np.clip(110*u,0,1)
        score*=duck*np.clip(3*t,0,1)*np.clip(2*(t[-1]-t),0,1)
    effects=np.zeros_like(t)
    rng=np.random.default_rng(15)
    for row in plan:
        k=round((row['start']-1)*RATE/row['fps'])
        u=t[:min(RATE,len(t)-k)]
        pulse=np.exp(-10*u)*np.minimum(1,80*u)
        noise=gaussian_filter1d(rng.normal(size=len(u)),5)
        effects[k:k+len(u)]+=.07*noise*pulse
        if row['kind']=='scale':effects[k:k+len(u)]+=.045*pulse*np.sin(2*np.pi*980*u)
        if row['kind']=='water':
            for j in range(14):
                v=np.maximum(u-j*.061,0)
                effects[k:k+len(u)]+=.028*np.sin(2*np.pi*((480+j*40)*v+1240*v*v))*np.exp(-27*v)
        if row['kind']=='return':
            v=np.maximum(u-.944,0)
            effects[k:k+len(u)]+=.14*np.sin(2*np.pi*(100*v-60*v*v))*np.exp(-14*v)
    if plan[0]['kind']=='stroke':
        cues={r['word'].lower().strip('.,'):r['time'] for row in plan for r in row['words']}
        # A paper rasp under the writing and the short click of the moving shell.
        fiber=rng.normal(size=len(t))
        rasp=gaussian_filter1d(fiber,2)-gaussian_filter1d(fiber,7)
        lift=(plan[-1]['start']-1+.79*(plan[-1]['end']-plan[-1]['start']))/plan[-1]['fps']
        for start,end in [(0,(plan[1]['start']-1)/plan[1]['fps']),(cues['write'],lift)]:
            env=np.clip(np.minimum(t-start,end-t)*24,0,1)
            effects+=.047*rasp*env*(.65+.24*np.sin(12*t)+.11*np.cos(19*t))
        for start,hz in [(cues['inside']+.24,1320),(lift,880)]:
            v=np.maximum(t-start,0)
            effects+=.062*np.sin(2*np.pi*hz*v)*np.exp(-23*v)
    mix=voice+score+effects
    meter=pyln.Meter(RATE)
    mix*=10**((-16-meter.integrated_loudness(mix))/20)
    hot=np.abs(mix)>.69
    mix[hot]=np.sign(mix[hot])*(.69+.15*np.tanh((np.abs(mix[hot])-.69)/.15))
    mix*=min(1,.84/max(abs(mix)))
    sf.write(out/'soundtrack.wav',mix,RATE,subtype='PCM_24')
    return dict(source_peak=speech_peak,source_full_scale_samples=int((abs(voice)>=.9999).sum()),duration=len(t)/RATE)

@lru_cache(100)
def face(size,lang):
    fonts={'en':'dejavu/DejaVuSans-Bold','hi':'noto/NotoSansDevanagari-Bold','te':'noto/NotoSansTelugu-Bold'}
    return ImageFont.truetype('/usr/share/fonts/truetype/'+fonts[lang]+'.ttf',size)

def srt(t):
    s,ms=divmod(round(t*1000),1000)
    return f'{s//3600:02}:{s//60%60:02}:{s%60:02},{ms:03}'

def captions(out,plan,fps,lang):
    groups=[]
    records=[]
    font=face(23,lang)
    for row in plan:
        group=[]
        for rec in row['words']:
            if group and rec['time']<=group[-1]['time']+.035:
                rec['time']=min(row['end']/fps-.05,group[-1]['time']+.15)
                rec['timing_adjusted']=True
            w=rec['word']
            if group and (len(group)>=4 or font.getlength(' '.join(r['word'] for r in group)+' '+w)>307):
                groups.append(group);group=[]
            rec['frame']=max(row['start'],min(row['end'],1+round(rec['time']*fps)))
            group.append(rec)
            records.append(rec)
        if group:groups.append(group)
    lines=[]
    for i,g in enumerate(groups):
        end=groups[i+1][0]['time'] if i+1<len(groups) else plan[-1]['end']/fps
        lines.append(f"{i+1}\n{srt(g[0]['time'])} --> {srt(end)}\n"+' '.join(w['word'] for w in g)+'\n')
    (out/'Captions.srt').write_text('\n'.join(lines))
    (out/'Transcript.txt').write_text('\n'.join(row['text'] for row in plan)+'\n')
    (out/'Words.json').write_text(json.dumps(records,indent=2,ensure_ascii=False))
    return groups

@lru_cache(12)
def matte(width):
    h=width*16//9
    y,x=np.ogrid[:h,:width]
    return np.clip(1-.15*((x/width-.5)**2+(y/h-.5)**2)-.6*np.exp(-((y/h-.818)/.109)**2),0,1).astype('f')[:,:,None]

def frame(out,w,f,row,groups,lang,subs,style):
    image=cv2.imread(str(out/str(w)/f'{f:04}.jpg'))
    if image is None or image.std()<3:raise ValueError(f'Blank {f}')
    kind=row['kind'];t=(f-row['start'])/max(1,row['end']-row['start'])
    h=len(image)
    if kind in ['park','water','gap','return','coast','scale']:
        # Selective softness focused on high depth areas of the set.
        far=(image[:,:,0].astype('f')-image[:,:,2])/55
        m=np.clip(far-.07,0,1)*.6
        if kind in ('water','scale'):m*=.16
        soft=cv2.GaussianBlur(image,(0,0),w/230)
        image=cv2.convertScaleAbs(image*(1-m[:,:,None])+soft*m[:,:,None])
    if style=='cinematic':
        image=cv2.convertScaleAbs(image,alpha=1.055,beta=-5)
    a=matte(w) if subs else 1.
    if row['kind'] in ('stroke','socket','feed','roll','transfer','signature') and subs:
        # Keep the contact patch clear during the macro rack focus.
        a=.56+.44*(a[::-1] if kind=='feed' else a)
    image=Image.fromarray(np.clip(image[:,:,::-1]*a*row.get('gain',1),0,255).astype('uint8'))
    d=ImageDraw.Draw(image)
    k=w/360
    def xy(x,y):return (round(k*x),round(k*y))
    def label(x,y,text,pt=20,color='white',stroke=1,language='en'):
        d.text(xy(x,y),text,anchor='mm',fill=color,font=face(round(pt*k),language),
               stroke_width=round(k*stroke),stroke_fill='#081426')
    cyan='#69F1F5'; amber='#FFCE63'
    if row.get('lesson'):
        if kind=='globe':
            label(180,74,'GRAVITY OFF',31)
            label(180,111,'5 SECONDS',24,amber)
        elif kind=='spin':
            label(180,64,'THOUGHT EXPERIMENT',18,cyan)
            label(180,91,'Rigid Earth  •  No air drag',15)
        elif kind=='path':
            label(180,77,'AT THE EQUATOR',17)
            label(180,116,'465 m/s',32,amber)
            x=55+230*t
            d.line([xy(x-53,344),xy(x+22,344)],fill=amber,width=round(k*4))
            d.polygon([xy(x+32,344),xy(x+16,336),xy(x+16,352)],fill=amber)
            label(x,369,'EAST',13)
        elif kind=='gap':
            gap=.4239*(.69+.31*min(1,t*1.53))**2
            y=456-345*gap
            for p in [y,456]:d.line([xy(30,p),xy(62,p)],fill=amber,width=round(k*3))
            d.line([xy(39,y),xy(39,456)],fill=amber,width=round(k*3))
            label(180,75,f'{round(gap*100)} cm',29,amber,2)
            label(180,105,f'{5*(.69+.31*min(1,t*1.53)):.1f} s elapsed',15)
        elif kind=='water' and t>.37:label(180,78,'SURFACE TENSION',20,cyan,2)
        elif kind=='scale':label(180,75,'APPARENT WEIGHT',19,cyan,2)
    if subs:
        group=next((g for g in reversed(groups) if g[0]['frame']<=f),groups[0])
        if group[0]['frame']<=f:
            pt=23
            while pt>11 and face(round(pt*k),lang).getlength(' '.join(rec['word'] for rec in group))>w*.9:pt-=1
            font=face(round(pt*k),lang)
            lengths=[font.getlength(rec['word'])/k for rec in group]
            pad=font.getlength(' ')/k
            x=180-(sum(lengths)+pad*(len(group)-1))*.5
            active=max(j for j,g in enumerate(group) if g['frame']<=f)
            for j,(g,width) in enumerate(zip(group,lengths)):
                selected=active==j
                label(x+width/2,(116 if kind=='feed' else 518)-(2 if selected and f-g['frame']<3 else 0),g['word'],pt,
                      amber if selected else 'white',1.5,lang)
                x+=width+pad
    return image

def encode(out,w,fps,plan,lang='en',subs=True,music=True,style='cinematic'):
    started=time.monotonic()
    for r in plan:r['fps']=fps
    src=audio(out,plan,music)
    groups=captions(out,plan,fps,lang)
    file=out/('Preview.mp4' if w==360 else 'Film.mp4')
    tmp=out/'pending.mp4'
    board=Image.new('RGB',(720,math.ceil(len(plan)/3)*426),'#0D2034')
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{w*16//9}','-r',str(fps),
         '-i','pipe:0','-i',str(out/'soundtrack.wav'),'-c:v','libx264','-threads','4','-pix_fmt','yuv420p',
         '-crf','16','-preset','veryfast','-c:a','aac','-b:a','160k','-movflags','+faststart',str(tmp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for j,row in enumerate(plan):
            for f in range(row['start'],row['end']+1):
                im=frame(out,w,f,row,groups,lang,subs,style)
                if f==(row['start']+row['end'])//2:
                    thumb=im.resize((240,426))
                    ImageDraw.Draw(thumb).text((6,4),f"{j+1:02}  {row['kind'].upper()}  {(row['start']-1)/fps:.2f}s",font=face(11,'en'),stroke_width=1,stroke_fill='black')
                    board.paste(thumb,(j%3*240,j//3*426))
                p.stdin.write(im.tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('FFmpeg failed')
    try:
        result=verify(tmp,w,fps,plan,src)
    except OverflowError:
        # AAC reconstruction can overshoot between samples. Keep the video bitstream.
        wav=out/'soundtrack.wav'
        data,rate=sf.read(wav)
        sf.write(wav,.81*data,rate,subtype='PCM_24')
        corrected=out/'gain-corrected.mp4'
        subprocess.run(['ffmpeg','-v','error','-y','-i',tmp,'-i',wav,'-map','0:v','-map','1:a','-c:v','copy',
                        '-c:a','aac','-b:a','160k','-movflags','+faststart',corrected],check=True)
        corrected.replace(tmp)
        result=verify(tmp,w,fps,plan,src)
        result['automatic_gain_correction']=.81
    tmp.replace(file)
    board.save(out/'Storyboard.jpg',quality=94)
    result['master_seconds']=time.monotonic()-started
    (out/f'check-{w}.json').write_text(json.dumps(result,indent=2))
    print(result)

def verify(path,w,fps,plan,src):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))
    v,a=info['streams'][:2]
    assert (v['width'],v['height'],v['avg_frame_rate'],v['codec_name'],a['codec_name'])==(w,w*16//9,f'{fps}/1','h264','aac')
    drift=abs(float(v['duration'])-float(a['duration']))
    if drift>1/fps+.001:raise ValueError('Drift')
    clip=cv2.VideoCapture(str(path));last=None;diffs=[];low=[]
    while True:
        ok,img=clip.read()
        if not ok:break
        gray=cv2.cvtColor(cv2.resize(img,(128,224)),cv2.COLOR_BGR2GRAY)[:170]
        low.append(float(gray.mean()))
        if last is not None:diffs.append(cv2.absdiff(gray,last).mean())
        last=gray
    clip.release()
    if len(low)!=plan[-1]['end'] or min(low)<3:raise ValueError('Frame count or black frame failure')
    decoded=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',path,'-f','f32le','-ac','1','-ar','48000','-']),dtype='f')
    from scipy.signal import correlate
    master,_=sf.read(path.parent/'soundtrack.wav')
    n=min(len(decoded),len(master))
    lag=int(np.argmax(correlate(decoded[:n],master[:n],method='fft'))-n+1)
    peak=float(np.max(np.abs(resample_poly(decoded,4,1))))
    if peak>=1:raise OverflowError('Reconstructed peak exceeds full scale')
    if not np.isfinite(peak) or peak<.005 or abs(lag)>RATE/fps:raise ValueError('Audio failure')
    words=[word for row in plan for word in row['words']]
    offsets=[abs((word['frame']-1)/fps-word['time']) for word in words]
    if max(offsets)>1/fps+.001:raise ValueError('Caption timing')
    return dict(width=w,height=w*16//9,fps=fps,frames=len(low),duration=float(v['duration']),av_end_difference_ms=1000*drift,
                audio_alignment_samples=lag,caption_rounding_max_ms=round(1000*max(offsets),3),recognized_words=sum(r['recognized'] for r in words),
                caption_words=len(words),min_luma=min(low),identical_downsampled_pairs=sum(int(d==0) for d in diffs),
                lufs=float(pyln.Meter(RATE).integrated_loudness(decoded)),oversampled_peak=peak,**{'source':src})

if __name__=='__main__':
    import sys
    out=Path('build/gravity')
    plan=json.loads((out/'beats.json').read_text())
    for row in plan:row['lesson']=True
    encode(out,int(sys.argv[1]),24,plan)
