"""Checks FY26 sales, profit and debt used in Year by year against the raw parsed filings."""
import json,glob
W='/home/claude/work/compare/web/data/';C={}
for f in glob.glob(W+'c[0-9]*.json'): C.update(json.load(open(f)))
S='HDFCBANK SBILIFE ICICIGI TCS TATASTEEL IDEA 20MICRONS BAJFINANCE ETERNAL ITC TMPV RELIANCE'.split();R={}
for l in open('/home/claude/nse/filings.jsonl'):
    if not any(f'"{s}"' in l[:200] for s in S): continue
    d=json.loads(l)
    if d.get('s') in S and d.get('q')=='31-Mar-2026' and d.get('b')!='NPA' and 'f' in d: R[d['s']]=d
n=b=0
for s in S:
    if s not in R: print(s,'no raw FY26 filing');continue
    f=R[s]['f'];F=f.get('FourD') or {};I=f.get('OneI') or {};a=C[s]['a'].get('FY26',{});z=C[s]['b'].get('FY26',{})
    rev=next((F[k] for k in(*(('RevenueFromOperations',) if R[s]['t']=='NBFC_INDAS' else ()),'InterestEarned','RevenueFromOperations','NetPremiumIncome','PremiumEarned') if F.get(k)),None);np=next((F[k] for k in('ProfitLossAfterTaxesMinorityInterestAndShareOfProfitLossOfAssociates','ProfitLossForPeriod','ProfitLossAfterTaxAndExtraordinaryItems','ProfitLossAfterTax') if F.get(k)),None)
    debt=(I.get('BorrowingsNoncurrent') or 0)+(I.get('BorrowingsCurrent') or 0)
    for k,x,y in(('sales',rev,a.get('rev')),('profit',np,a.get('np')))+((('debt',debt,z.get('debt')),) if R[s]['t']=='INDAS' else ()):
        ok=x is not None and y is not None and abs(x/1e7-y)<=max(1,abs(y)*.001);n+=ok;b+=not ok
        if not ok: print('DIFF',s,k,x,y)
print('same',n,'different',b)
