"""One command: python3 run.py            development sample only
               python3 run.py --holdout  also opens the held-back period (use once, when the list of formulas is final)
Rebuilds every score as it would have looked on each date, then measures what happened next. See ../NOTES.md for the rules set beforehand."""
import sys,os,json,csv,bisect,collections,statistics as st,random,pickle,time
import numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import load,returns,pit
SPLIT='2024-12-05'                                  # returns must END by here to count as development
MIN_TRADE,COST=1.0,.5                               # Rs crore a day; % each way
def ranks(R,k,down=False,group=None,only=None):
    """Percentile rank 0 to 100, 100 is best. Groups under 8 are ranked against everyone, as in the app."""
    G=collections.defaultdict(list);out={}
    for o in R:
        if o.get(k) is not None and (only is None or only(o)): G[o[group] if group else 0].append(o)
    every=sorted(o[k] for v in G.values() for o in v)
    for L in G.values():
        v=sorted(o[k] for o in L) if len(L)>=8 else every
        for o in L: r=(bisect.bisect_left(v,o[k])+bisect.bisect_right(v,o[k]))/2/len(v)*100;out[o['s']]=100-r if down else r
    return out
def avg(v): v=[x for x in v if x is not None];return sum(v)/len(v) if v else None
def v0(R,trend=('r6m','r1y','v200'),growth=('s3','s5','p3','p5','qs','qp')):
    """The app's score as it stands, less pledging, bad loans and institutional buying, which have no history on file.
    The 60 limit for missing safety data is not applied to lenders, because it is our history that lacks their bad loans, not the score."""
    P=dict(quality=(25,('roe','roce','roa_','cc')),growth=(25,growth),value=(20,('pe','pb','ev')),safety=(15,('de','icr')),trend=(10,trend))
    K={k:ranks(R,k,k in('pe','pb','ev','de','vol','iss'),'sec' if k in('pe','pb','ev') else None) for _,(w,ks) in P.items() for k in ks};out={};parts={}
    for o in R:
        s=o['s'];x={p:avg([0 if k=='pe' and o['loss'] else K[k].get(s) for k in ks]) for p,(w,ks) in P.items()}
        if o['loss'] and x['quality'] is not None: x['quality']=min(40,x['quality'])
        u=[p for p in P if x[p] is not None];parts[s]=x
        if x['quality'] is None or x['value'] is None or len(u)<4: continue
        v=sum(x[p]*P[p][0] for p in u)/sum(P[p][0] for p in u);c=[z for z,t in((40,o['loss']),(50,o.get('lump')),(60,('safety' not in u and not o['fin']) or 'growth' not in u)) if t]
        out[s]=min([v]+c)
    return out,parts
DOWN={'acc','ag','vol','iss','lev'}
def signals(R,group=None):
    """Each planned signal as a rank, companies and lenders ranked apart"""
    K={}
    for k in('acc','ag','gp','mom','sue','vol','iss','lev','roa','roe','r1y'):
        K[k]={}
        for f in(0,1): K[k].update(ranks(R,k,k in DOWN,group,lambda o,f=f:o['fin']==f))
    ey,by,ov=ranks(R,'ey',0,'sec'),ranks(R,'by',0,'sec'),ranks(R,'ov',0,'sec');K['val']={o['s']:avg([ey.get(o['s']),by.get(o['s']),ov.get(o['s'])]) for o in R if o['s'] in ey};return K
def blend(R,K,spec):
    out={}
    for o in R:
        s=o['s'];u=[avg([K[k].get(s) for k in ks]) for ks in spec(o)];u=[x for x in u if x is not None]
        if len(u)==len(spec(o)): out[s]=sum(u)/len(u)
    return out
