"""Point-in-time figures: what was public about a company on a given day, and nothing later."""
import datetime as dt,math
D=dt.date.fromisoformat
def year_before(e): return f'{int(e[:4])-1}{e[4:]}'
def quarters_back(e,n):
    """Quarter ends going back from e: 2024-03-31, 2023-12-31, ..."""
    y,m=int(e[:4]),int(e[5:7]);o=[]
    for _ in range(n):
        o.append(f'{y}-{m:02d}-{30 if m in(6,9) else 31}');m-=3
        if m<1: m+=12;y-=1
    return o
def known(filings,day):
    """Filings made BEFORE the day (yyyy-mm-dd). One made on the day itself may have come after the market closed, so it waits."""
    return [x for x in filings if x['filed'][:10]<day]
def split_factor(actions,after,upto):
    """Shares multiply by this between two dates (ex-date after the first, up to and including the second)"""
    k=1.0
    for d,f,*_ in actions:
        if after<d<=upto: k*=f
    return k
def share_count(filings,actions,day):
    """Latest share count on file, carried forward for splits and bonuses only"""
    x=max((x for x in filings if x.get('sh')),key=lambda x:x['e'],default=None)
    return x['sh']*split_factor(actions,x['e'],day) if x else None
def cagr(a,b,n): return ((b/a)**(1/n)-1)*100 if a and b and a>0 and b>0 else None
def figures(filings,actions,day,price):
    """Everything the scores need for one company on one day. filings: dicts with e, b, filed, fin and any of q, y, bs, cf, sh"""
    K=known(filings,day)
    if not K: return None
    last=max(K,key=lambda x:(x['e'],x['filed']))
    if (D(day)-D(last['e'])).days>460: return None      # results too old to use
    same=[x for x in K if x['b']==last['b']];pick=lambda k:{x['e']:x[k] for x in same if x.get(k)}
    Q,Y,B,F=pick('q'),pick('y'),pick('bs'),pick('cf')
    if not Y or not B: return None
    ye=max(Y);y=Y[ye];lq=max(Q) if Q else None;ttm=None
    if lq and lq>ye:
        four=quarters_back(lq,4)
        if all(q in Q for q in four): ttm={k:sum(Q[q].get(k) or 0 for q in four) for k in('rev','op','pbt','int','exc','adj','own') if any(k in Q[q] for q in four)}
    T=ttm or y;fin=last['fin'];z=B[max(B)];eq=z.get('eq') or 0;tot=z.get('tot') or 0;adj=T.get('adj')
    if T.get('rev') is None or adj is None: return None
    sh=share_count(K,actions,day);mc=sh*price if sh and price else None
    lease=0 if fin else min(4*((F.get(ye) or {}).get('lease') or 0),z.get('ofl') or 1e18);debt=(z.get('debt') or 0)+lease if 'debt' in z or tot else None
    o=dict(mc=mc,eq=eq,tot=tot,fin=fin,adj=adj,op=T.get('op'),rev=T['rev'],used=last['e'],filed=last['filed'][:10],ttm=bool(ttm),loss=adj<0 or (not fin and (T.get('op') or 0)<0))
    if tot>0: o['roa']=adj/tot*100;o['lev']=(debt or 0)/tot
    if eq>0: o['roe']=adj/eq*100
    if mc:
        if adj>0: o['pe']=mc/adj
        if eq>0: o['pb']=mc/eq
        o['ey']=adj/mc;o['by']=eq/mc
        if not fin and debt is not None and T.get('op') is not None:
            ev=mc+debt-(z.get('cash') or 0);o['ov']=T['op']/max(ev,.1*mc)
            if T['op']>0: o['ev']=ev/T['op']
    if not fin:
        ebit=(T.get('pbt') or 0)-(T.get('exc') or 0)+(T.get('int') or 0)
        if eq>0 and debt is not None:
            o['de']=debt/eq
            if eq+(z.get('mi') or 0)+debt>0: o['roce']=ebit/(eq+(z.get('mi') or 0)+debt)*100
        if (T.get('int') or 0)>0: o['icr']=ebit/T['int']
        w=[(F[e]['cfo'],Y[e]['op']) for e in sorted(Y)[-3:] if e in F and Y[e].get('op')]
        if w and sum(b for _,b in w)>0: o['cc']=sum(a for a,_ in w)/sum(b for _,b in w)*100
        if T.get('op') is not None and tot>0: o['gp']=T['op']/tot
        if ye in F and (y.get('rev') or 0)>0: o['acc']=((y.get('own') or 0)-F[ye]['cfo'])/y['rev']
    p=year_before(ye)
    if ye in B and B[ye].get('tot') and (B.get(p) or {}).get('tot',0)>0: o['ag']=B[ye]['tot']/B[p]['tot']-1
    for n in(1,3,5):
        a=Y.get(f'{int(ye[:4])-n}{ye[4:]}')
        if a: o[f's{n}']=cagr(a.get('rev'),y.get('rev'),n);o[f'p{n}']=cagr(a.get('adj'),y.get('adj'),n)
    a=lq and Q.get(year_before(lq))
    if a and (D(day)-D(lq)).days<200:
        b=Q[lq]
        if (a.get('rev') or 0)>0: o['qs']=((b.get('rev') or 0)/a['rev']-1)*100
        if (a.get('adj') or 0)>0 and b.get('adj') is not None: o['qp']=(b['adj']/a['adj']-1)*100
        if a.get('adj') is not None and b.get('adj') is not None and (y.get('rev') or 0)>0: o['sue']=(b['adj']-a['adj'])/y['rev']
    if 'sue' not in o and p in Y and Y[p].get('adj') is not None and y.get('adj') is not None and (y.get('rev') or 0)>0: o['sue']=(y['adj']-Y[p]['adj'])/4/y['rev']
    s1=[x for x in K if x.get('sh')]
    if s1:
        n=max(s1,key=lambda x:x['e']);a=next((x for x in s1 if x['e']==year_before(n['e'])),None)
        if a:
            r=n['sh']/(a['sh']*split_factor(actions,a['e'],n['e']))
            if .5<r<5: o['iss']=r-1
    return {k:v for k,v in o.items() if v is not None and not(isinstance(v,float) and not math.isfinite(v))}
