# -*- coding: utf-8 -*-
"""깃허브 Actions 에서 실행: 세모구 구조도 녹음 (2027-01-02 선생님 승인)
jobs_sm/pNN.json {"part":N,"cards":[[["en","글"],["kr","글"],…],…]} → audio/semogu/pNN_CC.mp3(카드마다 1개) + pNN.json(줄별 [시작,끝,받아쓰기 일치도])
영어 = Kokoro Heart(voca_tts.py 와 같은 엔진), 우리말 = 여자 1(kr_voice.py). 줄마다 받아쓰기로 확인하고 나쁘면 다시 만든다."""
import os,re,sys,json,glob,time,subprocess,difflib
import numpy as np, soundfile as sf, librosa
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import kr_voice as K, sherpa_onnx as so
import voca_tts as V
SR=24000; GAP=.35; _E={}; _C={}
def asr_en():
    if 'a' not in _E:
        D=K.get('asr-models',K.ASR); _E['a']=so.OfflineRecognizer.from_sense_voice(model=D+'model.int8.onnx',tokens=D+'tokens.txt',language='en',use_itn=False,num_threads=K.NT)
    return _E['a']
def hear_en(a):
    s=asr_en().create_stream(); s.accept_waveform(16000,librosa.resample(a,orig_sr=SR,target_sr=16000)); asr_en().decode_stream(s); return s.result.text
al=lambda s:re.sub('[^a-z]','',s.lower())
def level(a):
    v=a[np.abs(a)>.01]; return np.clip(a*(.09/max(1e-4,float(np.sqrt(np.mean(v**2))) if len(v) else 1)),-.98,.98).astype(np.float32)
def en(t):
    best=None; base=t.strip().rstrip(',;:')
    for txt,sp in ((t,1.0),(base+'.',.95),(base+'.',.85),(base+'!',.9)):
        a,sr=V.kokoro().create(txt,voice='af_heart',speed=sp,lang='en-us'); a=V.trim(np.asarray(a,dtype=np.float32),sr)
        nl=len(al(t)); d=len(a)/sr
        if nl>=8 and d>0 and nl/d>18:
            a,sr=V.kokoro().create(txt,voice='af_heart',speed=max(.8,sp*16.5/(nl/d)),lang='en-us'); a=V.trim(np.asarray(a,dtype=np.float32),sr)
        if sr!=SR: a=librosa.resample(a,orig_sr=sr,target_sr=SR)
        d=len(a)/SR; q=difflib.SequenceMatcher(None,al(t),al(hear_en(a)) if d>.15 else '',autojunk=False).ratio()
        w=q-(1 if nl>=3 and d<max(.2,nl/40) else 0)
        if best is None or w>best[1]+.03: best=(a,w,q)
        if w>=.9 or (nl<=5 and w>=.6): break
    return level(best[0]),round(best[2],2)
def kr(t):
    """문장·쉼표에서 나눠 읽고 잇는다(짧은 조각은 붙임)"""
    L=[]
    for s in re.findall(r'[^,.?!]+[,.?!]*',t.replace('(','').replace(')','')):
        s=s.strip()
        if not re.search('[가-힣0-9A-Za-z]',s): continue
        if L and L[-1][-1]==',' and len(L[-1])+len(s)<=26: L[-1]+=' '+s
        else: L.append(s)
    o=[]; q=1
    for i,s in enumerate(L):
        a,w=K.one(s.rstrip(',. ')); q=min(q,w)
        if i: o.append(np.zeros(int((.5 if L[i-1][-1] in '.?!' else .25)*SR),np.float32))
        o.append(a)
    return np.concatenate(o),round(float(q),2)
def line(kind,t):
    if (kind,t) not in _C: _C[(kind,t)]=en(t) if kind=='en' else kr(t)
    return _C[(kind,t)]
def part(J):
    n=J['part']; out=[]; os.makedirs('audio/semogu',exist_ok=True)
    for ci,segs in enumerate(J['cards'],1):
        P=[];cu=[];t=0.0
        for kind,txt in segs:
            a,q=line(kind,txt); d=len(a)/SR
            if d<.12 or float(np.sqrt(np.mean(a**2)))<.01: raise RuntimeError(f'소리 이상 p{n} {ci} {kind} {txt}')
            cu.append([round(t,3),round(t+d,3),q]); g=np.zeros(int(GAP*SR),np.float32); P+=[a,g]; t+=d+len(g)/SR
        f=f'audio/semogu/p{n:02d}_{ci:02d}'; sf.write(f+'.wav',np.concatenate(P),SR)
        subprocess.run(['ffmpeg','-v','error','-y','-i',f+'.wav','-ac','1','-ar','24000','-b:a','48k',f+'.mp3'],check=True); os.remove(f+'.wav'); out.append(cu)
    json.dump({'part':n,'cards':out},open(f'audio/semogu/p{n:02d}.json','w'),ensure_ascii=False)
    al_=[c[2] for o in out for c in o]; print(f'ok p{n} 카드 {len(out)} 줄 {len(al_)} 낮은 일치 {sum(x<.7 for x in al_)}',flush=True)
def push(msg):
    g=lambda *a:subprocess.run(['git',*a]).returncode
    g('add','--sparse','-A','audio/semogu','jobs_sm')
    if g('diff','--cached','--quiet'):
        g('commit','-q','-m',msg)
        for k in range(12):
            if g('pull','--rebase','-q')==0 and g('push','-q')==0: return
            time.sleep(4+3*k)
        raise SystemExit('푸시 실패')
if __name__=='__main__':
    s=int(os.environ.get('SHARD','0')); S=int(os.environ.get('SHARDS','1')); bad=0
    for jf in sorted(glob.glob('jobs_sm/p*.json')):
        n=int(re.search(r'p(\d+)',os.path.basename(jf)).group(1))
        if n%S!=s: continue
        try: part(json.load(open(jf,encoding='utf-8')))
        except Exception as e: print('!! 실패',jf,repr(e),flush=True); bad+=1; continue
        if not os.environ.get('NOPUSH'): os.remove(jf); push(f'세모구 {n}강 녹음 [skip ci]')
    sys.exit(1 if bad else 0)
