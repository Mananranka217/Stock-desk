"""Per-share earnings (12 months, without one-offs) and book value, with the date each became known -> raw/val.json. Also yearly change in each quarter's results."""
import json,re,csv,collections,datetime as dt,sys,bisect,statistics as stt
R='/home/claude/work/overview/raw/';N='/home/claude/nse/';W='/home/claude/work/overview/web/data/'
import math,html
src=open(N+'build.py').read();exec(src[:src.index("C={}\n")])   # pl(), bs(), adj() exactly as the app uses them
CRS=1e7;ISO=lambda s:dt.datetime.strptime(s.title(),'%d-%b-%Y').date()
def raw(fn,f,t):
    global cr
    old=cr
    try: cr=lambda v:None if v is None else v/CRS;p=fn(f,t)
    finally: cr=old
    if fn is pl and p: fixown(p,f)
    return p
def fixown(p,f):
    """Some companies fill the owners' share of profit wrongly. When it is far from total profit, and EPS times shares agrees with total profit, use total profit."""
    a,b=f.get('PaidUpValueOfEquityShareCapital'),f.get('FaceValueOfEquityShareCapital');o,n,e=p.get('own'),p.get('np'),p.get('eps')
    if not(a and b and o is not None and n and e) or abs(n)<1: return
    i=e*a/b/CRS
    if i and abs(o/n-1)>.4 and abs(n/i-1)<.25 and abs(o/i-1)>.35: p['bad']=o;p['own']=n;p['adj']=n-.75*(p.get('exc') or 0)
Q=collections.defaultdict(dict);A=collections.defaultdict(dict);BK=collections.defaultdict(dict);SHR=collections.defaultdict(dict);KN=collections.defaultdict(dict);TYPE={};FLAG=collections.defaultdict(list);EPS=collections.defaultdict(dict)
def shares(o):
    a,b=o.get('PaidUpValueOfEquityShareCapital'),o.get('FaceValueOfEquityShareCapital')
    return a/b/CRS if a and b and a>0 and b>0 else None
for l in open(N+'hist.jsonl'):
    d=json.loads(l)
    if 'err' in d: continue
    e=ISO(d['q']);F=d['f'].get('FourD') or {};t='BANKING' if d['bank'] else ''
    if len(F)>=8:
        p=raw(pl,F,t)
        if p and p.get('rev') is not None:
            A[d['s']][e]=(p['rev'],p.get('adj'));EPS[d['s']][e]=(p.get('eps'),p.get('own'),p.get('adj'))
            if 'bad' in p: FLAG[d['s']].append('FY'+str(e.year)[2:])
        s=shares(F) or shares(d['f'].get('OneD') or {})
        if s: SHR[d['s']][e]=s
    z=raw(bs,d['f'].get('OneI'),t)
    if z and z.get('eq'): BK[d['s']][e]=z['eq']
seen=set()
for l in open(N+'filings.jsonl'):
    d=json.loads(l)
    if 'err' in d or d['b']=='NPA': continue
    s=d['s'];e=ISO(d['q']);TYPE[s]=d['t'];f=d['f'];p=raw(pl,f.get('OneD'),d['t'])
    if p and p.get('rev') is not None: Q[s][e]=(p['rev'],p.get('adj'),p.get('op'))
    if p and 'bad' in p: FLAG[s].append(e.strftime('%b %Y'))
    if e.month==3:
        p=raw(pl,f.get('FourD'),d['t'])
        if p and p.get('rev') is not None:
            A[s][e]=(p['rev'],p.get('adj'));EPS[s][e]=(p.get('eps'),p.get('own'),p.get('adj'))
            if 'bad' in p: FLAG[s].append('FY'+str(e.year)[2:])
    n=shares(f.get('OneD') or {}) or shares(f.get('FourD') or {})
    if n: SHR[s][e]=n
    z=raw(bs,f.get('OneI'),d['t'])
    if z and z.get('eq'): BK[s][e]=z['eq']
nq=0
for l in open(R+'quarters.jsonl'):
    d=json.loads(l);s=d['s'];e=ISO(d['q']);p=raw(pl,d['f'].get('OneD'),d['t'] or ('BANKING' if TYPE.get(s)=='BANKING' else ''));nq+=1
    if p and p.get('rev') is not None and e not in Q[s]: Q[s][e]=(p['rev'],p.get('adj'),p.get('op'))
    n=shares(d['f'].get('OneD') or {})
    if n and e not in SHR[s]: SHR[s][e]=n
    z=raw(bs,d['f'].get('OneI'),d['t'])
    if z and z.get('eq') and e not in BK[s] and e.month in(3,9): BK[s][e]=z['eq']
    k=dt.datetime.strptime(d['b'].title(),'%d-%b-%Y %H:%M:%S').date()
    KN[s][e]=k
