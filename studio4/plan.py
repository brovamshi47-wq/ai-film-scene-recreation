"""Offline conform of the approved narration. Never synthesizes or uploads audio."""
from pathlib import Path
import sys,subprocess,json
import soundfile as sf
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio2'))
from speech import decode,RATE
from master import captions

script="""If you accidentally swallowed a piece of chewing gum,
would it really stay inside your stomach for seven years?
As the gum enters your stomach,
powerful acids begin breaking down its digestible ingredients.
But the rubbery gum base is resistant to digestion.
So instead of dissolving,
it travels through your intestines,
pushed along by contracting muscles.
Eventually, it leaves your body with other waste,
usually within a few days.
So no,
that piece of gum won't be living inside you for seven years."""
# Each timestamp belongs to the uncut recording.
shots=[('offer',0),('chew',1.18),('gulp',2.89),('myth',4.56),('esophagus',6.52),
       ('stomach',8.39),('base',12.08),('exit',15.55),('bowel',17.26),('wave',19.09),
       ('colon',21.34),('days',23.99),('shake',25.76),('smile',27.43)]

def run(src,out):
    out.mkdir(parents=True,exist_ok=True)
    a=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',src,'-ac','1','-ar','48000','-f','f32le','-']),dtype='f')
    assert abs(len(a)/RATE-30.5894)<.01,'Use the approved recording'
    words=[]
    for i in range(0,len(a),16*RATE):
        _,part=decode(a[i:i+16*RATE],'en')
        words.extend([(w.lower(),t+i/RATE) for w,t in part if not (i and t==0 and w.lower()=='and')])
    cuts=[(2.80,.10),(6.25,.27),(12.06,.11),(21.28,(len(a)-30*RATE)/RATE-.48)]
    def conform(t):return t-sum(min(d,max(0,t-s)) for s,d in cuts)
    sound=a.copy()
    for s,d in reversed(cuts):
        i,j=round(s*RATE),round((s+d)*RATE)
        assert abs(sound[i:j]).max()<.009
        sound=np.r_[sound[:i],sound[j:]]
    assert len(sound)==30*RATE
    sf.write(out/'voice.wav',sound,RATE,subtype='FLOAT')
    clean=script.split()
    assert len(clean)==len(words),(len(clean),len(words))
    aligned=[]
    for token,(w,t) in zip(clean,words):
        norm=token.strip(',.?').lower()
        assert norm==w or (norm,w) in [('base','bass'),('waste','waist')],(norm,w)
        # Zipformer onsets slightly lead the audible plosives.
        aligned.append(dict(word=token,time=round(conform(t+.063),4),recognized=norm==w))
    rows=[]
    for k,t in shots:
        rows.append(dict(kind=k,start=round(conform(t)*24)+1,words=[]))
    for word in aligned:
        row=next(r for r in reversed(rows) if r['start']<=1+round(word['time']*24))
        row['words'].append(word)
    for i,r in enumerate(rows):
        r['end']=rows[i+1]['start']-1 if i+1<len(rows) else 720
        r['text']=' '.join(w['word'] for w in r['words'])
        print(r['kind'],r['start'],r['end'],r['text'])
    (out/'beats.json').write_text(json.dumps(rows,indent=2))
    (out/'Conform.json').write_text(json.dumps(dict(duration_in=len(a)/RATE,cuts=cuts,duration_out=30),indent=2))
    (out/'Script.txt').write_text(script+'\n')
    captions(out,rows,24,'en')

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
