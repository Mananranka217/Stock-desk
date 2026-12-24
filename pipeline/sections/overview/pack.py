"""Writes xdata/overview from raw/ev.json and raw/val.json, plus the middle daily move of each sector."""
import json,csv,statistics as st,collections,os,glob
R='/home/claude/work/overview/raw/';W='/home/claude/work/overview/web/';X=W+'xdata/overview/'
h=lambda s:f'{sum(ord(c)*(i+1) for i,c in enumerate(s))%30:02d}'
j=json.load(open(R+'ev.json'));v=json.load(open(R+'val.json')) if os.path.exists(R+'val.json') else dict(v={},g={})
E=collections.defaultdict(dict);V=collections.defaultdict(dict)
for s,rows in j['ev'].items():
    o=[]
    for d,t,k,x,f in rows:
        r=[d,t,k,x,f]
        if k=='results': r+=(v['g'].get(s,{}).get(x) or [None,None])
        o.append(r)
    E[h(s)][s]=dict(e=o,d=j['deals'].get(s,[]))
for s,x in v['v'].items(): V[h(s)][s]=x
w=lambda n,d:json.dump(d,open(X+n,'w'),ensure_ascii=False,separators=(',',':'))
for i in range(30): k=f'{i:02d}';w(f'e{k}.json',E[k]);w(f'v{k}.json',V[k])
ST=list(csv.DictReader(open(W+'data/stocks.csv')));P0={r['s']:float(r['px'] or 0) for r in csv.DictReader(open(W+'data/prices.csv'))};S={r['s']:r['sec'] for r in ST};MC={r['s']:float(r['sh'] or 0)*P0.get(r['s'],0) for r in ST};BIG=set(sorted(MC,key=lambda s:-MC[s])[:250]);T={r['s']:float(r['tov'] or 0) for r in csv.DictReader(open(W+'data/prices.csv'))}
M=json.load(open(W+'data/market.json'));n=len(M['days']);B=collections.defaultdict(lambda:[[] for _ in range(n)])
for f in glob.glob(W+'data/p??.json'):
    for s,p in json.load(open(f)).items():
        if T.get(s,0)<1 or S.get(s) in(None,'Unclassified'): continue
        c=[None]*p['f']+[r[3] if r else None for r in p['d']]
        for i in range(1,min(n,len(c))):
            if c[i] and c[i-1]: B[S[s]+('|big' if s in BIG else '')][i].append((c[i]/c[i-1]-1)*100)
sec={k:[round(st.median(x),2) if len(x)>=6 else None for x in a] for k,a in B.items() if sum(len(x)>=6 for x in a)>n*.9}
w('sector.json',{'from':'2025-12-15','to':'2026-12-24','at':1554,'short':'2026-10-10','big':250,'n':len(j['ev']),'days':M['days'],'sec':sec})
print('sectors',len(sec),'dropped',[k for k in B if k not in sec]);print('MB',round(sum(os.path.getsize(f) for f in glob.glob(X+'*'))/1e6,2),'largest shard',max(os.path.getsize(f) for f in glob.glob(X+'*')))