V3=lambda o:[('roa','roe'),('val',),('mom','sue'),('vol','iss')] if o['fin'] else [('gp','acc'),('val',),('mom','sue'),('vol','iss','ag','lev')]
FORM={'V0 old score':lambda R,K,G:v0(R)[0],'V1 old, 12-1 month momentum':lambda R,K,G:v0(R,trend=('mom',))[0],'V2 old, latest profit change':lambda R,K,G:v0(R,growth=('sue',))[0],
 'V3 four equal parts':lambda R,K,G:blend(R,K,V3),'V4 four parts, inside sector':lambda R,K,G:blend(R,G,V3),'V5 value and momentum':lambda R,K,G:blend(R,K,lambda o:[('val',),('mom','sue')])}
SIG=['acc','ag','gp','mom','sue','vol','iss','val','lev']
def snapshot(X,i,A,S,sec):
    day=X['days'][i];R=[]
    for s,v in S.items():
        j=X['ix'].get(s)
        if j is None or i<21 or np.isnan(X['C'][i,j]): continue
        if np.median(X['T'][i-19:i+1,j])<MIN_TRADE: continue
        o=pit.figures(v,A.get(s,[]),day,float(X['C'][i,j]))
        if not o or not o.get('mc') or o.get('by',1)<=0: continue
        o.update(s=s,fin=int(o['fin']),sec=sec.get(s) or ('Financial Services' if o['fin'] else 'Unclassified'))
        if o['fin']: o['roa_']=o.get('roa')
        p=X['I'][:i+1,j]
        def back(a,b):
            if i<a or np.isnan(p[i-a]) or p[i-a]<=0 or X['B'][i-a+1:i+1,j].any(): return None
            return (p[i-b]/p[i-a]-1)*100
        o['r6m'],o['r1y'],o['mom']=back(125,0),back(249,0),back(252,21)
        if i>=199 and not np.isnan(p[i-199:]).any(): o['v200']=p[i]/p[i-199:].mean()*100
        if o['r1y'] is not None: r=np.diff(np.log(np.maximum(p[i-249:],1e-9)));o['vol']=float(r.std())
        R.append(o)
    return R
def rho(a,b):
    r=lambda v:np.argsort(np.argsort(v,kind='stable'),kind='stable');return float(np.corrcoef(r(np.array(a)),r(np.array(b)))[0,1])
def nw(v,lag):
    """t-value of the mean, allowing for overlapping returns (Newey and West)"""
    v=np.array(v);n=len(v)
    if n<4: return None
    e=v-v.mean();s=(e@e)/n
    for l in range(1,min(lag,n-1)+1): s+=2*(1-l/(lag+1))*(e[l:]@e[:-l])/n
    return float(v.mean()/np.sqrt(max(s,1e-12)/n))
def boot(v,block=4,n=4000,seed=1):
    """90% range of the mean from resampling blocks of neighbouring quarters"""
    r=random.Random(seed);m=len(v);block=min(block,m);out=[]
    for _ in range(n):
        x=[]
        while len(x)<m: a=r.randrange(m);x+=[v[(a+k)%m] for k in range(block)]
        out.append(sum(x[:m])/m)
    out.sort();return [out[int(.05*n)],out[int(.95*n)]]
