"""Reads the caches into {symbol: [filings]} and {symbol: [corporate actions]}, each filing with the time it became public."""
import json,collections,os,re,statistics as st,pickle
import parse as X,plan,panel as P
from plan import E,RAW,NSE
from pit import split_factor
def kind(f,bank=False):
    """is this a bank, lender, broker or insurer format?"""
    a={**f.get('OneD',{}),**f.get('FourD',{})};b=f.get('OneI',{})
    return bool(bank or 'InterestExpended' in a or 'NetPremiumWritten' in a or 'ProfitLossAfterTaxAndExtraordinaryItems' in a or 'CapitalAndLiabilities' in b or 'DebtSecurities' in b or('FinancialLiabilities' in b and 'Loans' in b))
def record(e,b,filed,f,bank,yearly):
    q,y=f.get('OneD'),f.get('FourD');r=dict(e=e,b=b,filed=filed,fin=kind(f,bank),q=X.pl(q,bank),bs=X.bs(f.get('OneI')),sh=X.shares(q,y))
    if yearly and y and len(y)>8: r['y']=X.pl(y,bank);r['cf']=X.cf(y) or X.cf(q)
    if yearly and not r['bs']:                     # before FY23: paid-up capital plus reserves
        a={**(q or {}),**(y or {})};k=next((a[k] for k in('ReserveExcludingRevaluationReserves','ReservesExcludingRevaluationReserves','ReserveExcludingRevaluationReservesAsPerBalanceSheetOfPreviousAccountingYear') if a.get(k)),None)
        if k and a.get('PaidUpValueOfEquityShareCapital'): r['bs']=dict(eq=(k+a['PaidUpValueOfEquityShareCapital'])/X.CR)
    if r.get('y') and r['y'].get('rev') is None: r['y']=None
    if r.get('q') and r['q'].get('rev') is None: r['q']=None
    return r
def actions():
    M=P.renames();o=collections.defaultdict(dict)
    for a in json.load(open(RAW+'/actions.json')):
        if a['exDate'] in('-',None) or a.get('series') not in(None,'EQ','BE','BZ'): continue
        k,v,g=P.factors(a['subject'])
        if k!=1 or v or g: d=P.pd(a['exDate']);o[P.current(a['symbol'],P.iso(d),M)][d.isoformat(),k,v,g,re.sub(r'\W+','',a['subject']).lower()]=1
    return {s:sorted(v) for s,v in o.items()}
def filings(ACT,first=False):
    """first=True uses the date of the first version instead of the last (a sensitivity check)"""
    M=P.renames();B=plan.base();A={};S=collections.defaultdict(list);n=collections.Counter()
    for x in json.load(open(RAW+'/index.json')):
        if x['period']=='Annual' and x['broadCastDate']: A.setdefault((x['symbol'],E(x['toDate']).isoformat(),'C' if x['consolidated']=='Consolidated' else 'S'),[]).append(plan.P(x['broadCastDate']).isoformat())
    for l in open(NSE+'hist.jsonl'):
        d=json.loads(l)
        if 'err' in d: continue
        e=E(d['q']).isoformat();b=B.get(d['s'],'S');t=A.get((d['s'],e,b))
        if not t: n['yearly, no filing date, left out']+=1;continue
        n['yearly']+=1;n['yearly, corrected later']+=len(t)>1
        S[d['s']].append(record(e,b,min(t) if first else max(t),d['f'],d['bank'],True))
    F=collections.defaultdict(list)
    for q in plan.IQ:
        if q=='30-Jun-2025': continue
        for x in json.load(open(NSE+f'L_{q}.json'))['data']: F[x['symbol'],q,x['consolidated'][0]].append(plan.P(x['creation_Date']).isoformat())
    for l in open(NSE+'filings.jsonl'):
        d=json.loads(l)
        if 'err' in d or d['b']=='NPA': continue
        t=F.get((d['s'],d['q'],d['b'][0]))
        if not t: n['quarterly, no date, left out']+=1;continue
        n['since 2025']+=1;n['since 2025, corrected later']+=len(t)>1
        S[d['s']].append(record(E(d['q']).isoformat(),d['b'][0],min(t) if first else max(t),d['f'],d['t']=='BANKING',d['q'][3:6]=='Mar'))
    have=set(S)
    for l in open(RAW+'/xbrl.jsonl'):            # companies that have left NSE, where the first files were fetched
        d=json.loads(l);s=P.current(d['s'],'20180401',M)
        if s in have or d['s'] in have or not d['f']: continue
        n['yearly, company since left']+=1;S[s].append(record(d['e'],d['b'],d['filed'],d['f'],d['bank']=='B',d['p']=='A'))
    # share counts filed in the wrong unit: more than 3 times, or under a twentieth of, today's count after splits
    now={a:c/1e7 for a,b,c in json.load(open(NSE+'shares.json')) if c}
    for s,v in S.items():
        for r in v:
            if r['sh'] and s in now and not .05<r['sh']*split_factor(ACT.get(s,[]),r['e'],'2026-12-24')/now[s]<3: r['sh']=None;n['share count in the wrong unit, left out']+=1
    # wrong unit: sales AND assets both 30 times off the company's own middle value
    for s,v in S.items():
        g=lambda r:((r.get('y') or {}).get('rev') or 4*((r.get('q') or {}).get('rev') or 0),(r.get('bs') or {}).get('tot') or 0)
        L=[g(r) for r in v];m=[st.median([x[i] for x in L if x[i]>0] or [0]) for i in(0,1)]
        far=lambda a,b:a>0 and b>0 and not 1/30<a/b<30
        k=[r for r,x in zip(v,L) if not(far(x[0],m[0]) and (far(x[1],m[1]) or not x[1]))]
        n['wrong unit, left out']+=len(v)-len(k);S[s]=k
    return dict(S),dict(n)
