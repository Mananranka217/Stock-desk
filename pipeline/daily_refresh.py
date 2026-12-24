#!/usr/bin/env python3
"""Daily price refresh for Stock desk. Needs: pip install requests. Usage: python3 refresh.py OUT_DIR
Writes prices.csv, market.json and p00.json to p29.json. Exits with code 3 if the market gave no new session, and code 4 if a source refuses us."""
import csv,io,json,re,sys,time,html,bisect,datetime as dt,os,requests
from concurrent.futures import ThreadPoolExecutor
OUT=sys.argv[1].rstrip('/')+'/';os.makedirs(OUT,exist_ok=True)
SHARES_AS_OF=dt.date(2026,12,24)   # share counts in stocks.csv already include splits up to this day
IST=dt.timezone(dt.timedelta(hours=5.5));CR=1e7;now=dt.datetime.now(IST)
S=requests.Session();S.headers.update({'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36','Referer':'https://www.nseindia.com/','Accept':'*/*'});S.mount('https://',requests.adapters.HTTPAdapter(pool_maxsize=8))
def get(u,n=4):
    for k in range(n):
        try:
            r=S.get(u,timeout=60)
            if r.status_code==200: return r
            if r.status_code==404: return None
            if r.status_code in(401,403,429): print('Refused',r.status_code,u.split('/')[2]);os._exit(4)   # never retry a refusal
        except requests.RequestException: pass
        time.sleep(3*(k+1))
def api(p):
    r=get('https://www.nseindia.com/api/'+p)
    try: return r.json()
    except Exception: return []
r2=lambda v,n=2:None if v is None else round(v,n)
D=lambda d:d.strftime('%d-%m-%Y')
rows=list(csv.DictReader(io.StringIO(get('https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv').text)))
SY=[r['SYMBOL'] for r in rows];NAME={r['SYMBOL']:r['NAME OF COMPANY'] for r in rows}
def chart(y):
    r=get(f'https://query1.finance.yahoo.com/v8/finance/chart/{requests.utils.quote(y)}?range=5y&interval=1d')
    try:
        x=r.json()['chart']['result'][0];q=x['indicators']['quote'][0];o={}
        for i,t in enumerate(x.get('timestamp',[])):
            if q['close'][i] is not None: o[dt.datetime.fromtimestamp(t,IST).strftime('%Y%m%d')]=[r2(q[k][i]) for k in('open','high','low','close')]+[q['volume'][i] or 0]
        m=x['meta'];d=dt.datetime.fromtimestamp(m['regularMarketTime'],IST).strftime('%Y%m%d');v=m.get('regularMarketPrice')
        if v and d not in o: o[d]=[v,max(v,m.get('regularMarketDayHigh') or v),min(v,m.get('regularMarketDayLow') or v),v,m.get('regularMarketVolume') or 0]
        return dict(p=o,px=x['meta'].get('regularMarketPrice'),t=x['meta'].get('regularMarketTime'))
    except Exception: return None
with ThreadPoolExecutor(6) as ex: PX={s:c for s,c in zip(SY,ex.map(lambda s:chart(s+'.NS'),SY)) if c and c['p']}
if len(PX)<2000: sys.exit(f'Only {len(PX)} stocks came back, so nothing was written')
NF=chart('^NSEI');cal=sorted(set().union(*[list(PX[s]['p'])[-460:] for s in('RELIANCE','TCS','HDFCBANK','INFY')]));days=cal[-250:];early=cal[-450:-250]
last=days[-1];asof=dt.datetime.fromtimestamp(max(c['t'] for c in PX.values()),IST)
if '--force' not in sys.argv and last!=now.strftime('%Y%m%d'): print('No new session. Last was',last);sys.exit(3)
closed=asof.date()<now.date() or asof.time()>=dt.time(15,29)
wk={}
for d in sorted(PX['RELIANCE']['p']): wk[dt.datetime.strptime(d,'%Y%m%d').isocalendar()[:2]]=d
wk=sorted(wk.values())
DEL={}
for back in range(6):
    r=get(f"https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{(now.date()-dt.timedelta(back)).strftime('%d%m%Y')}.csv",1)
    if r and 'SYMBOL' in r.text[:50]:
        for x in csv.DictReader(io.StringIO(r.text)):
            x={k.strip():(v or '').strip() for k,v in x.items()}
            if x['SERIES'] in('EQ','BE','BZ') and x['DELIV_PER'] not in('-',''): DEL[x['SYMBOL']]=float(x['DELIV_PER'])
        break
