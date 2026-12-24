"""Checks ready-made screens against separate Python sums. Figures come from the raw caches on disk and stocks.csv/prices.csv, not from years.json. Makes no NSE requests."""
import json,csv,math,statistics as st,threading,functools,http.server,glob
from playwright.sync_api import sync_playwright
W='/home/claude/work/screener/web/';N='/home/claude/nse/'
num=lambda v:None if v=='' else float(v)
TX={'s','n','alt','sec','ind','jump'}
S={r['s']:{k:(v if k in TX else num(v)) for k,v in r.items()} for r in csv.DictReader(open(W+'data/stocks.csv'))}
for r in csv.DictReader(open(W+'data/prices.csv')):
    if r['s'] in S: S[r['s']].update({k:num(v) for k,v in r.items() if k!='s'})
raw={}
def keep(s,y,f):
    F,I=f.get('FourD') or {},f.get('OneI') or {};t={k:v/1e7 for k,v in F.items() if isinstance(v,(int,float))};t.update({'#'+k:v/1e7 for k,v in I.items() if isinstance(v,(int,float))});raw.setdefault(s,{})[y]=t
for l in open(N+'hist.jsonl'):
    d=json.loads(l)
    if 'err' not in d and d['q']=='31-Mar-2024' and len(d['f'].get('FourD') or {})>=8: keep(d['s'],'24',d['f'])
for l in open(N+'filings.jsonl'):
    d=json.loads(l)
    if 'err' in d or d['b']=='NPA': continue
    if d['q'] in('31-Mar-2025','31-Mar-2026'): keep(d['s'],d['q'][-2:],d['f'])
    elif d['q']=='30-Sep-2026' and ((d['f'].get('OneI') or {}).get('Assets')or(d['f'].get('OneI') or {}).get('EquityAndLiabilities')): keep(d['s'],'S',d['f'])
sh={}
for f in glob.glob(W+'data/c[0-9][0-9].json'): sh.update(json.load(open(f)))
for s,o in S.items():
    o['sh']=o['sh'] and o['sh']*(o.get('sf') or 1);o['mc']=o['sh']*o['px'] if o['sh'] and o.get('px') else None
    o['pe']=o['mc']/o['adj'] if o['mc'] and (o['adj'] or 0)>0 else None;o['thin']=not((o.get('tov') or 0)>=1)
g=lambda d,*k:next((d[x] for x in k if d.get(x)),0.0)
def adj(d):
    np_=g(d,'ProfitLossForPeriod','ProfitLossForPeriodFromContinuingOperations');own=g(d,'ProfitOrLossAttributableToOwnersOfParent') or np_
    r=own/np_ if np_ and 0<own/np_<=1.2 else 1
    return own-.75*g(d,'ExceptionalItemsBeforeTax')*r
PT={};PV={}
def pio(s):
    o=S[s];R=raw.get(s,{})
    if o['fin'] or not all(y in R for y in('24','25','26')) or not all(y in sh[s][k] for y in('FY24','FY25','FY26') for k in 'ab') or 'FY26' not in sh[s]['c']: return None
    a,b,c=R['24'],R['25'],R['26'];A=lambda d:d.get('#Assets') or d.get('#EquityAndLiabilities')
    L=lambda d:d.get('#BorrowingsNoncurrent',d.get('#LongTermBorrowings'))
    try:
        rev=lambda d:g(d,'RevenueFromOperations','Income');r1,r0=adj(c)/A(b),adj(b)/A(a);cfo=c['CashFlowsFromUsedInOperatingActivities']
        l1,l0=L(c)/((A(c)+A(b))/2),L(b)/((A(b)+A(a))/2);cr=lambda d:d['#CurrentAssets']/d['#CurrentLiabilities']
        cg=lambda d:sum(d.get(k,0) for k in('CostOfMaterialsConsumed','PurchasesOfStockInTrade','ChangesInInventoriesOfFinishedGoodsWorkInProgressAndStockInTrade'))
        op=lambda d:(d['ProfitBeforeExceptionalItemsAndTax'] or d['ProfitBeforeTax']-d['ExceptionalItemsBeforeTax'])+d['FinanceCosts']+d['DepreciationDepletionAndAmortisationExpense']-d['OtherIncome']
        gm=(lambda d:1-cg(d)/rev(d)) if cg(c) and cg(b) else (lambda d:op(d)/rev(d))
        iss=c.get('ProceedsFromIssuingSharesClassifiedAsFinancingActivities',c.get('ProceedsFromIssuingShares'))
        PT[s]=[r1>0,cfo>0,r1>r0,cfo>adj(c),l1<l0 or l1==l0==0,cr(c)>cr(b),iss<=0,gm(c)>gm(b),rev(c)/A(b)>rev(b)/A(a)];PV[s]=dict(r=(r0,r1),l=(l0,l1),cr=(cr(b),cr(c)),iss=iss,gm=(gm(b),gm(c)),t=(rev(b)/A(a),rev(c)/A(b)),cfo=cfo,adj=adj(c));return sum(PT[s])
    except (KeyError,ZeroDivisionError,TypeError): return None