for f,q in(('30-Sep-2025','30-Sep-2025'),('31-Mar-2025','31-Mar-2025'),('31-Dec-2025','31-Dec-2025'),('31-Mar-2026','31-Mar-2026'),('30-Jun-2026','30-Jun-2026'),('30-Sep-2026','30-Sep-2026')):
    j=json.load(open(N+f'L_{f}.json'));j=j if isinstance(j,list) else j['data'];e=ISO(q)
    for x in j:
        k=dt.datetime.strptime(x['creation_Date'],'%d-%b-%Y %H:%M:%S').date();s=x['symbol']
        if e not in KN[s] or k<KN[s][e]: KN[s][e]=k
for s,L in json.load(open(R+'qlist.json')).items():      # filing dates of older quarters
    for _,q,b,_u in L:
        e=ISO(q);k=dt.datetime.strptime(b.title(),'%d-%b-%Y %H:%M:%S').date()
        if e not in KN[s] or k<KN[s][e]: KN[s][e]=k
EV=json.load(open(R+'ev.json'))['ev']
for s,r in EV.items():
    for z in r:
        if z[2]=='results':
            m,y=z[3].split();e={'Dec':dt.date(int(y),12,31),'Mar':dt.date(int(y),3,31),'Jun':dt.date(int(y),6,30),'Sep':dt.date(int(y),9,30)}[m];KN[s][e]=dt.date.fromisoformat(z[0])
def known(s,e):
    k=KN[s].get(e);lim=e+dt.timedelta(60 if e.month==3 else 45)
    return k if k and e<k<=lim+dt.timedelta(60) else lim
SP=json.load(open(R+'splits.json'))
for x in json.load(open(N+'ca.json')):      # a split and bonus on the same day is sometimes only half recorded by Yahoo
    sub=x['subject'];k=1.
    m=re.search(r'[Bb]onus\s+(\d+)\s*:\s*(\d+)',sub)
    if m: k*=(int(m[1])+int(m[2]))/int(m[2])
    m=re.search(r'[Ff]rom R[se]\.?\s*([\d.]+).*?[Tt]o R[se]\.?\s*([\d.]+)',sub)
    if m and float(m[2])>0: k*=float(m[1])/float(m[2])
    if k==1 or x['exDate'] in('-',None) or ISO(x['exDate'])>dt.date(2026,12,24): continue
    CAF=globals().setdefault('CAF',{});z=(x['symbol'],ISO(x['exDate']));CAF[z]=CAF.get(z,1)*k
for (s,d),k in CAF.items():
    L=SP.get(s) or [];i=next((i for i,v in enumerate(L) if abs((dt.date.fromisoformat(v[0])-d).days)<6),None)
    if i is None: L.append([str(d),k,1])
    elif abs(L[i][1]/L[i][2]/k-1)>.02: L[i]=[str(d),k,1]
    SP[s]=L
ST={r['s']:r for r in csv.DictReader(open(W+'stocks.csv'))};PRC={r['s']:r for r in csv.DictReader(open(W+'prices.csv'))}
# a split and bonus together is often recorded by Yahoo as the split alone, though its prices allow for both. The filed share counts show the full change.
GREW=0
for s,L in SP.items():
    for v in L or []:
        d=dt.date.fromisoformat(v[0]);k=v[1]/v[2] if v[2] else 1;b=[e for e in SHR[s] if d-dt.timedelta(380)<e<d];a=[e for e in SHR[s] if d+dt.timedelta(10)<=e<d+dt.timedelta(380)]
        if k<=1 or not a or not b: continue
        F=SHR[s][min(a)]/SHR[s][max(b)];m=F/k;n=round(m*2)/2
        if m>1.4 and abs(m/n-1)<.05: v[1]=k*n;v[2]=1;GREW+=1
print('splits completed from share counts',GREW)
prev=lambda e:{3:dt.date(e.year-1,12,31),6:dt.date(e.year,3,31),9:dt.date(e.year,6,30),12:dt.date(e.year,9,30)}[e.month]
sig=lambda v:float(f'{v:.4g}')
def adjshares(s):
    """share count at each period end, restated for later splits and bonuses; bad units dropped"""
    now=float(ST[s]['sh'] or 0) if ST.get(s) else 0
    if not now: return {},0
    sp=[(dt.date.fromisoformat(d),a/b) for d,a,b in SP.get(s) or [] if b];o={};ref=now
    for e in sorted(SHR[s],reverse=True):
        n=SHR[s][e];c=[]
        k=1.
        for d,f in sp:
            if d>e: k*=f
        c.append(n*k)
        for d,f in sp:                      # split between the period end and the filing
            if e<d<=e+dt.timedelta(75): c.append(n*k/f)
        c=[v for v in c if .25*ref<v<1.12*ref]
        if not c: continue
        v=min(c,key=lambda v:abs(math.log(v/ref)));o[e]=v;ref=v
    return o,now