SF={}
for x in api(f'corporates-corporateActions?index=equities&from_date={D(SHARES_AS_OF)}&to_date={D(now.date())}') or []:
    try: d=dt.datetime.strptime(x['exDate'].title(),'%d-%b-%Y').date()
    except Exception: continue
    if not SHARES_AS_OF<d<=now.date(): continue
    k=1;m=re.search(r'[Bb]onus\s+(\d+)\s*:\s*(\d+)',x['subject'])
    if m: k*=(int(m[1])+int(m[2]))/int(m[2])
    m=re.search(r'[Ff]rom R[se]\.?\s*([\d.]+).*?[Tt]o R[se]\.?\s*([\d.]+)',x['subject'])
    if m and float(m[2])>0: k*=float(m[1])/float(m[2])
    if k!=1: SF[x['symbol']]=SF.get(x['symbol'],1)*k
def rsi(a,n=14):
    if len(a)<n+2: return None
    G=L=0
    for i in range(1,len(a)):
        d=a[i]-a[i-1];u,w=max(d,0),max(-d,0)
        if i<=n: G+=u/n;L+=w/n
        else: G=(G*(n-1)+u)/n;L=(L*(n-1)+w)/n
    return 100 if L==0 else 100-100/(1+G/L)
K=['s','px','chg','hi','lo','offhi','r1m','r6m','r1y','r3y','r5y','rsi','v50','v200','tov','vr','del','sf','brk'];sh=[{} for _ in range(30)];T=[]
for s in SY:
    c=PX.get(s)
    if not c: T.append(dict(s=s));continue
    p=sorted(c['p'].items());x=[v[3] for _,v in p];px=r2(c['px'] or x[-1]);yr=p[-250:];o=dict(s=s,px=px,hi=max(v[1] for _,v in yr),lo=min(v[2] for _,v in yr))
    if len(x)>1: o['chg']=r2((px/x[-2]-1)*100)
    o['offhi']=r2((px/o['hi']-1)*100,1)
    for k,n in(('r1m',21),('r6m',125),('r1y',249),('r3y',742)):
        if len(x)>n: o[k]=r2((px/x[-1-n]-1)*100,1)
    if (now.date()-dt.datetime.strptime(p[0][0],'%Y%m%d').date()).days>1800: o['r5y']=r2((px/x[0]-1)*100,1)
    o['rsi']=r2(rsi(x[-250:]),1)
    for n in(50,200):
        if len(x)>=n: o[f'v{n}']=r2((px/(sum(x[-n:])/n)-1)*100,1)
    if len(x)>21: o['tov']=r2(sum(v[3]*v[4] for _,v in p[-21:-1])/20/CR,2)
    i=-1 if closed else -2;av=[v[4] for _,v in p[:i][-20:]]
    if len(av)==20 and sum(av)>0: o['vr']=r2(p[i][1][4]/(sum(av)/20),2)
    for (_,u),(d,v) in zip(p,p[1:]):   # a one-day jump this large is a split, bonus or demerger the source did not adjust
        if u[3]>0 and not .62<=v[3]/u[3]<=1.7: o['brk']=d
    o['del']=DEL.get(s);o['sf']=r2(SF[s],4) if s in SF else None;T.append(o)
    P=c['p'];row=[P.get(d) or 0 for d in days];f=next((i for i,v in enumerate(row) if v),0);ks=[d for d,_ in p]
    at=lambda d:(lambda i:x[i] if i>=0 else None)(bisect.bisect_right(ks,d)-1)
    w=[at(d) for d in wk];g=next((i for i,v in enumerate(w) if v),0);e=[at(d) for d in early] if f==0 else []
    sh[sum(ord(ch)*(i+1) for i,ch in enumerate(s))%30][s]=dict(f=f,d=row[f:],g=g,w=w[g:],e=[v for v in e if v])
