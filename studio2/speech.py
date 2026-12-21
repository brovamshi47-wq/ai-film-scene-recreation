"""Offline voice, recognition, sentence timing and transcript alignment."""
import hashlib,json,subprocess,tarfile,os,re,difflib
from pathlib import Path
from functools import lru_cache
import numpy as np
import soundfile as sf
import sherpa_onnx as so
from scipy.signal import resample_poly

HERE=Path(__file__).resolve().parent
CACHE=Path(os.getenv('FILM_MODELS','build/v2'))
RATE=48000
MODELS={
'voice':('vits-piper-en_US-ljspeech-high','00c6408d2409050312193b0d40ae07fde28af7d3d45a56efcc55440db516b935'),
'en':('sherpa-onnx-zipformer-small-en-2023-06-26','c8bff1091c26c49731cddbcd60ef18061142ea11523df1b73bf1b14451b9c15e'),
'multi':('sherpa-onnx-whisper-tiny','c46116994e539aa165266d96b325252728429c12535eb9d8b6a2b10f129e66b1')}

def model(key):
    name,digest=MODELS[key]
    CACHE.mkdir(exist_ok=True,parents=True)
    folder=CACHE/name
    if not folder.exists():
        file=CACHE/(name+'.tar.bz2')
        prefix='tts' if key=='voice' else 'asr'
        url=f'https://github.com/k2-fsa/sherpa-onnx/releases/download/{prefix}-models/{file.name}'
        subprocess.run(['curl','--retry','2','-fsSL',url,'-o',file],check=True)
        if hashlib.sha256(file.read_bytes()).hexdigest()!=digest: raise ValueError('Model checksum mismatch')
        with tarfile.open(file) as archive: archive.extractall(CACHE,filter='data')
    return folder

@lru_cache(None)
def synthesizer():
    from piper_tts.phonemize_espeak import EspeakPhonemizer
    v=model('voice')
    cfg=so.OfflineTtsVitsModelConfig(model=str(next(v.glob('*.onnx'))),tokens=str(v/'tokens.txt'))
    return so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(vits=cfg,num_threads=3))),EspeakPhonemizer()

def say(text):
    tts,espeak=synthesizer()
    cfg=so.GenerationConfig()
    cfg.phoneme_codepoints=[[ord(c) for c in sent] for sent in espeak.phonemize('en',text)]
    a=tts.generate(text,config=cfg)
    if not a.sample_rate: raise RuntimeError('Speech synthesis failed')
    sig=resample_poly(np.array(a.samples),RATE,a.sample_rate)
    return sig*.68/np.max(abs(sig))

@lru_cache(None)
def recognizer(lang):
    if lang=='en':
        p=model('en')
        args={part:str(next(p.glob(part+'*.int8.onnx'))) for part in ['encoder','decoder','joiner']}
        return so.OfflineRecognizer.from_transducer(**args,tokens=str(p/'tokens.txt'),num_threads=3)
    p=str(model('multi')/'tiny-')
    return so.OfflineRecognizer.from_whisper(encoder=p+'encoder.int8.onnx',decoder=p+'decoder.int8.onnx',
                tokens=p+'tokens.txt',language=lang,num_threads=3)

def decode(audio,lang):
    rec=recognizer(lang)
    stream=rec.create_stream()
    stream.accept_waveform(16000,resample_poly(audio,1,3).astype('f'))
    rec.decode_stream(stream)
    result=stream.result
    words=[]
    for token,t in zip(result.tokens,result.timestamps):
        if not words or token.startswith(('▁',' ')): words.append([token.lstrip('▁ '),t])
        else: words[-1][0]+=token
    return result.text,words

def align(text,detected,sec):
    words=text.split()
    norm=lambda w: re.sub(r'[^\w]','',w.lower())
    matches=difflib.SequenceMatcher(None,[norm(w) for w in words],[norm(w[0]) for w in detected],autojunk=False)
    known={len(words):sec}
    for a,b,n in matches.get_matching_blocks():
        for i in range(n): known[a+i]=min(sec-.04,max(0,detected[b+i][1]))
    anchors=sorted(set([0,*known]))
    times=np.interp(np.arange(len(words)),anchors,[known.get(j,0) for j in anchors])
    return [{'word':w,'time':round(float(times[i]),4),'recognized':i in known} for i,w in enumerate(words)]

def tempo(audio,factor):
    if not .55<=factor<=1.38: raise ValueError('Narration length outside safe range. Change script length or duration.')
    r=subprocess.run(['ffmpeg','-loglevel','error','-f','f32le','-ar',str(RATE),'-i','pipe:0','-af',f'atempo={factor}',
                      '-f','f32le','pipe:1'],input=audio.astype('f').tobytes(),stdout=subprocess.PIPE,check=True)
    return np.frombuffer(r.stdout,'f').copy()

def timeline(out,beats,duration=30,fps=24,voice=None,lang='en'):
    if voice:
        audio=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',voice,'-vn','-ac','1','-ar','48000','-f','f32le','pipe:1']),dtype='f')
        duration=len(audio)/RATE
        if duration<.5 or duration>60.05 or np.max(abs(audio))<.001: raise ValueError('Need audible narration between 0.5 and 60 seconds')
        # Partition longer audio at the quietest nearby syllable boundary.
        cuts=[0]
        power=np.mean(audio[:len(audio)//960*960].reshape(-1,960)**2,axis=1)
        while len(power)-cuts[-1]>345:
            a=cuts[-1]+135
            cuts.append(a+int(np.argmin(power[a:a+185])))
        cuts.append(len(power))
        rows=[]
        for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
            text,det=decode(audio[a*960:b*960],lang)
            if not text.strip(): continue
            text=text.strip().capitalize()
            words=align(text,det,(b-a)*.02)
            for w in words:w['time']+=a*.02
            rows.append(dict(start=round(a*.02*fps)+1,text=text,words=words))
        if not rows: raise ValueError('No speech detected. Original file preserved.')
        rows[0]['start']=1
    else:
        if lang!='en': raise ValueError('For Hindi and Telugu supply your own narration')
        sounds=[say(line) for kind,line in beats]
        lengths=np.array([len(x)/RATE for x in sounds])
        factor=lengths.sum()/(duration-.18*len(sounds))
        print('Speech lengths',lengths.round(2),'tempo',factor,flush=True)
        sounds=[tempo(x,max(.94,factor)) for x in sounds]
        gap=(duration*RATE-sum(map(len,sounds)))/len(sounds)
        if gap<0: raise ValueError('Narration too long')
        pos=0
        audio=np.zeros(round(duration*RATE))
        rows=[]
        for (kind,text),signal in zip(beats,sounds):
            start=round(pos+.28*gap)
            audio[start:start+len(signal)]=signal
            heard,det=decode(signal,lang)
            words=align(text,det,len(signal)/RATE)
            for w in words: w['time']+=start/RATE
            rows.append(dict(kind=kind,text=text,start=round(pos*fps/RATE)+1,words=words,heard=heard))
            pos+=len(signal)+gap
    for i,row in enumerate(rows):
        row['end']=rows[i+1]['start']-1 if i+1<len(rows) else round(duration*fps)
    sf.write(out/'voice.wav',audio,RATE,subtype='FLOAT')
    return rows

if __name__=='__main__':
    out=Path('build/gravity')
    out.mkdir(exist_ok=True,parents=True)
    data=timeline(out,json.loads((HERE/'gravity.json').read_text()))
    (out/'beats.json').write_text(json.dumps(data,indent=2))
    for r in data:print(r['start'],r['end'],r['heard'])
