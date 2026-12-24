"""Downloads the call transcripts listed on NSE for the largest companies. PDFs stay in pdf/."""
from fetch import *
import collections
def cands():
    T=collections.defaultdict(dict)
    for f in('/home/claude/nse/ANN.json','/home/claude/nse/a2.json'):
        for x in json.load(open(f)):
            t=(x.get('attchmntText') or '')+' '+(x.get('attchmntFile') or '')
            if re.search('transcript',t,re.I) and x['sort_date']>='2026-07-01' and str(x['attchmntFile']).endswith('.pdf') and not re.search(r'annual general|\bAGM|general meeting|extra.?ordinary|postal ballot',t,re.I) and x['desc']!='Shareholders meeting':
                T[x['symbol']][x['attchmntFile']]=x['sort_date'][:10]
    return T
if __name__=='__main__':
    a,b=int(sys.argv[1]),int(sys.argv[2]);T=cands();J=[(s,d,u) for s in order()[a:b] for u,d in sorted(T.get(s,{}).items(),key=lambda x:x[1])[-3:]]
    print(len(J),'pdfs',flush=True)
    def one(j):
        s,d,u=j;f=f"pdf/{s.replace('&','_')}__{d}__{re.sub(r'[^A-Za-z0-9_.-]','',u.split('/')[-1])[-60:]}"
        if os.path.exists(f): return 1
        r=get(u,180)
        if r is None or r.content[:4]!=b'%PDF': return 0
        open(f,'wb').write(r.content);json.dump([s,d,u],open(f+'.json','w'));return 1
    with ThreadPoolExecutor(3) as ex: print('got',sum(ex.map(one,J)),'of',len(J),flush=True)
