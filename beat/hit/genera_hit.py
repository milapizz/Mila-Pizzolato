import numpy as np, soundfile as sf, scipy.signal as ss, sys, os, mido
OUT=sys.argv[1]; os.makedirs(OUT+'/stems',exist_ok=True); os.makedirs(OUT+'/midi',exist_ok=True)
SR=44100; BPM=140; BEAT=60/BPM; BAR=4*BEAT; S16=BEAT/4
rng=np.random.default_rng(2026)
mtof=lambda m:440*2**((m-69)/12)
SECTIONS=[('intro',4),('hook',8),('verse',16),('hook',8),('verse',16),('hook',8),('outro',4)]
NB=sum(n for _,n in SECTIONS); N=int((NB*BAR+4)*SR)
def flt(x,fc,kind='low',o=2):
    sos=ss.butter(o,np.array(fc)/(SR/2),kind,output='sos'); return ss.sosfilt(sos,x)
def add(buf,t,sig,pan=0.,g=1.):
    i=int(round(t*SR))
    if i>=N or i<0: return
    sig=sig[:N-i]; l=np.cos((pan+1)*np.pi/4)*1.414; r=np.sin((pan+1)*np.pi/4)*1.414
    buf[i:i+len(sig),0]+=sig*g*l; buf[i:i+len(sig),1]+=sig*g*r
def st(): return np.zeros((N,2))
# ---------------- sounds ----------------
def kick():
    n=int(0.35*SR); t=np.arange(n)/SR; f=48+200*np.exp(-t*50)
    x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*10)
    click=flt(rng.standard_normal(n),[1500,9000],'bandpass')*np.exp(-t*400)*0.6
    return np.tanh(3*(x+click))*0.8
def snare():
    n=int(0.4*SR); t=np.arange(n)/SR
    body=np.sin(2*np.pi*np.cumsum(220*np.exp(-t*8)+180)/SR)*np.exp(-t*28)
    nz=flt(rng.standard_normal(n),[1500,10000],'bandpass')*np.exp(-t*14)
    ce=np.zeros(n)
    for o in (0,0.007,0.014,0.021): i=int(o*SR); ce[i:]+=np.exp(-t[:n-i]*140)
    clap=flt(rng.standard_normal(n),[900,4500],'bandpass')*(ce+0.5*np.exp(-t*16))
    return np.tanh(2.0*(0.5*body+0.6*nz+1.0*clap))*0.8
def hat(dec=75):
    n=int(0.1*SR); t=np.arange(n)/SR
    met=sum(np.sign(np.sin(2*np.pi*f*t+rng.uniform(0,6))) for f in (325,545,790,1043,1340,1590))
    x=flt(rng.standard_normal(n)*0.7+0.25*met,7500,'high',4)
    return x*np.exp(-t*dec)*np.minimum(1,t/0.0005)*0.35
def openhat():
    n=int(0.5*SR); t=np.arange(n)/SR
    met=sum(np.sign(np.sin(2*np.pi*f*t)) for f in (325,545,790,1043))
    return flt(rng.standard_normal(n)*0.7+0.2*met,6500,'high',4)*np.exp(-t*7)*0.22
def crash():
    n=int(2.5*SR); t=np.arange(n)/SR
    return flt(rng.standard_normal(n),5000,'high',2)*np.exp(-t*1.6)*0.18
def rim():
    n=int(0.07*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*1650*t)*0.7+flt(rng.standard_normal(n),2500,'high')*0.6)*np.exp(-t*70)*0.35
def riser(d):
    n=int(d*SR); t=np.arange(n)/SR; x=rng.standard_normal(n); y=np.zeros(n); seg=1024
    for i in range(0,n,seg):
        fc=300+12000*(i/n)**2.2; y[i:i+seg]=flt(x[i:i+seg],[fc*0.6,min(fc*1.4,20000)],'bandpass',1)
    return y*(t/d)**2.5*0.3
KICK,SNARE,OH,CRASH,RIM=kick(),snare(),openhat(),crash(),rim()
HAT=[hat(80),hat(95),hat(65)]
def piano(m,dur,vel=1.0):
    n=int((dur+1.5)*SR); t=np.arange(n)/SR; f0=mtof(m); x=np.zeros(n); B=0.0004
    for k in range(1,10):
        fk=f0*k*np.sqrt(1+B*k*k)
        if fk>16000: break
        x+=np.sin(2*np.pi*fk*t+rng.uniform(0,6))/k**1.1*np.exp(-t*(1.2+0.9*k))
    x+=flt(rng.standard_normal(n),[1000,6000],'bandpass')*np.exp(-t*200)*0.05
    rel=np.ones(n); a=int(dur*SR); rel[a:]=np.exp(-np.arange(n-a)/SR*6)
    return x*rel*np.minimum(1,t/0.002)*0.3*vel
