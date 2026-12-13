import numpy as np, soundfile as sf, scipy.signal as ss, sys
SR=44100; BPM=130; BEAT=60/BPM; BAR=4*BEAT; S16=BEAT/4
rng=np.random.default_rng(11)
mtof=lambda m:440*2**((m-69)/12)
SECTIONS=[('intro',8),('hook',16),('verse',16),('hook',16),('verse',8),('outro',4)]
NB=sum(n for _,n in SECTIONS); N=int((NB*BAR+3)*SR)
def flt(x,fc,kind='low',o=2):
    b,a=ss.butter(o,np.array(fc)/(SR/2),kind); return ss.lfilter(b,a,x)
def add(buf,t,sig,pan=0.,g=1.):
    i=int(t*SR)
    if i>=N: return
    sig=sig[:N-i]; l=np.cos((pan+1)*np.pi/4)*1.414; r=np.sin((pan+1)*np.pi/4)*1.414
    buf[i:i+len(sig),0]+=sig*g*l; buf[i:i+len(sig),1]+=sig*g*r
# ---------- drums ----------
def kick():
    n=int(0.3*SR); t=np.arange(n)/SR; f=50+180*np.exp(-t*45)
    x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*12)
    x+=flt(rng.standard_normal(n),[2000,8000],'band')*np.exp(-t*250)*0.5
    return np.tanh(2.5*x)*0.9
def snare():
    n=int(0.3*SR); t=np.arange(n)/SR
    body=np.sin(2*np.pi*np.cumsum(240-60*t*3)/SR)*np.exp(-t*25)
    nz=flt(rng.standard_normal(n),[1200,9000],'band')*np.exp(-t*18)
    clap=np.zeros(n)
    for o in (0,0.008,0.016): i=int(o*SR); clap[i:]+=np.exp(-t[:n-i]*120)
    clap=flt(rng.standard_normal(n),[1000,4000],'band')*(clap+np.exp(-t*20)*0.6)
    return np.tanh(2.2*(0.6*body+0.8*nz+0.9*clap))*0.85
def hat(dec=80,amp=0.45):
    n=int(0.12*SR); t=np.arange(n)/SR
    x=flt(rng.standard_normal(n),8000,'high',4)+0.2*flt(sum(np.sign(np.sin(2*np.pi*f*t)) for f in (345,560,780,1015)),7000,'high')
    return x*np.exp(-t*dec)*amp
def openhat(): 
    n=int(0.4*SR); t=np.arange(n)/SR; return flt(rng.standard_normal(n),7000,'high',4)*np.exp(-t*8)*0.3
def rim():
    n=int(0.08*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*1700*t)*0.6+flt(rng.standard_normal(n),3000,'high'))*np.exp(-t*60)*0.4
K,SN,OH,RIM=kick(),snare(),openhat(),rim()
HATS=[hat(70,0.45),hat(90,0.4),hat(60,0.5)]
# ---------- 808 ----------
def render808(segs):
    out=np.zeros(N)
    for st,dur,m,frm in segs:
        n=int(dur*SR)+int(0.02*SR); t=np.arange(n)/SR; f=np.full(n,mtof(m))
        if frm is not None:
            g=int(min(0.12,dur*0.5)*SR); f[:g]=mtof(frm)*(mtof(m)/mtof(frm))**(np.linspace(0,1,g)**0.5)
        f*=1+0.5*np.exp(-t*70)
        ph=2*np.pi*np.cumsum(f)/SR; x=np.sin(ph)
        e=np.minimum(1,t/0.002)*np.exp(-t*0.6); r=int(0.02*SR); e[-r:]*=np.linspace(1,0,r)
        x=np.tanh(5*x*e)            # hard distortion
        x=0.7*x+0.3*np.tanh(9*x)    # grit
        i=int(st*SR); out[i:i+n]=x[:max(0,min(n,N-i))]
    lowpart=flt(out,180,'low',2); hi=flt(out,180,'high',2)
    return lowpart*0.95+hi*0.35
