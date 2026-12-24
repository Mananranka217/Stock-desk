"""Total-return series from raw prices and corporate actions."""
import numpy as np,json,datetime as dt
import panel as P
def chain(closes,acts):
    """closes: [(yyyy-mm-dd, price)]. acts: [(ex-date, share factor, dividend, demerger, ...)]. Returns the value of 1 rupee, dividends kept.
    On a demerger day the return is taken as zero, because the fall in price is value handed over in another share."""
    out=[1.0];a=0;acts=sorted(acts)
    while a<len(acts) and acts[a][0]<=closes[0][0]: a+=1
    for (d0,p0),(d1,p1) in zip(closes,closes[1:]):
        k=1.0;div=0.0;dem=False
        while a<len(acts) and acts[a][0]<=d1:
            k*=acts[a][1];dem|=acts[a][3];v=acts[a][2];div+=v if v<.35*p0 else 0;a+=1
        out.append(out[-1]*(1 if dem else (p1*k+div)/p0))
    return out
REAL={'YESBANK'}   # fell 56% on 6 March 2020 when RBI took it over, so the move is real
def load(ACT):
    """B marks one-day moves too large to be trading, with no corporate action on file (capital cuts, relistings). Returns that span one are left out."""
    z=np.load(P.RAW+'/panel.npz');C,T,days,sy=z['C'],z['T'],[f'{d[:4]}-{d[4:6]}-{d[6:]}' for d in z['days']],[str(s) for s in z['sy']]
    I=np.full(C.shape,np.nan,'f8');B=np.zeros(C.shape,bool);gone={};odd=[]
    for j,s in enumerate(sy):
        i=np.flatnonzero(~np.isnan(C[:,j]))
        if len(i)<2: continue
        v=np.array(chain([(days[k],float(C[k,j])) for k in i],ACT.get(s,[])));r=v[1:]/v[:-1]
        for k in np.flatnonzero((r>1.9)|(r<.55)): odd.append((s,days[i[k+1]],round(float(r[k]),2),float(C[i[k],j]),float(C[i[k+1],j])))
        f=np.full(len(days),np.nan);f[i]=v;B[i[1:][(r>1.9)|(r<.55)],j]=s not in REAL
        last=i[-1]
        ix=np.maximum.accumulate(np.where(~np.isnan(f),np.arange(len(f)),-1));f=np.where(ix>=0,f[np.maximum(ix,0)],np.nan)
        if last<len(days)-15:                       # left NSE
            back=max(i[0],last-125);gone[s]=days[last]
            if v[-1]<.5*f[back]: f[last+1:]=0.0     # the price had already halved: count a total loss
        I[:,j]=f
    return dict(B=B,C=C,T=T,I=I,days=days,sy=sy,ix={s:j for j,s in enumerate(sy)},gone=gone,odd=odd)