V={};cnt=collections.Counter();G={}
for s in ST:
    q=Q.get(s,{});a=A.get(s,{});sh,now=adjshares(s)
    if not now or not (q or a): cnt['nothing on file']+=1;continue
    ks=sorted(sh)
    if not ks: cnt['share count only from latest filing']+=1
    def at(e):
        if e in sh: return sh[e]
        i=bisect.bisect_left(ks,e);c=[ks[j] for j in(i-1,i) if 0<=j<len(ks)]
        return sh[min(c,key=lambda k:abs((k-e).days))] if c else now
    pts={};nt=0;bad=set()
    for e in a:                            # quarters that do not add up to the year are not used
        w=[e,prev(e),prev(prev(e)),prev(prev(prev(e)))]
        if all(x in q for x in w) and a[e][0] and abs(sum(q[x][0] for x in w)/a[e][0]-1)>.2: bad.update(w)
    if bad: cnt['companies with quarters that did not add up to the year']+=1
    for e in q:
        w=[e,prev(e),prev(prev(e)),prev(prev(prev(e)))]
        if all(x in q and q[x][1] is not None and x not in bad for x in w): pts[e]=sum(q[x][1] for x in w);nt+=1
    for e in a:
        if e not in pts and a[e][1] is not None and e>=dt.date(2021,3,31): pts[e]=a[e][1]
    E=sorted((known(s,e),e,v/at(e)) for e,v in pts.items());o=[];le=None
    for k,e,v in E:
        if le and e<le: continue
        le=e;o.append([int(k.strftime('%Y%m%d')),sig(v)])
    B=[];le=None
    for k,e,v in sorted((known(s,e),e,v/at(e)) for e,v in BK.get(s,{}).items() if e>=dt.date(2021,3,31)):
        if le and e<le: continue
        le=e;B.append([int(k.strftime('%Y%m%d')),sig(v)])
    # cross-check against the EPS printed in each yearly filing, restated for the same splits
    miss=0;tried=0
    for e,(ep,ow,ad) in EPS[s].items():
        if e<dt.date(2022,1,1) or not ep or not ow or ow<=0 or e not in pts or not ad: continue
        k=1.
        for d,f1,f2 in SP.get(s) or []:
            if dt.date.fromisoformat(d)>e and f2: k*=f1/f2
        w=ep*ad/ow/k;g_=pts[e]/at(e);tried+=1
        if abs(g_/w-1)>.3 and not 3<g_/w<5.5: miss+=1     # an EPS near a quarter of the year is the last quarter's EPS, not an error in our figure
    if miss: cnt['hidden: profit, EPS and shares disagree']+=1
    if o or B: V[s]=dict(e=o,b=B,q=nt,**({'x':1} if miss else {}),**({'f':sorted(set(FLAG[s]))} if FLAG[s] else {}))
    g={}
    for e in(dt.date(2025,12,31),dt.date(2026,3,31),dt.date(2026,6,30),dt.date(2026,9,30)):
        y=dt.date(e.year-1,e.month,e.day)
        if e in q and y in q:
            r0,p0=q[y][:2];r1,p1=q[e][:2];gr=round((r1/r0-1)*100,1) if r0>1 else None
            if gr is not None and not -90<gr<900: continue
            st=None if p0 is None or p1 is None else 'l' if p1<0 and p0<0 else 'tl' if p1<0<=p0 else 'tp' if p0<=0<p1 else round((p1/p0-1)*100,1)
            g[e.strftime('%b %Y')]=[gr,st]
    G[s]=g
json.dump(dict(v=V,g=G),open(R+'val.json','w'),separators=(',',':'))
FLAG={k:v for k,v in FLAG.items() if v};print('owners\' profit corrected for',len(FLAG),'companies');json.dump(FLAG,open(R+'flag.json','w'));print(cnt,'quarter files',nq,'companies',len(V),'with 12+ quarterly points',sum(v['q']>=12 for v in V.values()),'bytes',len(json.dumps(V,separators=(',',':'))))
# check: latest P/E here against the P/E the app shows
import statistics
d=[];big=[]
for s,v in V.items():
    x=ST[s];px=float(PRC[s]['px'] or 0) if PRC.get(s) and PRC[s]['px'] else 0;ad=float(x['adj'] or 0)
    if px and ad>0 and v['e'] and v['e'][-1][1]>0:
        r=(px/v['e'][-1][1])/(float(x['sh'])*px/ad)-1;d.append(abs(r));
        if abs(r)>.1: big.append((s,round(r,2)))
print('latest P/E within 2% of app:',sum(x<.02 for x in d),'within 10%:',sum(x<.1 for x in d),'of',len(d),big[:40])
if len(sys.argv)>1:
    for s in sys.argv[1:]:
        sh,now=adjshares(s);print(s,'now',now,'splits',SP.get(s));print('  raw',{str(k):round(v,3) for k,v in sorted(SHR[s].items())});print('  adj',{str(k):round(v,3) for k,v in sorted(sh.items())});print('  annual',{str(k):[round(x or 0,1) for x in v] for k,v in sorted(A[s].items())});print('  quarters',{str(k):[round(x or 0,1) for x in v[:2]] for k,v in sorted(Q[s].items())})