# ---------- lead: dark pluck/flute in F# minor (phrygian flavour) ----------
def pluck(m,dur):
    n=int((dur+0.5)*SR); t=np.arange(n)/SR; f=mtof(m)
    ph=2*np.pi*f*t; x=ss.sawtooth(ph)+ss.square(ph*1.003,0.3)*0.5
    cut=np.clip(600+5000*np.exp(-t*9),100,15000); y=np.zeros(n); seg=512
    for i in range(0,n,seg): y[i:i+seg]=flt(x[i:i+seg],cut[i],'low',1)
    return y*np.exp(-t*3.5)*np.minimum(1,t/0.003)*0.25
def bellhi(m,dur):
    n=int((dur+0.8)*SR); t=np.arange(n)/SR; f=mtof(m)
    return np.sin(2*np.pi*f*t+2*np.exp(-t*5)*np.sin(2*np.pi*f*4*t))*np.exp(-t*3)*0.12
def drone(m,dur):
    n=int((dur+0.3)*SR); t=np.arange(n)/SR; x=np.zeros(n)
    for d in (-0.1,0.1): x+=ss.sawtooth(2*np.pi*mtof(m)*2**(d/12)*t)
    x=flt(x,500,'low',2)*0.12; a=int(0.4*SR); x[:a]*=np.linspace(0,1,a); x[-a:]*=np.linspace(1,0,a); return x
# 4-bar lead loop: (step in 64 sixteenths, midi, len16)
F=66
LEAD=[(0,F+12,2),(3,F+13,1),(4,F+12,2),(6,F+7,2),(10,F+10,2),(12,F+12,4),
      (16,F+15,2),(19,F+13,1),(20,F+12,2),(22,F+10,2),(26,F+7,4),
      (32,F+12,2),(35,F+13,1),(36,F+12,2),(38,F+7,2),(42,F+10,2),(44,F+3,4),
      (48,F+5,2),(51,F+7,1),(52,F+3,2),(54,F+1,2),(56,F,6)]
ROOTS=[30,30,26,25]   # 808 per bar: F#, F#, D, C#  (F#1=30? midi 30=F#1)
# 808 rhythms (16th steps in a bar): (step,len,interval,slide_from_interval)
B_HOOK=[[(0,6,0,None),(6,4,0,None),(10,3,12,0),(13,3,0,12)],
        [(0,7,0,None),(7,3,0,None),(10,6,7,0)],
        [(0,6,0,None),(6,2,0,None),(8,4,0,None),(12,4,-2,0)],
        [(0,3,0,None),(3,5,0,None),(8,4,12,0),(12,2,0,12),(14,2,5,0)]]
B_VERSE=[[(0,10,0,None),(10,6,0,None)],[(0,7,0,None),(7,9,0,None)],
         [(0,10,0,None),(10,6,0,None)],[(0,6,0,None),(6,4,0,None),(10,6,12,0)]]
HATROLLS=[ [(i*2,1) for i in range(8)],
           [(i*2,1) for i in range(6)]+[(12+i*2/3,2) for i in range(6)],
           [(i*2,1) for i in range(4)]+[(8+i,1) for i in range(4)]+[(12+i*0.5,2) for i in range(8)],
           [(i*2,1) for i in range(5)]+[(10+i*2/3,2) for i in range(3)]+[(12+i*0.25,3) for i in range(16)],
           [(i,1) for i in range(16)] ]