def bell(m,dur):
    n=int((dur+1.5)*SR); t=np.arange(n)/SR; f=mtof(m)
    x=np.sin(2*np.pi*f*t+1.5*np.exp(-t*4)*np.sin(2*np.pi*f*3.01*t))+0.2*np.sin(2*np.pi*f*4.2*t)*np.exp(-t*6)
    return x*np.exp(-t*2.5)*np.minimum(1,t/0.001)*0.12
def flute(m,dur):
    n=int((dur+0.4)*SR); t=np.arange(n)/SR
    vib=1+0.006*np.sin(2*np.pi*5.5*t)*np.clip((t-0.25)/0.3,0,1)
    ph=2*np.pi*np.cumsum(mtof(m)*vib)/SR
    x=np.sin(ph)+0.25*np.sin(2*ph)+0.1*np.sin(3*ph)+flt(rng.standard_normal(n),[mtof(m),mtof(m)*4],'bandpass')*0.15
    a=int(0.07*SR); e=np.ones(n); e[:a]=np.linspace(0,1,a); r=int(0.3*SR); e[-r:]*=np.linspace(1,0,r)
    return x*e*0.1
def keys(notes,dur):
    n=int((dur+0.6)*SR); t=np.arange(n)/SR; x=np.zeros(n)
    for m in notes:
        for d in (-0.06,0.06): x+=ss.sawtooth(2*np.pi*mtof(m)*2**(d/12)*t+rng.uniform(0,6),0.5)  # triangle
    x=flt(x,1800,'low',2)/len(notes)
    a=int(0.15*SR); e=np.ones(n); e[:a]=np.linspace(0,1,a); r=int(0.6*SR); e[-r:]*=np.linspace(1,0,r)
    return x*e*0.06
# ---------------- composition: F# minor, i - VI - III - V ----------------
CHORDS=[[54,57,61,66],[50,54,57,62],[49,52,57,61],[49,53,56,61]]  # F#m, D, A/C#, C#
ROOT808=[30,26,33,25]   # F#1, D1, A1, C#1
# hook melody (bar index 0-3, step, midi, len16)
MEL=[(0,0,73,3),(0,3,69,1),(0,4,71,2),(0,6,73,2),(0,8,78,4),(0,12,76,2),(0,14,73,2),
     (1,0,74,3),(1,3,73,1),(1,4,69,2),(1,6,66,2),(1,8,69,6),(1,14,71,2),
     (2,0,73,3),(2,3,69,1),(2,4,71,2),(2,6,73,2),(2,8,76,4),(2,12,73,2),(2,14,71,2),
     (3,0,68,3),(3,3,65,1),(3,4,68,2),(3,6,73,2),(3,8,77,6),(3,14,68,2)]
COUNTER=[(0,0,78,16),(1,0,81,12),(1,12,78,4),(2,0,76,16),(3,0,77,8),(3,8,80,8)]
# 808 patterns per bar: (step,len,interval,slide_from)
B_HOOK=[[(0,6,0,None),(6,4,0,None),(10,4,0,None),(14,2,12,0)],
        [(0,3,0,None),(3,5,0,None),(10,6,0,None)],
        [(0,6,0,None),(6,2,0,None),(8,4,7,0),(12,4,0,7)],
        [(0,8,0,None),(8,3,0,None),(11,3,0,None),(14,2,12,0)]]
B_VERSE=[[(0,10,0,None),(10,6,0,None)],
         [(0,6,0,None),(6,10,0,None)],
         [(0,10,0,None),(10,4,0,None),(14,2,12,0)],
         [(0,6,0,None),(6,4,0,None),(10,6,0,None)]]
HATS={'eighth':[(s,0) for s in range(0,16,2)],
      'trip':[(s,0) for s in range(0,12,2)]+[(12+k*2/3,1) for k in range(6)],
      'roll32':[(s,0) for s in range(0,14,2)]+[(14+k*0.5,1) for k in range(4)],
      'bounce':[(0,0),(2,0),(3,1),(4,0),(6,0),(8,0),(10,0),(11,1),(12,0),(14,0),(15,1)],
      'stutter':[(s,0) for s in range(0,8,2)]+[(8+k*0.5,1) for k in range(8)]+[(12+k*2/3,2) for k in range(6)],
      'end':[(s,0) for s in range(0,8,2)]+[(8+k*0.25,2) for k in range(16)]+[(12,0),(14,0)]}
