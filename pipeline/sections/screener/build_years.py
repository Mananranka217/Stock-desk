"""Builds xdata/screener/years.json: filed figures by year for the screener. Rs crore. null means not filed.
Statements come from the app's own company shards, which build.py made from the NSE caches, so the profit without one-offs,
wrong-unit years and rounding are the same as on every company page. Four things the shards lack (material cost, long-term borrowings,
plant and equipment, money raised by issuing shares) are read here from the raw filings.
Run: python3 build_years.py"""
import json,glob,os
N='/home/claude/nse/';W='/home/claude/work/screener/web/'
CR=1e7;cr=lambda v:None if v is None else (round(v/CR,1) if abs(v)<1e9 else round(v/CR))
C={}
for f in sorted(glob.glob(W+'data/c[0-9][0-9].json')): C.update(json.load(open(f)))
X={s:{} for s in C};RW={};NOD=[]
def raw(s,y,f):
    # unrounded figures for the nine Piotroski tests, so that rounding to whole crores cannot flip a close test
    F,I=f.get('FourD') or {},f.get('OneI') or {};p=lambda *k:next((F[x] for x in k if F.get(x)),0.0 if any(x in F for x in k) else None);i=lambda *k:next((I[x] for x in k if I.get(x) is not None),None)
    n_=p('ProfitLossForPeriod','ProfitLossForPeriodFromContinuingOperations') or 0;o=p('ProfitOrLossAttributableToOwnersOfParent') or n_;e=p('ExceptionalItemsBeforeTax') or 0;r=o/n_ if n_ and 0<o/n_<=1.2 else 1
    k=[F.get(x) for x in('CostOfMaterialsConsumed','PurchasesOfStockInTrade','ChangesInInventoriesOfFinishedGoodsWorkInProgressAndStockInTrade')]
    b=p('ProfitBeforeExceptionalItemsAndTax');b=b if b is not None else None if p('ProfitBeforeTax') is None else p('ProfitBeforeTax')-e
    RW.setdefault(s,{})[y]=dict(adj=o-.75*e*r if 'ProfitLossForPeriod' in F or 'ProfitLossForPeriodFromContinuingOperations' in F else None,rev=p('RevenueFromOperations','Income'),cfo=F.get('CashFlowsFromUsedInOperatingActivities'),iss=next((F[x] for x in('ProceedsFromIssuingSharesClassifiedAsFinancingActivities','ProceedsFromIssuingShares') if F.get(x) is not None),None),
        cogs=sum(x or 0 for x in k),op=None if b is None else b+(p('FinanceCosts') or 0)+(p('DepreciationDepletionAndAmortisationExpense') or 0)-(p('OtherIncome') or 0),tot=i('Assets') or i('EquityAndLiabilities'),ltd=i('BorrowingsNoncurrent','LongTermBorrowings'),ca=i('CurrentAssets'),cl=i('CurrentLiabilities'))
def nine(s,c):
    R=RW.get(s,{})
    if any(y not in R or y not in c['a'] or y not in c['b'] for y in('FY24','FY25','FY26')) or 'FY26' not in c['c'] : return []
    a,b,d=(R[y] for y in('FY24','FY25','FY26'))
    if not all(x['tot'] and x['tot']>0 for x in(a,b,d)): return []
    q=lambda x,y,m=1:None if x is None or not y or y<0 else float(f'{x/y*m:.6g}');made=bool(b['cogs'] and d['cogs']);gm=lambda x:q(x['rev']-x['cogs'],x['rev'],100) if made and x['rev'] is not None else q(x['op'],x['rev'],100);cv=lambda v:None if v is None else round(v/CR,4)
    return [q(b['adj'],a['tot'],100),q(d['adj'],b['tot'],100),q(b['ltd'],(b['tot']+a['tot'])/2,100),q(d['ltd'],(d['tot']+b['tot'])/2,100),q(b['ca'],b['cl']),q(d['ca'],d['cl']),gm(b),gm(d),q(b['rev'],a['tot']),q(d['rev'],b['tot']),cv(d['adj']),cv(d['cfo']),cv(d['iss']),int(made)]
def extra(s,y,f):
    F=f.get('FourD') or {};I=f.get('OneI') or {};x=X[s].setdefault(y,{})
    k=('CostOfMaterialsConsumed','PurchasesOfStockInTrade','ChangesInInventoriesOfFinishedGoodsWorkInProgressAndStockInTrade')
    if any(t in F for t in k): x['cogs']=cr(sum(F.get(t) or 0 for t in k))
    for t in('ProceedsFromIssuingSharesClassifiedAsFinancingActivities','ProceedsFromIssuingShares'):
        if F.get(t) is not None: x['iss']=cr(F[t])
        elif (f.get('OneD') or {}).get(t) is not None and not F.get('CashFlowsFromUsedInOperatingActivities'): x['iss']=cr(f['OneD'][t])
    if (I.get('Assets') or I.get('EquityAndLiabilities')):
        for a,ks in(('ltd',('BorrowingsNoncurrent','LongTermBorrowings')),('std',('BorrowingsCurrent','ShortTermBorrowings')),('ppe',('PropertyPlantAndEquipment','PropertyPlantAndEquipmentAndIntangibleAssets'))):
            v=next((I[t] for t in ks if I.get(t) is not None),None)
            if v is not None: x[a]=cr(v)
        x['hasdebt']=any(I.get(t) is not None for t in('BorrowingsNoncurrent','BorrowingsCurrent','LongTermBorrowings','ShortTermBorrowings','Borrowings','DebtSecurities','SubordinatedLiabilities','Deposits'))