dr=np.zeros((N,2)); lead=np.zeros((N,2)); bass_segs=[]; atm=np.zeros((N,2))
bar0=0
for si,(sec,nb) in enumerate(SECTIONS):
    for b in range(nb):
        gb=bar0+b; T=gb*BAR; q=gb%4; root=ROOTS[q]
        last=(b==nb-1)
        # lead loop
        for st,m,ln in LEAD:
            if st//16==q:
                if sec=='verse' and st%16 not in (0,6,12): continue
                sig=pluck(m,ln*S16)
                if sec=='intro' and b<4: sig=flt(sig,900,'low',2)
                add(lead,T+(st%16)*S16,sig,pan=-0.15,g=1.0)
                if sec=='hook': add(lead,T+(st%16)*S16+3*S16,sig*0.3,pan=0.5)
                if sec=='hook' and gb%2==0 and st%16 in(0,12): add(lead,T+(st%16)*S16,bellhi(m+12,0.3),0.3)
        if q in (0,2): add(atm,T,drone(root+24+12,2*BAR),0,1)
        if sec=='outro':
            if b==0: bass_segs.append((T,BAR*2,root,None)); add(dr,T,K,0,0.9)
            continue
        if sec=='intro':
            if b>=4:
                for s in range(0,16,2): add(dr,T+s*S16,HATS[0]*0.6,0.2)
            if b==nb-1: add(dr,T+12*S16,SN,0,0.6); add(dr,T+14*S16,SN,0,0.7); add(dr,T+15*S16,SN,0,0.8)
            continue
        pat=(B_HOOK if sec=='hook' else B_VERSE)[q]
        for st,ln,iv,fr in pat:
            if last and st>=12: continue   # break before next section
            bass_segs.append((T+st*S16,ln*S16,root+iv,None if fr is None else root+fr))
            if fr is None or sec=='verse': add(dr,T+st*S16,K,0,0.95)
        # snare beat 3 (half-time), extra ghost on hooks
        add(dr,T+8*S16,SN,0,0.85)
        if sec=='hook' and q==3: add(dr,T+15*S16,SN,0,0.35)
        # hats
        roll=HATROLLS[rng.integers(0,5) if sec=='hook' else (q if q<3 else 1)]
        if last: roll=[(i*2,1) for i in range(6)]
        for pos,kind in roll:
            v=(0.9 if pos%4==0 else 0.65) if kind==1 else 0.5+0.1*rng.random()
            add(dr,T+pos*S16+rng.uniform(0,0.003),HATS[kind-1]*v,0.25)
        if sec=='hook' and q in(1,3): add(dr,T+14*S16,OH,-0.25,0.8)
        if q==2: add(dr,T+3*S16,RIM,-0.4); add(dr,T+11*S16,RIM,0.4,0.7)
    bar0+=nb
bass_segs.sort()
bass_segs=[(s,min(d,bass_segs[i+1][0]-s) if i+1<len(bass_segs) else d,m,f) for i,(s,d,m,f) in enumerate(bass_segs)]
bs=render808(bass_segs)
# sidechain lead/atm on 808 hits
sc=np.ones(N)
for s,_,_,_ in bass_segs:
    i=int(s*SR); k=min(int(0.2*SR),N-i); sc[i:i+k]=np.minimum(sc[i:i+k],1-0.45*np.exp(-np.arange(k)/SR*18))
lead*=sc[:,None]**0.6; atm*=sc[:,None]
def verb(x,mix):
    o=np.zeros_like(x)
    for d,g in [(0.031,.5),(0.047,.45),(0.071,.4),(0.097,.33),(0.131,.27),(0.173,.2),(0.239,.15),(0.317,.1)]:
        i=int(d*SR); o[i:,0]+=x[:-i,0]*g; j=int(d*1.17*SR); o[j:,1]+=x[:-j,1]*g
    return x+mix*np.stack([flt(o[:,0],4500),flt(o[:,1],4500)],1)
lead=verb(lead,0.4); atm=verb(atm,0.3)
mix=dr*1.0+np.stack([bs,bs],1)*1.0+lead*0.9+atm*0.8
for c in range(2): mix[:,c]=flt(mix[:,c],25,'high',2)
mix=np.tanh(mix/np.max(np.abs(mix))*1.8)*0.94
end=int((NB*BAR+2)*SR); mix=mix[:end]; fd=int(2*SR); mix[-fd:]*=np.linspace(1,0,fd)[:,None]
sf.write(sys.argv[1],mix,SR,subtype='PCM_24'); print(NB,len(mix)/SR)
