import json,csv,collections,sys
sys.argv=['x'];src=open('/home/claude/work/financials/proc.py').read().split("stats=collections.Counter()")[0]
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(src)
# June 2025 worked out from the half-year against the June filing itself
n=0;off=[]
i=qi('30-Jun-2025')
for s,x in C.items():
    for b in 'CS':
        a=x.get((i,b));h=x.get((i+1,b))
        if a and h and a['q'] and h['q'] and h['y'] and h['q']['rev']!=h['y']['rev']:
            for k in('rev','own'):
                if h['y'].get(k) is None or h['q'].get(k) is None or a['q'].get(k) is None: continue
                v=h['y'][k]-h['q'][k];n+=1
                if abs(v-a['q'][k])>max(1e6,abs(a['q'][k])*.01): off.append((s,k,round(v/CR,1),round(a['q'][k]/CR,1)))
print('June 2025 worked out: compared',n,'differ by over 1%',len(off),off[:12])
D={}
for h in range(30): D.update(json.load(open(f'/home/claude/work/financials/web/xdata/financials/f{h:02d}.json')))
S={r['s']:r for r in csv.DictReader(open('/home/claude/app/web/data/stocks.csv'))};L=[]
QS=['Dec 2025','Mar 2026','Jun 2026','Sep 2026']
for s,d in D.items():
    q=d['q'];r=S.get(s)
    if not r or not r['own'] or any(l not in q['l'] for l in QS): continue
    g=lambda k:[q['r'].get(k,'').split(',')[q['l'].index(l)] if q['r'].get(k) else '' for l in QS]
    o=g('own');a=g('adj') if q['r'].get('adj') else o
    if '' in o or '' in a: continue
    o,a=sum(map(float,o)),sum(map(float,a));w=float(r['own']);z=float(r['adj'] or 0)
    if abs(o-w)>max(2,abs(o)*.03) or abs(a-z)>max(2,abs(a)*.03): L.append(dict(s=s,own_now=w,own_new=round(o,1),adj_now=z,adj_new=round(a,1)))
print('12-month profit differs from stocks.csv',len(L));json.dump(L,open('/home/claude/work/financials/profit_corrections.json','w'),indent=0)
for x in sorted(L,key=lambda x:-abs(x['adj_new']-x['adj_now']))[:45]: print(*x.values())
