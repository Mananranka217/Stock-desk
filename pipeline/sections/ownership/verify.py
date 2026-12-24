import json,glob,random,re
from names import *
from fetch import shp,Q
I={};D={}
for f in glob.glob('web/xdata/ownership/i[0-9]*.json'): I.update(json.load(open(f)))
for f in glob.glob('web/xdata/ownership/h*.json'): D.update(json.load(open(f)))
random.seed(5)
X=[v['n'] for k,v in I.items() if v['g'] in 'UFPBXDG' and not re.search('LIMITED|LLP',key(v['n']))];print(len(X),random.sample(X,60))
for k in('sbimutualfund','kotakmutualfund','governmentofsingapore','lic'): print(k,I[k]['a'],[(s,g,w[:3]) for s,g,w in I[k]['h'][:5]])
own={}
for l in open('/home/claude/nse/own.jsonl'):
    y=json.loads(l)
    if 'err' not in y: own[y['s'],y['q']]=y
R=[json.loads(l) for l in open('raw/shpx.jsonl')];ok=bad=0;B=[];lst={}
for q in Q:
    for y in json.load(open(f'raw/shp_{q}.json')):
        if y['date']==q: lst.setdefault((y['symbol'],q),set()).add(float(y['pr_and_prgrp'] or -1))
for x in R:
    s,q=x['k'];i=Q.index(q);v=D[s]['v'][i] if i<len(D[s]['v']) else None
    if not v: continue
    if min(abs(a-v[0]) for a in lst[s,q])<.02: ok+=1
    else: bad+=1;B.append((s,q,v[0],lst[s,q]))
print('promoter share: my parse vs NSE list. agree',ok,'differ',bad,B[:12])
syms=list(dict.fromkeys(x['k'][0] for x in R))
pick=[s for s in 'HDFCBANK SBIN LICI ETERNAL BAJFINANCE TCS BHARTIARTL ITC VEDL ADANIPOWER JSWSTEEL HYUNDAI INDIGO ONGC NTPC TATASTEEL DMART HAL'.split() if s in syms][:15];print(len(syms),pick)
n=m=0
for s in pick:
    for i,q in enumerate(Q[:5]):
        y=own.get((s,q));v=D[s]['v'][i] if i<len(D[s]['v']) else None
        if not y or not v or len(v)<9: continue
        f=100/y['tot'];a=[(y[k] or 0)*f for k in('prom','fii','mf','dii')]+[int(float(y['n']))];b=[v[0],v[1],v[2],v[2]+v[3]+v[4],v[7]];n+=1
        if any(abs(p-r)>.03 for p,r in zip(a,b)): m+=1;print('DIFF',s,q,a,b)
    print(s,D[s]['v'][0],[h[0][:30]+f' {h[2][0]}' for h in D[s]['h'] if h[1]!='P'][:4])
print('15 companies, quarters compared with the separate parse',n,'differ',m)
for f in ('raw/rel.xml','/home/claude/nse/shp_x.xml'):
    t=open(f,errors='ignore').read();x=shp(t);print(f,re.findall(r':(?:Symbol|DateOfReport) [^>]*>([^<]*)',t)[:2],{k:x['c'].get(k) for k in('ShareholdingOfPromoterAndPromoterGroup','MutualFundsOrUTI','MutualFundsOrUti','InstitutionsForeign','InsuranceCompanies')},x['n'])
