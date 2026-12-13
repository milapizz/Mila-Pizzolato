import numpy as np, soundfile as sf, scipy.signal as ss
SR=44100; BPM=130; BEAT=60/BPM; BAR=4*BEAT; S16=BEAT/4
rng=np.random.default_rng(7)
def mtof(m): return 440*2**((m-69)/12)
# ---------- structure (bars) ----------
SECTIONS=[('intro',8),('hook',16),('verse',16),('hook',16),('verse2',8),('outro',8)]
NB=sum(n for _,n in SECTIONS); N=int((NB*BAR+3)*SR)
L=lambda: np.zeros((N,2))
def env_adsr(n,a,d,s,r,sr=SR):
    a=max(1,int(a*sr)); d=max(1,int(d*sr)); r=max(1,int(r*sr)); e=np.full(n,s,float)
    e[:a]=np.linspace(0,1,a)[:n] if n>=a else np.linspace(0,1,a)[:n]
    if n>a: e[a:a+d]=np.linspace(1,s,d)[:max(0,min(d,n-a))]
    e[-r:]*=np.linspace(1,0,min(r,n)); return e
def add(buf,t,sig,pan=0.0,g=1.0):
    i=int(t*SR); sig=sig[:max(0,N-i)]
    l=np.cos((pan+1)*np.pi/4); r=np.sin((pan+1)*np.pi/4)
    buf[i:i+len(sig),0]+=sig*g*l*1.414; buf[i:i+len(sig),1]+=sig*g*r*1.414
def lp(x,fc,o=2): b,a=ss.butter(o,fc/(SR/2)); return ss.lfilter(b,a,x)
def hp(x,fc,o=2): b,a=ss.butter(o,fc/(SR/2),'high'); return ss.lfilter(b,a,x)
def bp(x,lo,hi,o=2): b,a=ss.butter(o,[lo/(SR/2),hi/(SR/2)],'band'); return ss.lfilter(b,a,x)
# ---------- drum sounds ----------
def kick():
    n=int(0.45*SR); t=np.arange(n)/SR
    f=45+140*np.exp(-t*38); ph=2*np.pi*np.cumsum(f)/SR
    x=np.sin(ph)*np.exp(-t*7)+0.4*np.exp(-t*300)*rng.standard_normal(n)*0.3
    return np.tanh(1.8*x)
def clap():
    n=int(0.35*SR); t=np.arange(n)/SR; nz=rng.standard_normal(n)
    e=np.zeros(n)
    for k,o in enumerate([0,0.009,0.018,0.026]):
        i=int(o*SR); e[i:]+=np.exp(-(t[:n-i])*(90 if k<3 else 16))
    x=bp(nz,900,5200)*e; body=np.sin(2*np.pi*190*t)*np.exp(-t*30)*0.4
    return np.tanh(1.4*(x+body))*0.9
def hat(open_=False):
    n=int((0.35 if open_ else 0.06)*SR); t=np.arange(n)/SR
    x=hp(rng.standard_normal(n),7500,4); sq=sum(np.sign(np.sin(2*np.pi*f*t)) for f in [317,541,733,912,1170])
    x=x+0.15*hp(sq,7000,2); return x*np.exp(-t*(9 if open_ else 70))*0.5
def perc(freq=820):
    n=int(0.12*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*freq*t+3*np.sin(2*np.pi*freq*1.48*t)*np.exp(-t*40))*np.exp(-t*35))*0.5
def riser(dur):
    n=int(dur*SR); t=np.arange(n)/SR; x=rng.standard_normal(n)
    out=np.zeros(n); seg=2048
    for i in range(0,n,seg):
        fc=400+9000*(i/n)**2; out[i:i+seg]=bp(x[i:i+seg],fc*0.7,min(fc*1.3,20000))
    return out*(t/dur)**2*0.35
K,C,H,OH=kick(),clap(),hat(),hat(True)
# ---------- 808 with glide ----------
def b808(segments):
    # segments: list of (start_time, dur, midi, glide_from or None)
    out=np.zeros(N)
    for st,dur,m,gf in segments:
        n=int((dur+0.05)*SR); t=np.arange(n)/SR
        f=np.full(n,mtof(m))
        if gf is not None:
            gl=int(0.09*SR); f[:gl]=mtof(gf)*(mtof(m)/mtof(gf))**(np.linspace(0,1,gl)**0.6)
        f=f*(1+0.6*np.exp(-t*60))  # click/punch
        ph=2*np.pi*np.cumsum(f)/SR; x=np.sin(ph)+0.12*np.sin(2*ph)
        e=np.minimum(1,t/0.003)*np.exp(-t*(0.9 if dur>1 else 2.2)); rel=int(0.04*SR)
        e[-rel:]*=np.linspace(1,0,rel); x=np.tanh(2.4*x*e)*0.9
        i=int(st*SR); out[i:i+n]=x[:max(0,N-i)] if i+n>N else x  # mono, cut previous (choke)
    return out
