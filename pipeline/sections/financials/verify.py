"""Second, separate reading of the raw XBRL (ElementTree, contexts chosen by their dates, not by name) against the published shards."""
import json,gzip,os,random,collections,xml.etree.ElementTree as E,datetime as dt
W='/home/claude/work/financials/';D={}
for h in range(30): D.update(json.load(open(W+f'web/xdata/financials/f{h:02d}.json')))
J=json.load(open(W+'raw/jobs.json'));F={}
for s,q,b,u in J: F[(s,q,b)]=W+'raw/x/'+u.rsplit('/',1)[1]+'.gz'
def raw(p,q):
    r=E.fromstring(gzip.open(p).read());X='{http://www.xbrl.org/2003/instance}';end=dt.datetime.strptime(q,'%d-%b-%Y').date();ctx={}
    for c in r.iter(X+'context'):
        if any('Member' in e.tag for e in c.iter()): continue
        g=lambda t:next((e.text.strip() for e in c.iter(X+t)),None)
        a,z,i=g('startDate'),g('endDate'),g('instant')
        if i: ctx[c.get('id')]=('I',i==str(end))
        elif z==str(end): n=(end-dt.date.fromisoformat(a)).days;ctx[c.get('id')]=('Q' if n<100 else 'Y' if n>350 else 'H',True)
    o=collections.defaultdict(dict)
    for e in r:
        c=ctx.get(e.get('contextRef'))
        if c and c[1] and e.text:
            try: o[c[0]].setdefault(e.tag.split('}')[1],[]).append(float(e.text))
            except ValueError: pass
    return o
TAG=dict(rev=['RevenueFromOperations','InterestEarned','NetPremiumIncome','PremiumEarned'],own=['ProfitOrLossAttributableToOwnersOfParent','ProfitLossAfterTaxesMinorityInterestAndShareOfProfitLossOfAssociates','ProfitLossForPeriod','ProfitLossForThePeriod','ProfitLossAfterTaxAndExtraordinaryItems','ProfitLossAfterTax'],tot=['Assets','ApplicationOfFunds'],cfo=['CashFlowsFromUsedInOperatingActivities'])
def pick(o,k):
    for t in TAG[k] if not(k=='rev' and 'InterestExpended' in o) else ['InterestEarned']:
        if o.get(t) and o[t][0]: return o[t][0]/1e7
def val(d,t,k,l):
    x=d.get(t);
    if not x or l not in x['l']: return None,''
    i=x['l'].index(l);r=x['r'].get(k)
    if k=='own' and not r: r=x['r'].get('np')
    v=r.split(',')[i] if r else '';return (float(v) if v else None),(x.get('f') or ['']*99)[i]
def same(a,b): return abs(a-b)<=max(.06,abs(b)*.006)
def test(names,label):
    st=collections.Counter();bad=[]
    for s in names:
        d=D[s]
        for q in('31-Mar-2024','31-Mar-2023','31-Mar-2022','31-Dec-2024','30-Sep-2023'):
            p=F.get((s,q,d['b']))
            if not p or not os.path.exists(p): continue
            o=raw(p,q);y=q[3:6]=='Mar';l='FY'+q[-2:] if y else q[3:6]+' '+q[-4:]
            for k,t,src in ([('rev','y','Y'),('own','y','Y'),('tot','bs','I'),('cfo','cf','Y'),('rev','q','Q')] if y else [('rev','q','Q'),('own','q','Q')]):
                a,f=val(d,t,k,l if t!='q' or not y else 'Mar '+q[-4:]);b=pick(o.get(src,{}),k)
                if b is None or(t=='bs' and 'e' in f): continue
                st['checked']+=1
                if a is None: st['left out or gap']+=1;bad.append((s,l,t,k,'blank',round(b,1),f));continue
                if not same(a,b):
                    if set(f)&set('uod'): st['changed on purpose']+=1
                    else: st['WRONG']+=1
                    bad.append((s,l,t,k,a,round(b,1),f))
    print(label,len(names),dict(st));return bad
if __name__=='__main__':
    N='HDFCBANK SBIN KARURVYSYA BAJFINANCE CHOLAFIN MUTHOOTFIN ANGELONE PAYTM IDEA SUZLON HYUNDAI SWIGGY ITC RAYMOND ABFRL TRENT TATASTEEL RELIANCE TCS SRF ADANIENT WAAREEENER BAJAJHLDNG DLF INDIGO JSWSTEEL SUNPHARMA NTPC KOVAI BASF NAVNETEDUL METROBRAND GPIL VSTTILLERS'.split()
    for x in test([s for s in N if s in D],'named'): print('  ',x)
    # insurers and the latest year: parsed filings, own tag choice
    st=collections.Counter()
    for l in open('/home/claude/nse/filings.jsonl'):
        r=json.loads(l)
        if 'err' in r or r['b']=='NPA' or r['q'] not in('31-Mar-2026','30-Sep-2026') or not(r['s'] in N or r['t'] in('LI','GI')): continue
        d=D[r['s']];y=r['q'][3]=='M'
        for k,t,c in ([('rev','y','FourD'),('own','y','FourD'),('tot','bs','OneI'),('cfo','cf','FourD')] if y else [('rev','q','OneD'),('own','q','OneD')]):
            b=pick({a:[v] for a,v in r['f'].get(c,{}).items()},k);a,f=val(d,t,k,'FY26' if y else 'Sep 2026')
            if b is None: continue
            st['checked']+=1
            if a is None or not same(a,b): st['purpose' if set(f)&set('uodp') else 'WRONG']+=1;print('  latest',r['s'],k,a,round(b,1),f)
    print('latest year and quarter',dict(st))
    random.seed(7);b=test(random.sample(sorted(D),300),'random');[print('  ',x) for x in b[:40]]
