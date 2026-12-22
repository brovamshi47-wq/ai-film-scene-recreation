"""Final independent frame, speech, caption and timing checks."""
from pathlib import Path
import subprocess,json,sys,re
import cv2 as cv
import numpy as np
from scipy.signal import correlate
import soundfile as sf
def verify(out,mp3):
    read=lambda f:json.loads((out/f).read_text())
    def audio(f):
        return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(f),'-vn','-ac','1','-ar','48000','-f','f32le','-']),dtype='f')
    raw=audio(mp3);keep=np.ones(len(raw),bool)
    for t,sec in read('Conform.json')['cuts']:keep[round(t*48000):round((t+sec)*48000)]=False
    source,rate=sf.read(out/'voice.wav',dtype='float32')
    assert rate==48000 and np.array_equal(raw[keep],source)
    decoded=audio(out/'Film.mp4')[:len(source)]
    offsets=[]
    for i in range(0,len(source),rate*3):
        a=source[i:i+3*rate];b=decoded[i:i+3*rate]
        offsets.append(int(np.argmax(correlate(b,a,method='fft'))-len(a)+1))
    assert max(map(abs,offsets))<48000/24
    timeline=read('beats.json')
    words=read('Words.json')
    script=(out/'Script.txt').read_text().split()
    assert script==[w['word'] for w in words]
    assert all(x['time']<y['time'] for x,y in zip(words,words[1:]))
    cues=(out/'Captions.srt').read_text().strip().split('\n\n')
    assert script==[t for g in cues for t in ' '.join(g.splitlines()[2:]).split()]
    assert len(cues)==31
    assert all((out/'720'/f'{n:04}.jpg').exists() for n in range(1,721))
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',out/'Film.mp4','-f','null','-'],check=True)
    cuts=[r['start'] for r in timeline[1:]]
    cap=cv.VideoCapture(str(out/'Film.mp4'))
    images=[];last=None;diffs=[]
    for i in range(1,721):
        ok,img=cap.read()
        assert ok and img.shape==(1280,720,3)
        if i in [5,22,38,70,87,127,165,198,239,307,376,391,421,467,513,550,595,615,662,715]:
            images.append(cv.resize(img,(180,320),interpolation=cv.INTER_AREA))
        curr=cv.resize(img,(90,160),interpolation=cv.INTER_AREA)
        if last is not None and i not in cuts:diffs.append((float(cv.absdiff(last,curr).mean()),i))
        last=curr
    assert not cap.read()[0]
    cap.release()
    cv.imwrite(str(out/'Review.jpg'),np.vstack([np.hstack(images[k:k+5]) for k in range(0,len(images),5)]))
    report=dict(master=read('check-720.json'),frames_on_disk=720,voice_samples_preserved=len(source),
         removed_silence_samples=int((~keep).sum()),voice_mix_lag_samples_per_3s=offsets,
         srt_cues=len(cues),words=len(script),highest_within_shot_changes=sorted(diffs,reverse=True)[:5],
         rigs=read('Rig.json'),walk=read('Stride.json'),renders=[json.loads(r) for r in (out/'performance.jsonl').read_text().splitlines()])
    (out/'Verification.json').write_text(json.dumps(report,indent=2))
    print(offsets,report['highest_within_shot_changes'])
if __name__=='__main__':verify(Path(sys.argv[1]),Path(sys.argv[2]))
