"""Works out which filings the backtest needs: for every company and period, the FIRST filing made (not a later correction),
consolidated where the company filed one, else standalone."""
import json,collections,datetime as dt,os
RAW=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../raw'))
P=lambda s:dt.datetime.strptime(s,'%d-%b-%Y %H:%M:%S')
E=lambda s:dt.datetime.strptime(s,'%d-%b-%Y').date()
def first():
    """{(symbol, period end, 'A' or 'Q', basis): (filed, url, bank flag)} using the earliest filing"""
    o={}
    for x in json.load(open(RAW+'/index.json')):
        if not (x['xbrl'] or '').endswith('.xml') or not x['broadCastDate']: continue
        k=(x['symbol'],E(x['toDate']).isoformat(),x['period'][0],'C' if x['consolidated']=='Consolidated' else 'S');v=(P(x['broadCastDate']).isoformat(),x['xbrl'],x['bank'])
        n=(E(x['toDate'])-E(x['fromDate'])).days
        if k[2]=='A' and not 350<n<380: continue
        if k[2]=='Q' and not 80<n<100: continue
        if k not in o or v<o[k]: o[k]=v
    return o
NSE='/home/claude/nse/'
def cached():
    """Yearly filings already in the app's own cache: {(symbol, 'FYyy')}"""
    o=set()
    for l in open(NSE+'hist.jsonl'):
        d=json.loads(l)
        if 'err' not in d and len(d['f'].get('FourD',{}))>8: o.add((d['s'],E(d['q']).isoformat()))
    return o
def base():
    """Whether the cache holds consolidated or standalone results for each company"""
    o={}
    for l in open(NSE+'filings.jsonl'):
        d=json.loads(l)
        if d['b']!='NPA': o.setdefault(d['s'],d['b'][0])
    return o
IQ=['31-Mar-2025','30-Jun-2025','30-Sep-2025','31-Dec-2025','31-Mar-2026','30-Jun-2026','30-Sep-2026']
def integrated():
    """First filing for each quarter since March 2025, and whether the app's cache already holds that same file"""
    out=[];B=base()
    for q in IQ:
        p=(RAW+'/' if q=='30-Jun-2025' else NSE)+f'L_{q}.json';g={};L=json.load(open(p))['data']
        for x in sorted(L,key=lambda x:P(x['creation_Date'])): g.setdefault(x['symbol'],{}).setdefault(x['consolidated'][0],[]).append(x)
        for s,m in g.items():
            b='C' if 'C' in m and not('S' in m and (P(m['C'][0]['creation_Date'])-P(m['S'][0]['creation_Date'])).days>45) else 'S' if 'S' in m else 'C'
            f=m[b][0];same=q!='30-Jun-2025' and len(m[b])==1 and B.get(s)==b
            out.append(dict(s=s,e=E(q).isoformat(),p='I',b=b,filed=P(f['creation_Date']).isoformat(),bank=('B' if 'BANKING' in f['xbrl'] else 'N'),u=f['xbrl'],cached=same))
    return out
def jobs(everything=False):
    F=first();best={};H=cached();B=base();count=collections.Counter()
    for x in json.load(open(RAW+'/index.json')):
        if (x['xbrl'] or '').endswith('.xml') and x['period']=='Annual': count[x['symbol'],E(x['toDate']).isoformat(),'C' if x['consolidated']=='Consolidated' else 'S']+=1
    for (s,e,p,b),v in F.items(): best.setdefault((s,e,p),{})[b]=v
    traded=json.load(open(RAW+'/traded.json')) if os.path.exists(RAW+'/traded.json') else None
    out=[]
    for (s,e,p),m in best.items():
        if e<'2017-03-31' or e>'2025-03-31': continue
        if p=='Q' and e[5:7]=='03': continue          # the yearly filing also holds the January to March quarter
        # when both exist, take consolidated unless it came more than 45 days after the standalone filing
        b='C' if 'C' in m and not('S' in m and (dt.datetime.fromisoformat(m['C'][0])-dt.datetime.fromisoformat(m['S'][0])).days>45) else 'S' if 'S' in m else 'C'
        if traded is not None and s not in traded: continue
        same=p=='A' and (s,e) in H and B.get(s)==b and count[s,e,b]==1
        out.append(dict(s=s,e=e,p=p,b=b,cached=same,filed=m[b][0],bank=m[b][2],u=m[b][1]))
    out+=[j for j in integrated() if traded is None or j['s'] in traded]
    out.sort(key=lambda j:({'A':0,'I':1,'Q':2}[j['p']],j['e']))
    return out if everything else [j for j in out if not j['cached']]
if __name__=='__main__':
    J=jobs();c=collections.Counter((j['p'],j['e']) for j in J);print(len(J));[print(k,v) for k,v in sorted(c.items())]