# ---------- melodic instruments ----------
def bell(m,dur):
    n=int((dur+1.2)*SR); t=np.arange(n)/SR; f=mtof(m)
    x=np.sin(2*np.pi*f*t+1.8*np.exp(-t*3)*np.sin(2*np.pi*f*3.5*t))
    x+=0.3*np.sin(2*np.pi*f*2*t)*np.exp(-t*4)
    return x*np.exp(-t*2.2)*np.minimum(1,t/0.002)*0.28
def pad(notes,dur):
    n=int((dur+0.6)*SR); t=np.arange(n)/SR; x=np.zeros(n)
    for m in notes:
        for d in (-0.08,0,0.07):
            f=mtof(m)*2**(d/12); x+=ss.sawtooth(2*np.pi*f*t+rng.uniform(0,6))
    x=lp(x,1300,2)/(len(notes)*3)
    e=env_adsr(n,0.6,0.5,0.8,0.8); return x*e*0.5
def choir(m,dur):  # airy vocal-ish lead
    n=int((dur+0.4)*SR); t=np.arange(n)/SR; f=mtof(m)*(1+0.004*np.sin(2*np.pi*5.2*t)*np.minimum(1,t/0.4))
    ph=2*np.pi*np.cumsum(f)/SR; x=ss.sawtooth(ph)*0.5+np.sin(ph)
    x=bp(x,500,2600,2)+0.6*bp(x,1000,1300,2)
    return x*env_adsr(n,0.08,0.2,0.75,0.35)*0.22
# ---------- composition (F# minor, original) ----------
# progression (2 bars each): F#m(add9) - Dmaj7 - Bm9 - C#7sus->C#7 (harmonic minor)
PROG=[([54,57,61,64,68],42),([50,54,57,61],38),([47,54,57,61,64],35),([49,54,56,59],37)]
# bell motif per 2-bar chord: 16th-step positions (0..31) and midi notes
MOTIF=[[(0,73),(3,76),(6,73),(8,80),(12,78),(14,76),(22,73),(24,71)],
       [(0,69),(3,73),(6,76),(8,78),(12,76),(14,73),(20,69),(24,68)],
       [(0,71),(3,73),(6,74),(8,78),(12,76),(16,74),(22,73),(26,71)],
       [(0,68),(3,71),(6,73),(8,77),(12,76),(14,73),(18,71),(24,77)]]
# 808 rhythm in 16ths for 2 bars per chord: (step,len_steps,semitone offset, glide)
B_PAT=[(0,10,0,None),(10,6,0,None),(16,7,0,None),(23,3,12,0),(26,6,0,12)]
KICK=[0,10,16,23,26]  # follows 808
CLAPS=[8,24]          # half-time: beat 3 of each bar
def hat_pattern(bar,sec):
    steps=[]; 
    base=list(range(0,16,2)) if sec in('verse','verse2') else list(range(16))[::1]
    if sec=='hook': base=[s for s in range(16) if s%2==0]+[3,7,11,15][:2+bar%3]
    for s in sorted(set(base)): steps.append((s*S16,0.55 if s%4 else 0.8))
    if bar%2==1:  # triplet/32nd roll at end
        for k in range(6): steps.append((12*S16+k*S16*2/3, 0.35+0.07*k))
    if bar%4==3:
        for k in range(8): steps.append((14*S16+k*S16/4,0.3+0.05*k))
    return steps
