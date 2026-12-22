"""Text and sound edit, running only on private, local assets."""
from pathlib import Path
import json,sys
import numpy as np
import soundfile as sf
from PIL import ImageDraw,Image
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio2'))
import master
from master import face
base_frame=master.frame
base_audio=master.audio
def audio(out,plan,music=True):
    src=base_audio(out,plan,music)
    wav=out/'soundtrack.wav'
    sound,rate=sf.read(wav)
    rng=np.random.default_rng(442)
    # Sound accents follow chewing, the gulp, mixing and contraction.
    for f,hz,drop,gain in [(33,330,1000,.029),(44,305,920,.026),(55,341,850,.023),
                           (70,262,340,.049),(73,178,210,.037),(186,329,360,.03),
                           (212,582,-830,.022),(229,720,-630,.02),(249,680,-620,.019),
                           (459,170,230,.033),(481,176,310,.028),(612,510,830,.02)]:
        pos=round((f-1)*rate/24)
        t=np.arange(round(.25*rate))/rate
        amp=np.minimum(1,t*165)*np.exp(-20*t)
        sound[pos:pos+len(t)]+=gain*amp*(np.sin(2*np.pi*t*(hz-drop*t))+gaussian_filter1d(rng.normal(size=len(t)),4))
    sf.write(wav,sound*min(1,.83/max(abs(sound))),rate,subtype='PCM_24')
    return src

def matte(width):
    y=np.arange(width*16//9)/(width*16//9)
    return (1-.3*np.exp(-((y-.812)/.095)**2)).astype('f')[:,None,None]

def frame(out,w,f,row,groups,lang,subs,style):
    im=base_frame(out,w,f,row,groups,lang,subs,style)
    d=ImageDraw.Draw(im)
    k=w/360
    def at(x,y):return round(k*x),round(k*y)
    def text(x,y,label,pt=18,color='white'):
        d.text(at(x,y),label,font=face(round(pt*k),'en'),fill=color,anchor='mm',stroke_width=max(1,round(k*1.3)),stroke_fill='#1A1A39')
    kind=row['kind']
    if kind in ['myth','days']:
        u=min(1,(f-row['start'])/8)
        pt=int(32*(1-.22*(1-u)**2))
        text(180,360,'7 YEARS?' if kind=='myth' else 'A FEW DAYS',pt,'#FFE489')
        if kind=='days':text(180,398,'Timing varies',16)
    if kind in ['esophagus','stomach','base','exit','wave','bowel','colon']:
        title={'esophagus':'ESOPHAGUS','stomach':'STOMACH','base':'GUM BASE','exit':'DUODENUM','wave':'PERISTALSIS','bowel':'SMALL INTESTINE','colon':'LARGE INTESTINE'}[kind]
        if kind=='exit' and f<382:title='STOMACH'
        if kind=='esophagus' and f>=181:title='STOMACH'
        if kind=='stomach' and f>=219:title='SOLUBLE INGREDIENTS'
        size=face(round(16*k),'en').getlength(title)/k+34
        d.rounded_rectangle((*at(180-size/2,51),*at(180+size/2,85)),radius=round(15*k),fill='#17233A')
        d.ellipse((*at(187-size/2,64),*at(194-size/2,71)),fill='#FF86BE')
        d.text(at(185,68),title,font=face(round(16*k),'en'),fill='white',anchor='mm')
        if kind=='base' and f>314:text(180,108,'Resists digestion',16)
        if kind=='stomach' and f<219:text(180,108,'Digestion starts in the mouth',15)
    return im

def run(out,w):
    master.matte=matte
    master.frame=frame
    master.audio=audio
    rows=json.loads((out/'beats.json').read_text())
    master.encode(out,w,24,rows,style='natural')
if __name__=='__main__':run(Path(sys.argv[1]),int(sys.argv[2]))