def main(holdout,first=False,months=(3,6,9,12),gap=3):
    A=load.actions();S,note=load.filings(A,first);X=returns.load(A);sec={r['s']:r['sec'] for r in csv.DictReader(open('/home/claude/app/web/data/stocks.csv'))};days=X['days']
    starts=[next(i for i,d in enumerate(days) if d>=f'{y}-{m:02d}-01') for y in range(2019,2027) for m in months if '2019-06'<=f'{y}-{m:02d}'<='2026-12'];end=len(days)-1;res=[]
    firms={x['symbol'] for x in json.load(open(load.RAW+'/index.json'))}
    for q,i in enumerate(starts):
        nxt={h:starts[q+h//gap] for h in(3,6,12) if h%gap==0 and q+h//gap<len(starts)}
        if days[i]>='2024-12-01' and not holdout: break
        R=snapshot(X,i,A,S,sec)
        if len(R)<150: continue
        K,G=signals(R),signals(R,'sec');F={n:f(R,K,G) for n,f in FORM.items()};F.update({k:K[k] for k in SIG});by=sorted(R,key=lambda o:-o['mc']);big={o['s'] for o in by[:250]}
        def ret(s,h):
            j=X['ix'][s];e=nxt[h];v=X['I'][e,j]/X['I'][i,j]
            return None if X['B'][i+1:e+1,j].any() else (v-1)*100
        fw={h:{o['s']:r for o in R if (r:=ret(o['s'],h)) is not None} for h in nxt}
        gone=[]
        for s,d in X['gone'].items():                    # tradable companies that later left and could not be scored
            j=X['ix'][s]
            if s in firms and not np.isnan(X['C'][i,j]) and np.median(X['T'][i-19:i+1,j])>=MIN_TRADE: gone.append(s)
        z=dict(day=days[i],n=len(R),ends={h:days[e] for h,e in nxt.items()},fw=fw,F=F,big=big,sec={o['s']:o['sec'] for o in R},fin={o['s'] for o in R if o['fin']},gone=[(s,s in fw.get(min(fw,default=0),{}),{h:(X['I'][e,X['ix'][s]]/X['I'][i,X['ix'][s]]-1)*100 for h,e in nxt.items()}) for s in gone],parts=v0(R)[1])
        res.append(z)
    main.S,main.A=S,A;return res,note,X
def table(res,f,h,keep,only=None,neutral=False):
    """One formula, one horizon: average rank correlation, top fifth less the average stock before and after costs, and its range"""
    ic,gross,net,beat,spread,d=[],[],[],[],[],[];prev=None
    for z in res:
        if h not in z['fw'] or not keep(z,h): continue
        fw=z['fw'][h];s=[x for x in z['F'][f] if z['F'][f][x] is not None and x in fw and (only is None or only(z,x))]
        if len(s)<60: continue
        v=z['F'][f];r=dict(fw)
        base=s;m=st.mean(r[x] for x in base);md=st.median(r[x] for x in base)
        if neutral:
            g=collections.defaultdict(list)
            for x in base: g[z['sec'][x]].append(r[x])
            r={x:r[x]-(st.mean(g[z['sec'][x]]) if len(g[z['sec'][x]])>=5 else m) for x in base};m=st.mean(r.values());md=st.median(r.values())
        s.sort(key=lambda x:(-v[x],x));k=len(s)//5;top=set(s[:k]);bot=s[-k:]
        ic.append(rho([v[x] for x in s],[r[x] for x in s]));gr=st.mean(r[x] for x in top)-m;turn=1 if prev is None else 1-len(top&prev)/k;prev=top if h==3 else None
        gross.append(gr);net.append(gr-2*COST*turn);beat.append(100*sum(r[x]>md for x in top)/k);spread.append(st.mean(r[x] for x in top)-st.mean(r[x] for x in bot));d.append(z['day'])
    if not ic: return None
    lag=h//3-1;return dict(n=len(ic),ic=st.mean(ic),t=nw(ic,max(lag,1)),pos=sum(x>0 for x in ic),gross=st.mean(gross),net=st.mean(net),beat=st.mean(beat),spread=st.mean(spread),range=boot(gross),days=d,ics=ic,grosses=gross)
DEV=lambda z,h:z['ends'][h]<=SPLIT
HOLD=lambda z,h:z['day']>='2024-12-01'
def pair(res,a,b,h,keep,only=None):
    """Formula a less formula b on the same companies and dates"""
    out=[]
    for z in res:
        if h not in z['fw'] or not keep(z,h): continue
        fw,A,B=z['fw'][h],z['F'][a],z['F'][b];s=[x for x in A if A[x] is not None and B.get(x) is not None and x in fw and (only is None or only(z,x))]
        if len(s)>=60: r=[fw[x] for x in s];out.append(rho([A[x] for x in s],r)-rho([B[x] for x in s],r))
    return (len(out),st.mean(out),boot(out)) if len(out)>1 else None
if __name__=='__main__':
    if '--july' in sys.argv:                         # the old three-year table, with its errors corrected
        out=[]
        for z in (z for z in main(True,months=(7,),gap=12)[0] if 12 in z['fw']):
            s=sorted((x for x in z['F']['V0 old score'] if x in z['fw'][12]),key=lambda x:-z['F']['V0 old score'][x]);r=z['fw'][12];k=len(s)//5;m=st.median(r[x] for x in s);print(z['day'],len(s),'typical',round(m,1),'fifths',[round(st.median(r[x] for x in s[i*k:(i+1)*k]),1) for i in range(5)],'average',[round(st.mean(r[x] for x in s[i*k:(i+1)*k]),1) for i in range(5)],'top fifth beating typical',round(100*sum(r[x]>m for x in s[:k])/k),'rank corr',round(rho([z['F']['V0 old score'][x] for x in s],[r[x] for x in s]),3))
        sys.exit()
    hold='--holdout' in sys.argv;t0=time.time();res,note,X=main(hold,'--first' in sys.argv);print('filings used',note)
    print('starts',[(z['day'],z['n'],len(z['gone'])) for z in res]);sm=lambda f:f if len(f)<34 else f[:33]
    P=[('development, before June 2023 (part data)',lambda z,h:DEV(z,h) and z['day']<'2023-06'),('development, from June 2023 (full data)',lambda z,h:DEV(z,h) and z['day']>='2023-06'),('development, all',DEV)]+([('HOLD-OUT',HOLD),('everything',lambda z,h:True)] if hold else [])
    for n,k in P:
        for h in(3,6,12):
            print(f'\n{n}, next {h} months\n{"":34}starts  rank corr  t     above 0  top fifth less average: gross, net [90% range]   beat typical  top-bottom')
            for f in list(FORM)+SIG:
                r=table(res,f,h,k)
                if r: print(f"{f:34}{r['n']:4}   {r['ic']:+.3f}   {r['t'] or 0:+5.1f}   {r['pos']:2}/{r['n']:<2}   {r['gross']:+6.2f} {r['net']:+6.2f} [{r['range'][0]:+.2f} {r['range'][1]:+.2f}]   {r['beat']:.0f}%   {r['spread']:+.1f}")
    every=lambda z,h:True;SUB=[('2019-20',lambda z,h:DEV(z,h) and z['day']<'2021'),('2021-22',lambda z,h:DEV(z,h) and '2021'<=z['day']<'2023'),('2023-24',lambda z,h:DEV(z,h) and z['day']>='2023')]
    big,small=lambda z,x:x in z['big'],lambda z,x:x not in z['big'];x=lambda r,k='ic':'   –  ' if r is None else f'{r[k]:+.3f}' if k=='ic' else f'{r[k]:+.2f}'
    print('\nTHE RULES SET BEFOREHAND, next 3 months\n'+f"{'':34}development  hold-out   2019-20 2021-22 2023-24   largest 250  the rest   sector-neutral   gain over V0 [90% range]")
    for f in list(FORM)+SIG:
        p=pair(res,f,'V0 old score',3,every);print(f'{f:34}',x(table(res,f,3,DEV)),'     ',x(table(res,f,3,HOLD)),'  ',*[x(table(res,f,3,k)) for _,k in SUB],'  ',x(table(res,f,3,every,big)),'    ',x(table(res,f,3,every,small)),'   ',x(table(res,f,3,every,None,True)),'      ',f'{p[1]:+.3f} [{p[2][0]:+.3f} {p[2][1]:+.3f}] {p[0]} starts' if p else '')
    print('\nLenders and insurers only, everything, 3 months');[print(f'{f:34}',r['n'],x(r),x(r,'net'),r['range']) for f in list(FORM)+SIG if (r:=table(res,f,3,every,lambda z,s:s in z['fin']))]
    print('\nCompanies that later left NSE and could not be scored: next 12 months');[print(z['day'],len(z['gone']),'middle return',round(st.median(v),1),'against',round(st.median(z['fw'][12].values()),1)) for z in res if 12 in z['fw'] and (v:=[g[2][12] for g in z['gone'] if 12 in g[2]])]
    pickle.dump(res,open('../raw/result%s.pkl'%('_hold' if hold else ''),'wb'));print(round(time.time()-t0),'seconds')
