"""Local image analysis and video shot/pose measurements, without cloud inference."""
import cv2
import numpy as np
from pathlib import Path
from scenedetect import detect,ContentDetector

def features(im):
    if im is None: raise ValueError('Unreadable reference frame')
    thumb=cv2.resize(im,(128,128))
    y=cv2.cvtColor(thumb,cv2.COLOR_BGR2GRAY)
    edges=cv2.Canny(y,55,130)
    m=cv2.moments(edges)
    cx=m['m10']/max(1,m['m00'])/128 if m['m00'] else .5
    accent=np.clip(np.percentile(thumb.reshape(-1,3),75,axis=0)[::-1],40,255)
    accent=np.clip(accent*230/np.max(accent),25,255)
    return dict(luma=round(float(y.mean()),2),edge_center=round(cx,3),
                aspect=im.shape[1]/im.shape[0],accent=''.join('%02X'%int(c) for c in accent))

def analyze(path,mode,out):
    if mode=='image':
        im=cv2.imread(str(path))
        if im is None: raise ValueError('Image cannot be decoded')
        scale=min(1,1600/max(im.shape[:2]))
        im=cv2.resize(im,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)
        if not cv2.imwrite(str(out/'reference.png'),im): raise IOError('Image write failed')
        return [dict(features(im),duration=4,source_start=0)]
    import mediapipe as mp
    clip=cv2.VideoCapture(str(path))
    fps=clip.get(cv2.CAP_PROP_FPS)
    count=int(clip.get(cv2.CAP_PROP_FRAME_COUNT))
    if fps<=0 or count<2: raise ValueError('Invalid video')
    scenes=detect(str(path),ContentDetector(min_scene_len=max(3,int(fps*.55))))
    ranges=[(a.get_frames(),b.get_frames()) for a,b in scenes] or [(0,count)]
    result=[]
    with mp.solutions.pose.Pose(static_image_mode=True) as model:
        for i,(a,b) in enumerate(ranges):
            samples=[]
            arm=[]
            for f in np.linspace(a,b-1,3).astype(int):
                clip.set(cv2.CAP_PROP_POS_FRAMES,int(f))
                ok,img=clip.read()
                if not ok: raise ValueError(f'Cannot decode frame {f}')
                im=cv2.resize(img,(480,max(1,int(480*img.shape[0]/img.shape[1]))))
                samples.append(im)
                pose=model.process(cv2.cvtColor(im,cv2.COLOR_BGR2RGB)).pose_landmarks
                angles=[]
                if pose:
                    for idx in [11,12]:
                        shoulder,elbow=pose.landmark[idx],pose.landmark[idx+2]
                        if min(shoulder.visibility,elbow.visibility)>.45:
                            angles.append(np.degrees(np.arctan2(abs(elbow.x-shoulder.x)*im.shape[1],
                                                              (elbow.y-shoulder.y)*im.shape[0])))
                arm.append(round(float(np.clip(np.mean(angles),12,62)),1) if angles else None)
            flow=cv2.calcOpticalFlowFarneback(*[cv2.cvtColor(samples[j],cv2.COLOR_BGR2GRAY) for j in (0,2)],
                                             None,.5,3,19,3,5,1.2,0)
            dx=float(np.median(flow[:,:,0]))
            data=features(samples[1])
            data.update(source_start=int(a),duration=(b-a)/fps,source_fps=fps,arm_samples=arm,
                        pan=round(dx,2),tilt=round(float(np.clip(dx,-15,15)),2))
            result.append(data)
            cv2.imwrite(str(out/f'ref-{i}.jpg'),samples[1])
    clip.release()
    return result