with open(OUT+'prices.csv','w') as fh:
    w=csv.DictWriter(fh,K);w.writeheader();w.writerows(T)
for h in range(30): json.dump(sh[h],open(f'{OUT}p{h:02d}.json','w'),separators=(',',':'))
nk=sorted(NF['p']);nat=lambda d:NF['p'][nk[max(0,bisect.bisect_right(nk,d)-1)]][3]
I=[]
for y,n in(('^NSEI','Nifty 50'),('^BSESN','Sensex'),('^NSEBANK','Nifty Bank'),('^CNXIT','Nifty IT')):
    c=chart(y)
    if c: v=[z[3] for _,z in sorted(c['p'].items())];v[-1]=c['px'] or v[-1];I.append([n,r2(v[-1]),None if abs(v[-1]-v[-2])<.005 else r2((v[-1]/v[-2]-1)*100)]) # an unchanged index means the source has not updated yet
tov={o['s']:o.get('tov') or 0 for o in T}
def clean(x):
    t=re.sub(r'\s+',' ',html.unescape(x['attchmntText'] or '')).strip();t=re.sub(r'^.{3,90}? has (informed|submitted to) the Exchange\s*(about|regarding|that|of|,|a copy of)?\s*','',t,flags=re.I);m=re.search(r'titled\W+(.+)',t);t=(m[1] if m else t).strip(' \'".-');t=re.sub(r'^press release\W*','',t,flags=re.I);t=t[:1].upper()+t[1:]
    return x['desc'] if len(t)<12 or t.lower() in x['desc'].lower() else t if len(t)<150 else t[:150].rsplit(' ',1)[0]+'…'
A=api(f'corporate-announcements?index=equities&from_date={D(now.date()-dt.timedelta(3))}&to_date={D(now.date())}');A=A if isinstance(A,list) else [];feed=[];seen=set()
for x in sorted(A,key=lambda x:x['sort_date'],reverse=True):
    k=(x['symbol'],x['desc']);u=x['attchmntFile'] or ''
    if x['symbol'] in tov and tov[x['symbol']]>10 and k not in seen and u.startswith('https') and re.search('order|Acqui|Credit Rating|Merger|Press Release|commercial production|Buyback|Dividend|Fund',x['desc'],re.I) and not re.search('schedule of|newspaper|trading window',x['attchmntText'] or '',re.I) and len(feed)<30: seen.add(k);feed.append([x['sort_date'][:10],x['symbol'],x['desc'][:60],clean(x),u])
B={}
for i in range(7):
    d=now.date()-dt.timedelta(i)
    if d.weekday()>4: continue
    for t in('bulk_deals','block_deals'):
        z=api(f'historicalOR/bulk-block-short-deals?optionType={t}&from={D(d)}&to={D(d)}')
        for x in (z.get('data',[]) if isinstance(z,dict) else []):
            if x['BD_SYMBOL'] not in tov: continue
            q=float(x['BD_QTY_TRD']);p=float(x['BD_TP_WATP']);side='Buy' if x['BD_BUY_SELL'].upper().startswith('B') else 'Sell';n=re.sub(r'\s+',' ',x['BD_CLIENT_NAME']).title()[:60];iso=dt.datetime.strptime(x['BD_DT_DATE'].title(),'%d-%b-%Y').date().isoformat()
            B.setdefault((x['BD_SYMBOL'],iso,n[:18],side,int(q)),[x['BD_SYMBOL'],iso,n,'Bulk' if t[1]=='u' else 'Block',side,int(q),p,r2(q*p/CR,1)])
json.dump(dict(asOf=asof.strftime('%Y-%m-%dT%H:%M'),closed=closed,days=days,weeks=wk,indices=I,nifty=dict(day=[nat(d) for d in days],week=[nat(d) for d in wk]),feed=feed,deals=sorted(B.values(),key=lambda r:-r[7])[:30]),open(OUT+'market.json','w'),ensure_ascii=False)
print('ok',asof.strftime('%d %b %Y %H:%M'),'closed' if closed else 'market open',len(PX),'stocks',len(feed),'filings',len(B),'deals',I)
