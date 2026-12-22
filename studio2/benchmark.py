"""Local-only visual benchmark. Private sheets stay in the chosen output directory."""
import argparse, json, subprocess
from pathlib import Path
from scipy.signal import find_peaks
import numpy as np
import cv2 as cv

def motion(a,b):
    pts=cv.goodFeaturesToTrack(a,140,.012,6)
    if pts is None or len(pts)<8:return
    dst,found,err=cv.calcOpticalFlowPyrLK(a,b,pts,None,winSize=(17,17),maxLevel=3)
    ok=(found[:,0]>0)&(err[:,0]<25)
    if ok.sum()<8:return
    m,inliers=cv.estimateAffinePartial2D(pts[ok],dst[ok],ransacReprojThreshold=2)
    if m is None or inliers.sum()<8 or inliers.mean()<.45:return
    center=np.array([a.shape[1],a.shape[0]])*.5
    return np.linalg.norm(m@np.r_[center,1]-center)/a.shape[1],abs(np.log(np.linalg.norm(m[0,:2])))

def audio(path):
    from speech import decode
    wav=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',path,'-ac','1','-ar','48000','-f','f32le','-']),dtype='f')
    onsets=[]
    for i in range(0,len(wav),480000):
        if len(wav)-i<24000:break
        _,words=decode(wav[i:i+480000],'en')
        onsets.extend(round(i/48000+w[1],3) for w in words)
    return onsets

def benchmark(path,out,edits=None,speech=True):
    cv.setNumThreads(2)
    cap=cv.VideoCapture(str(path))
    fps=cap.get(cv.CAP_PROP_FPS)
    if not fps:raise ValueError('Cannot open clip')
    frames=[];delta=[];levels=[];track=[]
    stride=max(1,round(fps/6))
    while True:
        valid,frame=cap.read()
        if not valid:break
        if len(frames)>=2400:raise ValueError("Use a clip of at most 2400 frames")
        small=cv.resize(frame,(180,320),interpolation=cv.INTER_AREA)
        pic=cv.GaussianBlur(small[6:235],(5,5),1)
        gray=cv.cvtColor(pic,cv.COLOR_BGR2GRAY)
        delta.append(cv.absdiff(prev,pic).mean() if frames else 0)
        prev=pic
        if len(frames)%stride==0:
            if frames:track.append((len(frames),motion(last,gray)))
            last=gray
            levels.append(np.percentile(gray,[5,50,95]))
        frames.append(small)
    cap.release()
    if len(frames)<max(3,round(fps*.25)):raise ValueError("Need at least a quarter second of video")
    duration=len(frames)/fps
    # Rapid reframings, wipes and blends often have no single large spike.
    k=max(1,round(fps*.23))
    diff=[cv.absdiff(a[:232],b[:232]).mean() for a,b in zip(frames,frames[k:])]
    peaks=(find_peaks(diff,prominence=15,distance=max(1,.67*fps),height=30)[0]+k//2).tolist()
    d=np.array(delta)
    candidates=[]
    for i in np.argsort(-d):
        i=int(i)
        if d[i]<12:break
        ref=np.median(d[max(i-6,0):i+7])
        if d[i]>1.9*ref+4 and all(abs(i-j)>.18*fps for j in candidates):candidates.append(i)
    candidates.sort()
    cuts=candidates if edits is None else edits
    if not all(0<i<len(frames) for i in cuts) or cuts!=sorted(set(cuts)):raise ValueError('Invalid cut list')
    bounds=[0,*cuts,len(frames)]
    clean=[v for i,v in track if not any(i-stride<c<=i for c in cuts)]
    speeds=np.array([v for v in clean if v is not None]).reshape(-1,2)*fps/stride
    out.mkdir(exist_ok=True,parents=True)
    def sheet(name,samples,cols):
        if not samples:return
        thumbs=[]
        for i in samples:
            img=frames[i].copy()
            cv.putText(img,'%.2f'%(i/fps),(5,25),0,.65,(0,0,0),4)
            cv.putText(img,'%.2f'%(i/fps),(5,25),0,.65,(50,255,255),2)
            thumbs.append(img)
        while len(thumbs)%cols:thumbs.append(np.zeros_like(img))
        cv.imwrite(str(out/(name+'.jpg')),np.vstack([np.hstack(thumbs[j:j+cols]) for j in range(0,len(thumbs),cols)]))
    sheet('changes',[min(len(frames)-1,max(0,i+j)) for i in peaks for j in (-k,0,k)],6)
    sheet('boundaries',[k for i in sorted(set(cuts+candidates)) for k in (i-1,i)],6)
    sheet('storyboard',[(a+b)//2 for a,b in zip(bounds,bounds[1:])],5)
    levels=np.array(levels)
    data=dict(changes=peaks,frames=len(frames),fps=fps,duration=duration,candidates=candidates,cut_frames=cuts,
              seconds=[round(i/fps,3) for i in cuts],median_shot_s=np.median(np.diff(bounds))/fps,
              median_luma_levels=np.median(levels,axis=0).tolist(),median_luma_span=np.median(levels[:,2]-levels[:,0]),
              valid_intervals=len(speeds),intervals=len(clean),
              median_motion_per_s=np.median(speeds,axis=0).tolist() if len(speeds) else None)
    if speech:
        words=audio(path)
        data['asr_tokens']=len(words)
        if words and peaks:data['change_word_s']=[round(min(abs(t-i/fps) for t in words),3) for i in peaks]
        if words and cuts:
            data['nearest_word_s']=[round(min(abs(t-i/fps) for t in words),3) for i in cuts]
    (out/'metrics.json').write_text(json.dumps(data,indent=2))
    print(path.name,data,flush=True)
    return data

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('clip',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--cuts',type=int,nargs='*',help='Reviewed first frames of new shots (zero based)')
    p.add_argument('--silent',action='store_true')
    args=p.parse_args()
    benchmark(args.clip,args.output,args.cuts,not args.silent)