HOOK_H=['eighth','trip','bounce','roll32','eighth','stutter','bounce','end']
VERSE_H=['eighth','bounce','eighth','trip']
# stems
DR,BS_segs,MELB,HARM,FX=st(),[],st(),st(),st()
midi={'melodia':[],'contro':[],'accordi':[],'808':[],'drums':[]}
def mnote(tr,t,m,d,v=100): midi[tr].append((t,m,d,v))
bar0=0; marks=[]
for sec,nb in SECTIONS:
    marks.append((sec,bar0))
    for b in range(nb):
        gb=bar0+b; T=gb*BAR; q=gb%4; root=ROOT808[q]; last=(b==nb-1)
        # chords
        if sec!='outro' or b<2:
            add(HARM,T,keys(CHORDS[q],BAR),0,1.0)
            for m in CHORDS[q]: mnote('accordi',T,m,BAR,70)
        # melody
        for bq,s,m,l in MEL:
            if bq!=q: continue
            if sec=='verse' and not (s in (0,8)): continue   # sparse in verses: lascia spazio alle barre
            if sec=='verse' and b>=nb-2: continue
            pv=0.8 if sec=='verse' else 1.0
            sig=piano(m,l*S16,pv)+bell(m+12,l*S16)*(1 if sec=='hook' else 0.4)
            if sec in('intro','outro'): sig=flt(sig,1100,'low',2)
            add(MELB,T+s*S16,sig,-0.1)
            if sec=='hook': add(MELB,T+s*S16+3*S16,piano(m+12,l*S16,0.25),0.55)
            mnote('melodia',T+s*S16,m,l*S16,100 if sec=='hook' else 80)
        if sec=='hook' and (gb//4)%2==1:
            for bq,s,m,l in COUNTER:
                if bq==q: add(MELB,T+s*S16,flute(m,l*S16),0.3); mnote('contro',T+s*S16,m,l*S16,90)
        if sec=='intro':
            if b==nb-1:
                add(FX,T,riser(BAR),0,1)
                for k in range(8,16): add(DR,T+k*S16,SNARE*(0.3+0.05*(k-8)),0); mnote('drums',T+k*S16,38,S16)
            if b>=2:
                for s in range(0,16,4): add(DR,T+s*S16,HAT[0]*0.5,0.2)
            continue
        if sec=='outro':
            if b==0: BS_segs.append((T,BAR*2,root,None)); add(DR,T,KICK); add(FX,T,CRASH)
            continue
        if b==0: add(FX,T,CRASH,0,1)
        # 808 + kick
        pats=B_HOOK if sec=='hook' else B_VERSE
        for s,l,iv,fr in pats[q]:
            if last and s>=8: continue         # stop before next section
            BS_segs.append((T+s*S16,l*S16,root+iv,None if fr is None else root+fr))
            mnote('808',T+s*S16,root+iv+12,l*S16)
            if fr is None: add(DR,T+s*S16,KICK,0,1); mnote('drums',T+s*S16,36,S16)
        # snare on 3
        add(DR,T+8*S16,SNARE,0,1); mnote('drums',T+8*S16,39,S16)
        if sec=='verse' and q==3 and not last: add(DR,T+15*S16,SNARE*0.3,0); mnote('drums',T+15*S16,38,S16,50)
        if last:
            for k in range(12,16): add(DR,T+k*S16,SNARE*(0.4+0.12*(k-12)),0); mnote('drums',T+k*S16,38,S16)
            add(FX,T,riser(BAR),0,0.9)
        # hats
        name=(HOOK_H[b%8] if sec=='hook' else VERSE_H[q])
        if last: name='end'
        for pos,kind in HATS[name]:
            v=(1.0 if pos%4==0 else 0.75) if kind==0 else 0.55+0.25*((pos%1)>0)
            add(DR,T+pos*S16+rng.uniform(0,0.002),HAT[kind]*v,0.25); mnote('drums',T+pos*S16,42,S16/2,int(70+30*v)%128)
        if sec=='hook' and q in (1,3) and not last: add(DR,T+6*S16,OH,-0.25); mnote('drums',T+6*S16,46,S16)
        if sec=='verse' and q in(1,2): add(DR,T+7*S16,RIM,-0.4); add(DR,T+13*S16,RIM,0.4,0.8); mnote('drums',T+7*S16,37,S16)
    bar0+=nb
# --------------- 808 render ---------------
BS_segs.sort(); BS_segs=[(s,min(d,BS_segs[i+1][0]-s) if i+1<len(BS_segs) else d,m,f) for i,(s,d,m,f) in enumerate(BS_segs)]
b808=np.zeros(N)
for s,d,m,fr in BS_segs:
    n=int(d*SR)+int(0.015*SR); t=np.arange(n)/SR; f=np.full(n,mtof(m))
    if fr is not None:
        g=int(min(0.1,d*0.6)*SR); f[:g]=mtof(fr)*(mtof(m)/mtof(fr))**(np.linspace(0,1,g)**0.5)
    f=f*(1+0.35*np.exp(-t*90))
    ph=2*np.pi*np.cumsum(f)/SR; x=np.sin(ph)
    e=np.minimum(1,t/0.0015)*(0.65+0.35*np.exp(-t*3)); r=int(0.015*SR); e[-r:]*=np.linspace(1,0,r)
    x=np.tanh(3.2*x*e)/np.tanh(3.2)
    i=int(s*SR); b808[i:i+n]=x[:max(0,min(n,N-i))]
b808=flt(b808,1600,'low',2); b808=flt(b808,28,'high',2)
BASS=np.stack([b808,b808],1)*0.85
# --------------- mix ---------------
def ir(dur,decay):
    n=int(dur*SR); t=np.arange(n)/SR
    return np.stack([flt(rng.standard_normal(n),6000)*np.exp(-t*decay) for _ in range(2)],1)*0.02
def conv(x,h,mix):
    w=np.stack([ss.fftconvolve(x[:,c],h[:,c])[:len(x)] for c in range(2)],1); return x+mix*w
# sidechain from 808 starts
sc=np.ones(N)
for s,_,_,fr in BS_segs:
    if fr is not None: continue
    i=int(s*SR); k=min(int(0.25*SR),N-i); sc[i:i+k]=np.minimum(sc[i:i+k],1-0.5*np.exp(-np.arange(k)/SR*14))
H=ir(2.2,2.8)
MELB=conv(MELB,H,0.6)*sc[:,None]**0.5
HARM=conv(flt(HARM.T,200,'high',2).T,H,0.5)*sc[:,None]
DR=conv(DR,ir(0.8,7),0.15)
FX=conv(FX,H,0.4)
stems={'drums':DR*0.9,'808':BASS,'melodia':MELB*1.4,'accordi_fx':HARM*3.5+FX*0.8}
mix=sum(stems.values())
for c in range(2): mix[:,c]=flt(mix[:,c],25,'high',2)
# glue compressor
env=np.abs(mix).max(1); env=ss.lfilter([1-np.exp(-1/(0.01*SR))],[1,-np.exp(-1/(0.01*SR))],env)
thr=np.percentile(env,90)*0.8; g=np.where(env>thr,(thr/env)**0.5,1); mix*=g[:,None]
mix=mix/np.max(np.abs(mix))*2.0; mix=np.tanh(mix)/np.tanh(2.0)*0.95
L=int((NB*BAR+3)*SR); fd=int(3*SR)
def fin(x): x=x[:L].copy(); x[-fd:]*=np.linspace(1,0,fd)[:,None]; return x
sf.write(f'{OUT}/Hit_Trap_FSm_140bpm.wav',fin(mix),SR,subtype='PCM_24')
pk=max(np.abs(s).max() for s in stems.values())
for k,v in stems.items(): sf.write(f'{OUT}/stems/{k}.wav',fin(v/pk*0.9),SR,subtype='PCM_24')
# --------------- MIDI ---------------
TPB=480; tick=lambda sec:int(round(sec/BEAT*TPB))
for name,notes in midi.items():
    mf=mido.MidiFile(ticks_per_beat=TPB); tr=mido.MidiTrack(); mf.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(BPM))); tr.append(mido.MetaMessage('track_name',name=name))
    ch=9 if name=='drums' else 0; ev=[]
    for t,m,d,v in notes: ev+= [(tick(t),1,'note_on',m,v),(tick(t+d*0.98),0,'note_off',m,0)]
    ev.sort(); now=0
    for tk,_,typ,m,v in ev: tr.append(mido.Message(typ,note=int(m),velocity=int(v),channel=ch,time=tk-now)); now=tk
    mf.save(f'{OUT}/midi/{name}.mid')
with open(f'{OUT}/STRUTTURA.txt','w') as fh:
    fh.write(f'Hit Trap - 140 BPM - Fa# minore - giro: F#m | D | A | C#\n\n')
    for sec,b0 in marks:
        n=dict(SECTIONS)[sec]; t=b0*BAR
        fh.write(f'{sec.upper():6s} battuta {b0+1:3d}  ({int(t//60)}:{t%60:05.2f})  {n} battute\n')
print('ok',NB,L/SR)