dr=L(); bs=np.zeros(N); mel=L(); padb=L(); fx=L(); segs=[]
bar0=0
for sec,nb in SECTIONS:
    for b in range(nb):
        gb=bar0+b; T=gb*BAR+0.0; ci=(gb//2)%4; first=(gb%2==0)
        chord,root=PROG[ci]
        drums = sec in('hook','verse','verse2')
        full  = sec=='hook'
        # pad / chords
        if first: add(padb,T,pad(chord,2*BAR),0,0.9 if sec!='verse' else 0.7)
        # bell motif (intro, hooks, outro; sparse in verse)
        mot=[x for x in MOTIF[ci] if (x[0]//16)==(gb%2)]
        for st,m in mot:
            if sec in('verse','verse2') and st%16 not in(0,8): continue
            add(mel,T+(st%16)*S16,bell(m,0.3),pan=rng.uniform(-0.3,0.3),g=0.9 if sec!='intro' else 0.7)
            if sec=='hook': add(mel,T+(st%16)*S16+3*S16,bell(m+12,0.2)*0.25,pan=0.6)  # delay echo
        if full and first:  # choir lead long notes in hook
            add(mel,T,choir(chord[2]+12,BAR*0.9),-0.2,0.8); add(mel,T+BAR,choir(chord[1]+12,BAR*0.9),0.2,0.8)
        if sec=='intro' and b>=4 and b%2==0 and False: pass
        if drums:
            for st,ln,off,gl in B_PAT:
                if (st//16)!=(gb%2): continue
                if sec in('verse','verse2') and st==23 and gb%4!=3: continue
                segs.append((T+(st%16)*S16,ln*S16,root+off,(root+gl) if gl is not None else None))
            for s in KICK:
                if (s//16)==(gb%2): add(dr,T+(s%16)*S16,K,0,0.9)
            for s in CLAPS: add(dr,T+(s%16)*S16,C,0,0.75)
            for t_,v in hat_pattern(gb,sec): add(dr,T+t_+rng.uniform(0,0.004),H*v,0.25,0.6)
            if full and gb%2==1: add(dr,T+15*S16,OH,-0.3,0.4)
            if gb%4==2: add(dr,T+6*S16,perc(820),-0.5,0.5); add(dr,T+13*S16,perc(1090),0.5,0.4)
        elif sec=='intro' and b>=4:
            for s in range(0,16,4): add(dr,T+s*S16,H*0.4,0.25,0.5)
        if sec=='outro' and b<4:
            if first: segs.append((T,2*BAR*0.9,root,None))
            add(dr,T+8*S16,C,0,0.5)
    # riser into each new section
    if sec in('intro','verse','verse2'):
        add(fx,(bar0+nb)*BAR-2*BAR,riser(2*BAR),0,0.8)
    bar0+=nb
segs.sort(); 
# choke: each 808 ends where next starts
segs=[(s,min(d,(segs[i+1][0]-s) if i+1<len(segs) else d),m,g) for i,(s,d,m,g) in enumerate(segs)]
bs=b808(segs)
# ---------- mixing ----------
# sidechain pad & melody on kicks
sc=np.ones(N)
for sec_i,(s,d,m,g) in enumerate(segs):
    i=int(s*SR); k=min(int(0.25*SR),N-i); sc[i:i+k]=np.minimum(sc[i:i+k],1-0.5*np.exp(-np.arange(k)/SR*14))
padb*=sc[:,None]; mel*=sc[:,None]**0.5
# simple stereo reverb via multi-tap filtered delays
def verb(x,mix=0.25):
    out=np.zeros_like(x)
    for d,g in [(0.029,0.5),(0.041,0.45),(0.067,0.4),(0.089,0.35),(0.113,0.3),(0.157,0.25),(0.211,0.2),(0.293,0.15)]:
        i=int(d*SR); out[i:,0]+=x[:-i,0]*g; i2=int(d*1.13*SR); out[i2:,1]+=x[:-i2,1]*g
    out=np.stack([lp(out[:,0],5000),lp(out[:,1],5000)],1); return x+mix*out
mel=verb(mel,0.45); padb=verb(padb,0.3); dr[:,:]=dr+0.12*(verb(dr,1)-dr)
mix=dr*0.85+np.stack([bs,bs],1)*0.95+mel*0.8+padb*0.6+fx*0.5
mix[:,0]=hp(mix[:,0],22,2); mix[:,1]=hp(mix[:,1],22,2)
# glue + limiter
mix=mix/np.max(np.abs(mix))*1.4; mix=np.tanh(mix)*0.93
fade=int(2.5*SR); mix[-fade:]*=np.linspace(1,0,fade)[:,None]
mix=mix[:int((NB*BAR+2.5)*SR)]
import sys
sf.write(sys.argv[1],mix,SR,subtype='PCM_24')
print("bars",NB,"dur",len(mix)/SR)