for l in open(N+'hist.jsonl'):
    d=json.loads(l)
    if 'err' in d or d['s'] not in C or d['q'][-2:] not in('23','24') or len(d['f'].get('FourD') or {})<8: continue
    extra(d['s'],'FY'+d['q'][-2:],d['f']);raw(d['s'],'FY'+d['q'][-2:],d['f'])
for l in open(N+'filings.jsonl'):
    d=json.loads(l)
    if 'err' in d or d['s'] not in C or d['b']=='NPA': continue
    if d['q'].startswith('31-Mar'): extra(d['s'],'FY'+d['q'][-2:],d['f']);raw(d['s'],'FY'+d['q'][-2:],d['f'])
    elif d['q']=='30-Sep-2026': extra(d['s'],'Sep 26',d['f'])
Y10=[f'FY{y}' for y in range(17,27)];Y5=Y10[-5:];Y4=Y10[-4:];Q=['Sep 2025','Dec 2025','Mar 2026','Jun 2026','Sep 2026']
F10=['rev','adj','op'];F5=['own','ebit','cfo','fcf','int'];F4=['eq','mi','debt','lease','cash','tot','ca','cl','rec','stk','cogs','ltd','iss'];FQ=['qrev','qadj','qop'];FL=['lca','lcl','lppe','lstd','ltot','lmi','tdep','tint','tebit','lq']
def trim(a):
    while a and a[-1] is None: a.pop()
    return a
n=lambda v:None if v is None else int(v) if v==int(v) else round(v,1)
D={};cov={}
for s,c in C.items():
    a,b,cf=c['a'],c['b'],c['c'];fin=c.get('type') in('BANKING','NBFC_INDAS','LI','GI');T=c.get('ttm') or {}
    if c.get('type') in('LI','GI'): b={} # insurers' balance sheets are filed in another layout, so nothing is read from them
    def val(k,y):
        A,B,G,E=a.get(y),b.get(y),cf.get(y),X[s].get(y,{})
        if k in('rev','adj','own'): return A and A.get(k)
        if k=='op': return None if fin or not A else A.get('op')
        if k=='int': return None if fin or not A else A.get('int')
        if k=='ebit': return None if fin or not A or A.get('pbt') is None else A['pbt']-(A.get('exc') or 0)+(A.get('int') or 0)
        if k in('cfo','fcf'): return None if fin or not G else G.get(k)
        if k=='iss': return E.get('iss') if G else None
        if k=='cogs': return None if fin or not A else E.get('cogs')
        if k=='lease':
            if fin or not B: return None
            p=4*((G or {}).get('lease') or 0);return round(min(p,B.get('ofl') or p),1)
        if k=='ltd': return E.get('ltd') if B and not fin else None
        if k in('ca','cl','rec','stk','mi') and fin: return None
        if k=='debt' and B and not B.get('debt') and E.get('hasdebt') is False: NOD.append((s,y));return None # no borrowings line was filed, so not zero
        return B and B.get(k)
    r=[[n(val(k,y)) for y in Y10] for k in F10]+[[n(val(k,y)) for y in Y5] for k in F5]+[[n(val(k,y)) for y in Y4] for k in F4]
    r+=[[n((c['q'].get(q) or {}).get(k)) if not(k=='op' and fin) else None for q in Q] for k in('rev','adj','op')]
    lk='Sep 26' if 'Sep 26' in b else max(b) if b else None;L=b.get(lk) or {};E=X[s].get(lk,{})
    te=None if fin or T.get('op') is None else T['op']-(T.get('dep') or 0)
    r+=[[None,None,None,None,n(L.get('tot')),None,None,None,None,lk] if fin else [n(L.get('ca')),n(L.get('cl')),n(E.get('ppe')),n(E.get('std')),n(L.get('tot')),n(L.get('mi')),n(T.get('dep')),n(T.get('int')),n(te),lk]]
    r+=[[] if fin else nine(s,c)]
    r=[x if i==len(r)-1 else trim(x) for i,x in enumerate(r)]
    if any(r): D[s]=r
    for k,x in zip(F10+F5+F4+FQ,r): 
        if x and len(x)==(10 if k in F10 else 5 if k in F5+FQ else 4) and x[-1] is not None: cov[k]=cov.get(k,0)+1
out=dict(v=1,built='2026-12-24',y10=Y10,y5=Y5,y4=Y4,q=Q,f10=F10,f5=F5,f4=F4,fq=FQ,fl=FL,d=D)
os.makedirs(W+'xdata/screener',exist_ok=True);p=W+'xdata/screener/years.json'
json.dump(out,open(p,'w'),separators=(',',':'));print('no debt line',len(NOD),NOD[-5:]);print(os.path.getsize(p),len(D),cov)