def med(o,k):
    a=[x[k] for x in S.values() if x['ind']==o['ind'] and x.get(k) is not None]
    if len(a)<8: a=[x[k] for x in S.values() if x['sec']==o['sec'] and x.get(k) is not None]
    return st.median(a) if len(a)>=5 else None
L=[(s,o) for s,o in S.items() if not o['thin']];X={}
ge=lambda v,x:v is not None and v>=x;le=lambda v,x:v is not None and v<=x
X['Quality at a fair price']={s for s,o in L if ge(o['roce'],20) and le(o['de'],.5) and le(o['pe'],25) and ge(o['mc'],1000)}
P={s:pio(s) for s in S};X['Piotroski score of 8 or 9']={s for s,o in L if ge(P[s],8) and ge(o['mc'],500)}
def loss0(s): a=sh[s]['a'];return all(f'FY{y}' in a and a[f'FY{y}'].get('adj') is not None and a[f'FY{y}']['adj']>=0 for y in range(22,27))
X['Below the Graham number']={s for s,o in L if ge(o['mc'],500) and (o['adj'] or 0)>0 and (o['eq'] or 0)>0 and o['px']<math.sqrt(22.5*o['adj']/o['sh']*o['eq']/o['sh']) and le(o['de'],1) and loss0(s)}
M=[]
for s,o in S.items():
    T=sh[s].get('ttm') or {};b=sh[s]['b'];k='S' if 'Sep 26' in b else max(b)[2:] if b else None;d=raw.get(s,{}).get(k)
    if o['fin'] or o['sec']=='Power' or o['ind'].startswith('Utilities') or not ge(o['mc'],500) or not d or T.get('op') is None or o['eq'] is None: continue
    ppe=d.get('#PropertyPlantAndEquipment',d.get('#PropertyPlantAndEquipmentAndIntangibleAssets'));std=d.get('#BorrowingsCurrent',d.get('#ShortTermBorrowings'))
    if None in(ppe,std,d.get('#CurrentAssets'),d.get('#CurrentLiabilities')): continue
    e=T['op']-(T.get('dep') or 0);ev=o['mc']+(o['debt'] or 0)+(o['lease'] or 0)-(o['cash'] or 0);cap=max(0,d['#CurrentAssets']-o['cash']-(d['#CurrentLiabilities']-std))+ppe
    if e>0 and ev>0 and cap>0: M.append((s,e/ev,e/cap))
ra={x[0]:i for i,x in enumerate(sorted(M,key=lambda x:-x[1]),1)};rb={x[0]:i for i,x in enumerate(sorted(M,key=lambda x:-x[2]),1)}
fin=sorted(ra,key=lambda s:(ra[s]+rb[s],ra[s]));X['Magic formula, top 30']={s for s in fin[:30] if not S[s]['thin']}
X['Cheaper and better than its industry']={s for s,o in L if ge(o['mc'],1000) and o['pe'] and o['roe'] is not None and (m:=med(o,'pe')) and o['pe']<.7*m and (r:=med(o,'roe')) is not None and o['roe']>r and (o['p3'] or -1)>0}
def ups(s,k): v=[(sh[s]['a'].get(f'FY{n}') or {}).get(k) for n in range(23,27)];return None not in v and all(v[i+1]>v[i] and v[i+1]>0 for i in range(3))
X['Profit up 3 years running']={s for s,o in L if ups(s,'adj') and ups(s,'rev') and (o['qp'] or -1)>0 and ge(o['roe'],12) and ge(o['mc'],1000)}
def dbt(s): b,a=sh[s]['b'],sh[s]['a'];return 'FY24' in b and 'FY26' in b and 'FY24' in a and 'FY26' in a and (b['FY24'].get('debt') or 0)>=100 and b['FY26']['debt']<=.7*b['FY24']['debt'] and a['FY26']['rev']>a['FY24']['rev']
X['Debt is coming down']={s for s,o in L if dbt(s) and ge(o['icr'],2) and ge(o['mc'],500)}
X['Profit leans on extras']={s for s,o in L if (ge(o['one'],30) or ge(o['ois'],50)) and (o['own'] or 0)>0 and ge(o['mc'],500)}
def qq(s): q=sh[s]['q'];v=[(q.get(k) or {}).get('adj') for k in('Sep 2025','Jun 2026','Sep 2026')];return None not in v and v[0]<0<v[1] and v[2]>0
X['Back in profit']={s for s,o in L if qq(s) and ge(o['mc'],300)}
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8212),functools.partial(H,directory=W));threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);g_=b.new_page();g_.goto('http://127.0.0.1:8212/#screener');g_.wait_for_selector('#scrout')
    J=g_.evaluate('''()=>Object.fromEntries(SCR_LIB.map(l=>{const a=ScrLang.parse(l[4],scrNames);return [l[1],S.filter(o=>!o.thin&&ScrLang.run(a,k=>scrVal(o,k))===true).map(o=>o.s)]}))''')
    F=g_.evaluate("Object.fromEntries(S.map(o=>[o.s,scrVal(o,'fs')]))");n=g_.evaluate("(scrMfr(S[0]),scrMagic.n)");MP=g_.evaluate("[...scrMagic.values()].map(r=>[r.x.s,r.rank,r.a,r.b,r.ebit,r.ev,r.cap])")
    cov=g_.evaluate("Object.fromEntries(Object.keys(scrM).map(k=>[k,S.filter(o=>scrVal(o,k)!=null).length]))")
    dup=g_.evaluate('''()=>{const m={},d=[];for(const x of Object.values(scrM)){const k=ScrLang.norm(x.n);if(m[k])d.push([k,m[k],x.id]);m[k]=x.id;if(/\\b(and|or|not)\\b|[,()]/i.test(x.n))d.push(['bad name',x.n]);if(scrNames.get(k)!==x.id)d.push(['clash',x.n,scrNames.get(k)]);try{const a=ScrLang.parse(x.n+(x.text?' = "a"':' > 1'),scrNames);if(ScrLang.ids(a)[0]!==x.id)d.push(['reads as',x.n])}catch(e){d.push([x.n,e.message])}}return d}''')
    FT=g_.evaluate("Object.fromEntries(S.map(o=>[o.s,scrFs(o)]).filter(x=>x[1]).map(([s,w])=>[s,w.t]))")
    b.close()
print('magic pool page/python',n,len(M))
for k,v in X.items(): j=set(J[k]);print(f'{k}: page {len(j)}, python {len(v)}, only page {sorted(j-v)[:8]}, only python {sorted(v-j)[:8]}')
both=[s for s in S if F[s] is not None and P[s] is not None];print('piotroski: page has',sum(v is not None for v in F.values()),'python',sum(v is not None for v in P.values()),'both',len(both),'same',sum(F[s]==P[s] for s in both),'differ',[(s,F[s],P[s]) for s in both if F[s]!=P[s]][:12])

import collections
c=collections.Counter();ex={}
for s in both:
    for i in range(9):
        if bool(FT[s][i][3])!=bool(PT[s][i]): c[i+1]+=1;ex.setdefault(i+1,[]).append((s,FT[s][i][1:],PV[s]))
print('tests that differ',c)
for i in ex:
    for e in ex[i][:4]: print(i,e)

k=[s for s in fin[:34]];print('python rank 27 to 34',[(i+1,s,ra[s]+rb[s]) for i,s in enumerate(k) if i>25])
mp={x[0]:x for x in MP};print('only in one pool',[ (s,ra.get(s),rb.get(s),S[s]['cash'],S[s]['mc']) for s in set(ra)^set(mp)]);print([(s,mp[s][1:4]) for s in list(mp)[:32] if fin.index(s)+1!=mp[s][1]])
