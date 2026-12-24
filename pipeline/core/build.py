import json,csv,re,math,collections,datetime as dt,html,os,shutil,statistics as st
Q=['30-Sep-2025','31-Dec-2025','31-Mar-2026','30-Jun-2026','30-Sep-2026'];QN=dict(zip(Q,['Sep 2025','Dec 2025','Mar 2026','Jun 2026','Sep 2026']))
CR=1e7
def g(f,*ks):
    for k in ks:
        if f.get(k) not in(None,): 
            if f[k]!=0: return f[k]
    return 0.0 if any(k in f for k in ks) else None
r2=lambda v,n=2:None if v is None or not math.isfinite(v) else round(v,n)
cr=lambda v:None if v is None else (round(v/CR,1) if abs(v)<1e9 else round(v/CR))
def pl(f,t):
    if not f: return None
    if t=='BANKING' or 'InterestExpended' in f:
        o=dict(rev=g(f,'InterestEarned'),oi=g(f,'OtherIncome'),int=g(f,'InterestExpended'),opx=g(f,'OperatingExpenses'),op=g(f,'OperatingProfitBeforeProvisionAndContingencies'),prov=g(f,'ProvisionsOtherThanTaxAndContingencies'),exc=g(f,'ExceptionalItems'),pbt=g(f,'ProfitLossFromOrdinaryActivitiesBeforeTax'),tax=g(f,'TaxExpense'),np=g(f,'ProfitLossAfterTaxesMinorityInterestAndShareOfProfitLossOfAssociates','ProfitLossForThePeriod'))
        o['own']=o['np'];o['eps']=g(f,'BasicEarningsPerShareAfterExtraordinaryItems')
    elif t in('LI','GI') or 'ProfitLossAfterTaxAndExtraordinaryItems' in f or 'NetPremiumWritten' in f:
        o=dict(rev=g(f,'NetPremiumIncome','PremiumEarned','NetPremiumWritten'),oi=g(f,'IncomeFromInvestmentsNet'),pbt=g(f,'ProfitLossBeforeTax','ProfitOrLossBeforeTax'),tax=g(f,'ProvisionsForTaxes','ProvisionForTax'),np=g(f,'ProfitLossAfterTaxAndExtraordinaryItems','ProfitLossAfterTax'),eps=g(f,'BasicAndDilutedEPSAfterExtraordinaryItemsNetOfTaxExpenseForThePeriodNotToBeAnnualized'))
        o['own']=o['np']
    else:
        o=dict(rev=g(f,'RevenueFromOperations','Income'),oi=g(f,'OtherIncome'),int=g(f,'FinanceCosts'),dep=g(f,'DepreciationDepletionAndAmortisationExpense'),exc=g(f,'ExceptionalItemsBeforeTax'),pbt=g(f,'ProfitBeforeTax'),tax=g(f,'TaxExpense'),np=g(f,'ProfitLossForPeriod','ProfitLossForPeriodFromContinuingOperations'),own=g(f,'ProfitOrLossAttributableToOwnersOfParent'),eps=g(f,'BasicEarningsLossPerShareFromContinuingAndDiscontinuedOperations','BasicEarningsLossPerShareFromContinuingOperations'))
        b=g(f,'ProfitBeforeExceptionalItemsAndTax')
        if b is None and o['pbt'] is not None: b=o['pbt']-(o['exc'] or 0)
        if b is not None: o['op']=b+(o['int'] or 0)+(o['dep'] or 0)-(o['oi'] or 0)
        if not o['own']: o['own']=o['np']
        for a,k in[('emp','EmployeeBenefitExpense'),('mat','CostOfMaterialsConsumed'),('oth','OtherExpenses')]: o[a]=g(f,k)
    pu,fv,e=f.get('PaidUpValueOfEquityShareCapital'),f.get('FaceValueOfEquityShareCapital'),o.get('eps')
    if pu and fv and e and o.get('np') and o.get('own') is not None:   # owners' share filed wrongly: EPS agrees with total profit, not with it
        x=e*pu/fv
        if max(abs(x),abs(o['own']))>2e7 and not .6<o['own']/x<1.67 and .75<o['np']/x<1.34: o['own']=o['np']
    o['disc']=g(f,'ProfitLossFromDiscontinuedOperationsAfterTax')
    o['adj']=adj(o)
    return {k:(r2(v) if k=='eps' else cr(v)) for k,v in o.items() if v is not None}
def adj(o):
    # owners' profit without one-time items, assuming 25% tax on them
    if o.get('own') is None: return None
    e=o.get('exc') or 0;n=o.get('np') or 0;r=o['own']/n if n and 0<o['own']/n<=1.2 else 1
    return o['own']-.75*e*r-(o.get('disc') or 0)*r   # and without businesses sold or split off
def bs(f,t):
    if not f or not g(f,'Assets','EquityAndLiabilities','CapitalAndLiabilities'): return None
    S=lambda *k:sum(f.get(x) or 0 for x in k)
    if 'CapitalAndLiabilities' in f: o=dict(eq=S('Capital','ReservesAndSurplus'),dep=f.get('Deposits'),debt=f.get('Borrowings'),adv=f.get('Advances'),inv=f.get('Investments'),cash=S('CashAndBalancesWithReserveBankOfIndia','BalancesWithBanksAndMoneyAtCallAndShortNotice'),tot=g(f,'Assets','CapitalAndLiabilities'))
    elif 'FinancialLiabilities' in f and ('DebtSecurities' in f or 'Loans' in f): o=dict(eq=g(f,'EquityAttributableToOwnersOfParent','Equity'),debt=S('DebtSecurities','Borrowings','Deposits','SubordinatedLiabilities'),adv=f.get('Loans'),inv=f.get('Investments'),cash=S('CashAndCashEquivalents','BankBalanceOtherThanCashAndCashEquivalents'),tot=f.get('Assets'))
    else: o=dict(eq=g(f,'EquityAttributableToOwnersOfParent','Equity'),mi=f.get('NonControllingInterest'),debt=S('BorrowingsNoncurrent','BorrowingsCurrent'),pay=S('TradePayablesCurrent','TradePayablesNoncurrent'),ca=f.get('CurrentAssets'),cl=f.get('CurrentLiabilities'),fa=S('PropertyPlantAndEquipment','OtherIntangibleAssets','Goodwill'),cwip=S('CapitalWorkInProgress','IntangibleAssetsUnderDevelopment'),ofl=S('OtherNoncurrentFinancialLiabilities','OtherCurrentFinancialLiabilities'),inv=S('NoncurrentInvestments','CurrentInvestments','InvestmentsAccountedForUsingEquityMethod'),stk=f.get('Inventories'),rec=S('TradeReceivablesCurrent','TradeReceivablesNoncurrent'),cash=S('CashAndCashEquivalents','BankBalanceOtherThanCashAndCashEquivalents'),tot=g(f,'Assets','EquityAndLiabilities'))
    return {k:cr(v) for k,v in o.items() if v is not None}
def cf(f):
    if not f or not g(f,'CashFlowsFromUsedInOperatingActivities'): return None
    S=lambda *k:sum(abs(f.get(x) or 0) for x in k)
    c=f['CashFlowsFromUsedInOperatingActivities'];x=S('PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities','PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities','PurchaseOfIntangibleAssetsUnderDevelopment')
    return {k:cr(v) for k,v in dict(lease=S('PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities'),cfo=c,cfi=f.get('CashFlowsFromUsedInInvestingActivities'),cff=f.get('CashFlowsFromUsedInFinancingActivities'),capex=x,fcf=c-x-S('PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities')).items() if v is not None}
C={}
for r in csv.DictReader(open('eq.csv')):
    r={k.strip():v for k,v in r.items()};C[r['SYMBOL']]=dict(s=r['SYMBOL'],n=r['NAME OF COMPANY'].strip(),isin=r['ISIN NUMBER'],listed=r['DATE OF LISTING'],q={},a={},b={},c={},fv={})
for l in open('hist.jsonl'):
    d=json.loads(l)
    if 'err' in d or d['s'] not in C: continue
    y='FY'+d['q'][-2:];f=d['f'];x=C[d['s']];F=f.get('FourD') or {}
    if len(F)<8: continue
    t='BANKING' if d['bank'] else ''
    p=pl(F,t);
    if p and p.get('rev') is not None: x['a'][y]=p
    z=bs(f.get('OneI'),t);z and x['b'].__setitem__(y,z);z=cf(F) or cf(f.get('OneD'));z and x['c'].__setitem__(y,z)
paid={}
for l in open('filings.jsonl'):
    d=json.loads(l)
    if 'err' in d or d['s'] not in C: continue
    x=C[d['s']];f=d['f'];t=d['t'];q=d['q']
    if d['b']=='NPA':
        o=f.get('OneD',{});x['npa']=dict(g=r2((o.get('PercentageOfGrossNpa') or 0)*100),n=r2((o.get('PercentageOfNpa') or 0)*100),cet=r2((o.get('CET1Ratio') or 0)*100));continue
    x['basis']=d['b'];x['t']=t
    if t=='BANKING' and d['b']=='Standalone' and q==Q[-1]:
        o=f.get('OneD',{});x['npa']=dict(g=r2((o.get('PercentageOfGrossNpa') or 0)*100),n=r2((o.get('PercentageOfNpa') or 0)*100),cet=r2((o.get('CET1Ratio') or 0)*100))
    p=pl(f.get('OneD'),t)
    if p and q in QN and p.get('rev') is not None: x['q'][QN[q]]=p
    if q[:2]=='31' and q[3:6]=='Mar':
        y='FY'+q[-2:];p=pl(f.get('FourD'),t)
        if p and p.get('rev') is not None: x['a'][y]=p
        z=bs(f.get('OneI'),t);z and x['b'].__setitem__(y,z);z=cf(f.get('FourD'));z and x['c'].__setitem__(y,z)
    elif q==Q[-1]:
        z=bs(f.get('OneI'),t);z and x['b'].__setitem__('Sep 26',z)
    for c in('OneD','FourD'):
        o=f.get(c,{});a,b=o.get('PaidUpValueOfEquityShareCapital'),o.get('FaceValueOfEquityShareCapital')
        if a and b: paid.setdefault(d['s'],{})[q]=a/b
        elif t in('LI','GI') and f.get('OneI',{}).get('ShareCapital'): pass
    if d['g'] and (q==Q[-1] or (q==Q[2] and 'seg' not in x) or q==Q[0]):
        s=[]
        for k,v in d['g'].items():
            if k.startswith('One') and v.get('DescriptionOfReportableSegment') and v.get('SegmentRevenue'):
                try: s.append([html.unescape(v['DescriptionOfReportableSegment'])[:60],cr(float(v['SegmentRevenue']))])
                except ValueError: pass
        if s and sum(abs(z[1]) for z in s)>0:
            if q==Q[0]: x['seg0']=dict(s)
            else: x['seg']=s;x['segq']=QN[q]
# ownership
for l in open('own.jsonl'):
    d=json.loads(l)
    if 'err' in d or d['s'] not in C or not d.get('tot'): continue
    n=QN['-'.join([d['q'][:2],d['q'][3:6].title(),d['q'][-4:]])]
    p=d.get('pl');C[d['s']].setdefault('own',{})[n]=[r2(d['prom'] or 0),r2(d['fii'] or 0),r2(d['dii'] or 0),r2(d['mf'] or 0),int(float(d['n'])) if d.get('n') else None,r2(float(p[1])*100) if p else 0]
    if d.get('h'): C[d['s']]['hold']=[[re.sub(r'\s+',' ',html.unescape(a)).strip()[:70].title() if a.isupper() else html.unescape(a)[:70],r2(b)] for a,b in d['h'] if b>=1][:10]
# actions
CA=json.load(open('ca.json'));today=dt.date(2026,12,24);pd=lambda s:dt.datetime.strptime(s.title(),'%d-%b-%Y').date()
spl=collections.defaultdict(list)
for x in CA:
    s=x['symbol']
    if s not in C or x['exDate'] in('-',None): continue
    d=pd(x['exDate']);sub=x['subject'];C[s].setdefault('act',[]).append([d.isoformat(),re.sub(r'\s+',' ',sub).strip()[:110]])
    m=re.search(r'[Bb]onus\s+(\d+)\s*:\s*(\d+)',sub);k=1
    if m: k*=(int(m[1])+int(m[2]))/int(m[2])
    m=re.search(r'[Ff]rom R[se]\.?\s*([\d.]+).*?[Tt]o R[se]\.?\s*([\d.]+)',sub)
    if m and float(m[2])>0: k*=float(m[1])/float(m[2])
    if k!=1 and d<=today: spl[s].append((d,k))
    if 'ividend' in sub and d<=today:
        a=sum(float(z) for z in re.findall(r'R[se]\.?\s*([\d.]+\d|\d+)',sub.split('Bonus')[0]))
        C[s].setdefault('dv',[]).append((d,a))
PX={}
cal=set()
for l in open('px.jsonl'):
    s,r=json.loads(l)
    if r and r['p']: PX[s]=r;cal.update(p[0] for p in r['p'][-260:])
bh={}
for r in csv.DictReader(open('bhav.csv')):
    r={k.strip():v.strip() for k,v in r.items()}
    if r['SERIES'] in('EQ','BE','BZ','SM','ST'): bh[r['SYMBOL']]=r
ntm={r['Symbol']:r['Industry'] for r in csv.DictReader(open('ntm.csv'))};n500={r['Symbol'] for r in csv.DictReader(open('n500.csv'))}
Y={a:(b,c) for a,b,c in json.load(open('ysec.json'))}
def sector(s):
    if s in ntm: return ntm[s]
    a,b=Y.get(s,(None,None));b=b or ''
    if not a: return 'Unclassified'
    one={'Financial Services':'Financial Services','Healthcare':'Healthcare','Energy':'Oil Gas & Consumable Fuels','Utilities':'Power','Real Estate':'Realty'}
    if a in one: return one[a]
    h=lambda *k:any(x in b for x in k)
    if a=='Technology': return 'Capital Goods' if h('Solar','Component','Semiconductor','Instrument') else 'Consumer Durables' if h('Consumer Electronics') else 'Telecommunication' if h('Communication Equipment') else 'Information Technology'
    if a=='Basic Materials': return 'Construction Materials' if h('Building') else 'Forest Materials' if h('Paper','Lumber') else 'Metals & Mining' if h('Steel','Alumin','Copper','Metal','Gold','Coal') else 'Chemicals'
    if a=='Industrials': return 'Construction' if h('Engineering & Con','Infrastructure') else 'Services' if h('Freight','Business Services','Shipping','Air','Truck','Staff','Consult','Rental','Waste','Distribution','Security','Rail') else 'Diversified' if h('Conglom') else 'Capital Goods'
    if a=='Consumer Cyclical': return 'Automobile and Auto Components' if h('Auto') else 'Textiles' if h('Textile','Apparel Man') else 'Consumer Durables' if h('Furnish','Luxury','Footwear') else 'Capital Goods' if h('Packaging') else 'Consumer Services'
    if a=='Consumer Defensive': return 'Consumer Services' if h('Education') else 'Fast Moving Consumer Goods'
    return 'Telecommunication' if h('Telecom') else 'Media Entertainment & Publication'
def rsi(a,n=14):
    if len(a)<n+2: return None
    G=L=0
    for i in range(1,len(a)):
        d=a[i]-a[i-1];u,w=max(d,0),max(-d,0)
        if i<=n: G+=u/n;L+=w/n
        else: G=(G*(n-1)+u)/n;L=(L*(n-1)+w)/n
    return 100 if L==0 else 100-100/(1+G/L)
qs=list(QN.values());R=[]
SH={a:(b,c) for a,b,c in json.load(open('shares.json')) if c}
# drop years filed in the wrong unit (sales more than 8 times off both neighbours)
FIXED=[]
for s_,x in C.items():
    ys=sorted(x['a'])
    for i in range(len(ys)-1):
        v=x['a'][ys[i]].get('rev') or 0;nb=[x['a'][ys[k]].get('rev') or 0 for k in(i-1,i+1) if 0<=k<len(ys)]
        if len(nb)==2 and min(nb)>100 and (v<min(nb)/8 or v>max(nb)*8): FIXED.append((s_,ys[i]))
for s_,y in FIXED:
    for k in 'abc': C[s_][k].pop(y,None)
AL=collections.defaultdict(list)
for r in csv.reader(open('symch.csv',encoding='latin-1')):
    if len(r)>=4 and r[2].strip() in C and r[1].strip() not in C: AL[r[2].strip()].append(r[1].strip())
KEEP={'AND','OF','THE'}
def nm(n):
    b=re.sub(r'\s+(LIMITED|Limited|Ltd\.?|LTD\.?)$','',n)
    if b.isupper():
        w=b.split();b=' '.join(x.lower() if x in KEEP and i else (x if (len(x)<4 or '.' in x or '&' in x or (len(w)==1 and len(x)<6)) else x.title()) for i,x in enumerate(w))
    return b
for s,x in C.items():
    o=dict(s=s,n=nm(x['n']),alt=' '.join(AL.get(s,[])),sec=sector(s),ind=(Y.get(s,(0,None))[1] or sector(s)).replace('—',' - '),n500=int(s in n500))
    p=PX.get(s)
    if p:
        c=[z[4] for z in p['p']];o['px']=r2(p['px'] or c[-1]);b=bh.get(s)
        o['pc']=float(b['PREV_CLOSE']) if 0 else (c[-2] if len(c)>1 else None);o['chg']=r2((o['px']/o['pc']-1)*100) if o['pc'] else None
        yr=p['p'][-250:];o['hi']=max(z[2] for z in yr);o['lo']=min(z[3] for z in yr);o['offhi']=r2((o['px']/o['hi']-1)*100,1)
        if 1150<len(c)<=1236: o['r5y']=r2((o['px']/c[0]-1)*100,1) if p['p'][0][0]<'20220110' else None
        for k,n in[('r1m',21),('r6m',125),('r1y',249),('r3y',742),('r5y',1236)]:
            if len(c)>n: o[k]=r2((o['px']/c[-1-n]-1)*100,1)
        o['rsi']=r2(rsi(c[-250:]),1)
        for n in(50,200):
            if len(c)>=n: m=sum(c[-n:])/n;o[f'v{n}']=r2((o['px']/m-1)*100,1)
        o['tov']=r2(st.mean(z[4]*z[5] for z in p['p'][-21:-1])/CR,1) if len(c)>21 else None
        if b and b['DELIV_PER'] not in('-',''): o['del']=float(b['DELIV_PER'])
    sh=paid.get(s,{});lq=next((q for q in reversed(Q) if q in sh),None)
    if s in SH: lq='shp'
    if lq and o.get('px'):
        if lq=='shp': e=pd(SH[s][0]);n=SH[s][1]
        else: n=sh[lq];e=pd(lq)
        for d,k in spl.get(s,[]):
            if d>e: n*=k
        o['mc']=r2(n*o['px']/CR,1);x['shares']=n
    L=[x['q'].get(q) for q in qs];av=[q for q in qs if q in x['q']]
    T=None;bank=x.get('t')=='BANKING';fin=bank or x.get('t') in('NBFC_INDAS','LI','GI')
    if all(L[1:]): T={k:r2(sum(z.get(k) or 0 for z in L[1:])) for k in('rev','oi','int','dep','op','exc','pbt','np','own','adj','prov','emp','mat','oth','tax','opx','eps','disc') if any(k in z for z in L[1:])}
    if T is None and x['a']: T={k:v for k,v in x['a'][max(x['a'])].items()} if max(x['a'])>='FY25' else None
    if T and (T.get('own') is None or T.get('rev') is None): T=None
    A=x['a'].get('FY26')
    if T and A and (A.get('rev') or 0)>50 and T['rev'] and not .2<T['rev']/A['rev']<5: T={k:v for k,v in A.items()}
    if T and T.get('adj') is None: T['adj']=T['own']
    if T:
        x['ttm']=T;o['adj']=T['adj'];o['op']=T.get('op');o['rev']=r2(T.get('rev'),1);o['np']=r2(T.get('own'),1)
        if T.get('rev') and not fin and T.get('op') is not None: o['opm']=r2(T['op']/T['rev']*100,1)
        if T.get('rev'): o['npm']=r2(T['own']/T['rev']*100,1)
    bk=x['b'];lb=bk.get('Sep 26') or (bk[max(k for k in bk)] if bk else None)
    if bk and 'Sep 26' not in bk: lb=bk[max(bk)]
    if o.get('mc') and T:
        if (T.get('own') or 0)>0: o['pe']=r2(o['mc']/T['own'],1)
        if lb and (lb.get('eq') or 0)>0: o['pb']=r2(o['mc']/lb['eq'])
        if T.get('rev'): o['ps']=r2(o['mc']/T['rev'])
        if not fin and lb and (T.get('op') or 0)>0: o['ev']=r2((o['mc']+(lb.get('debt') or 0)-(lb.get('cash') or 0))/T['op'],1)
    if lb and T and (lb.get('eq') or 0)>0:
        o['roe']=r2(T['adj']/lb['eq']*100,1);o['eq']=lb['eq'];o['cash']=lb.get('cash') or 0;o['debt']=lb.get('debt') or 0;pay=(x['c'].get('FY26') or {}).get('lease') or 0;o['lease']=round(min(4*pay,lb.get('ofl') or 4*pay)) if not fin else None
        if not fin:
            o['de']=r2((o['debt']+o['lease'])/lb['eq'])
            ce=lb['eq']+(lb.get('mi') or 0)+o['debt']+o['lease']
            if T.get('pbt') is not None: o['roce']=r2((T['pbt']-(T.get('exc') or 0)+(T.get('int') or 0))/ce*100,1)
            if (T.get('int') or 0)>0: o['icr']=r2((T['pbt']-(T.get('exc') or 0)+T['int'])/T['int'],1)
        elif lb.get('tot'): o['roa']=r2(T['own']/lb['tot']*100)
    if fin and x.get('npa'): o['gnpa'],o['nnpa']=x['npa']['g'] or None,x['npa']['n'] or None
    if len(av)>=1 and qs[-1] in x['q'] and qs[0] in x['q']:
        a,b=x['q'][qs[0]],x['q'][qs[-1]]
        if (a.get('rev') or 0)>0: o['qs']=r2(((b.get('rev') or 0)/a['rev']-1)*100,1)
        if (a.get('adj') or 0)>0 and b.get('adj') is not None: o['qp']=r2((b['adj']/a['adj']-1)*100,1)
    ys=x['a'];ly='FY26'
    for k,n in[('3',3),('5',5)]:
        a=ys.get(f'FY{26-n}');b=ys.get(ly)
        if a and b:
            if (a.get('rev') or 0)>0 and (b.get('rev') or 0)>0: o['s'+k]=r2(((b['rev']/a['rev'])**(1/n)-1)*100,1)
            if (a.get('adj') or 0)>0 and (b.get('adj') or 0)>0: o['p'+k]=r2(((b['adj']/a['adj'])**(1/n)-1)*100,1)
    for n in range(22,27):
        a,b,c1,c2=ys.get(f'FY{n-1}'),ys.get(f'FY{n}'),x['b'].get(f'FY{n-1}'),x['b'].get(f'FY{n}')
        if a and b and c1 and c2 and (a.get('rev') or 0)>=100 and (c1.get('tot') or 0)>0 and b.get('rev') and b['rev']/a['rev']>1.4 and (c2.get('tot') or 0)/c1['tot']>1.4: o['jump']=f'FY{n}'
        elif a and b and not(c1 and c2) and (a.get('rev') or 0)>=5000 and (b.get('rev') or 0)/a['rev']>1.5: o['jump']=f'FY{n}'
    if T and all(L[1:]):
        z=[y.get('adj') or 0 for y in L[1:]]
        if sum(z)>0 and max(z)/sum(z)>.8 : o['lump']=round(max(z)/sum(z)*100)
    if T and (T.get('pbt') or 0)>0 and T.get('oi') and not fin: o['ois']=round(T['oi']/T['pbt']*100)
    if T and T.get('pbt'): o['one']=round((T.get('exc') or 0)/abs(T['pbt'])*100)
    o['lend']=int(bank or (fin and x.get('t')=='NBFC_INDAS' and bool(lb) and (lb.get('adv') or 0)>.4*(lb.get('tot') or 1)))
    if x.get('shares'): o['sh']=round(x['shares']/CR,4)
    cc=x['c'].get('FY26')
    if cc and not fin:
        o['fcf']=cc['fcf']
        if o.get('mc'): o['fy']=r2(cc['fcf']/o['mc']*100,1)
        w=[(x['c'][y]['cfo'],ys[y]['op']) for y in('FY24','FY25','FY26') if y in x['c'] and y in ys and ys[y].get('op')]
        if w and sum(z[1] for z in w)>0: o['cc']=r2(sum(z[0] for z in w)/sum(z[1] for z in w)*100)
    if o.get('px'):
        k=0
        for d,a in x.get('dv',[]):
            if d>dt.date(2025,12,24):
                for e,m in spl.get(s,[]):
                    if e>d: a/=m
                k+=a
        o['dps']=r2(k) if k/o['px']<.25 else None
        o['dy']=r2(k/o['px']*100)
        if o['dy']>25: o['dy']=None
    w=x.get('own',{}).get('Sep 2026')
    if w:
        o['pr'],o['fi'],o['di'],o['pl']=w[0],w[1],w[2],w[5]
        z=x['own'].get('Sep 2025')
        if z: o['dfi'],o['ddi'],o['dpr']=r2(w[1]-z[1]),r2(w[2]-z[2]),r2(w[0]-z[0])
    o['fin']=int(fin);R.append(o)
# size by SEBI-style rank
rk=sorted((o for o in R if o.get('mc')),key=lambda o:-o['mc'])
for i,o in enumerate(rk,1): o['rk']=i;o['size']='Large' if i<=100 else 'Mid' if i<=250 else 'Small' if i<=1000 else 'Micro'
# scores: percentile rank among all rated stocks (value: within sector)
def pct(k,rev=0,group=None,ok=lambda o:1):
    G=collections.defaultdict(list)
    for o in R:
        if o.get(k) is not None and ok(o): G[o[group] if group else 0].append(o)
    for L in G.values():
        if group and len(L)<8: L2=[o for v in G.values() for o in v]
        else: L2=L
        v=sorted(o[k] for o in L2);import bisect
        for o in L:
            r=(bisect.bisect_left(v,o[k])+bisect.bisect_right(v,o[k]))/2/len(v)*100;o.setdefault('_',{})[k]=100-r if rev else r
for k in('roe','roce','roa','cc','s3','s5','p3','p5','qs','qp','icr','r6m','r1y','v200','dfi','ddi'): pct(k)
for k in('de','pl','gnpa','nnpa'): pct(k,1)
for k in('pe','pb','ev'): pct(k,1,'sec')
PART=dict(quality=['roe','roce','roa','cc'],growth=['s3','s5','p3','p5','qs','qp'],value=['pe','pb','ev'],safety=['de','icr','gnpa','nnpa','pl'],trend=['r6m','r1y','v200'],owners=['dfi','ddi'])
for o in R:
    z=o.pop('_',{})
    if (o.get('pe') is None and o.get('np') is not None): z['pe']=0
    if o.get('np') is not None and o['np']<0: z['pe']=0
    for p,ks in PART.items():
        v=[z[k] for k in ks if k in z and not(k=='pl' and not o.get('pr'))]
        if v and not(p=='safety' and v and set(k for k in ks if k in z)=={'pl'}): o['x_'+p]=round(st.mean(v))
OUT='/home/claude/app/web/data/'
def write():
    os.makedirs(OUT,exist_ok=True)
    keys=['s','n','alt','sec','ind','fin','lend','sh','rev','own','adj','op','eq','debt','lease','cash','fcf','dps','opm','npm','roe','roce','roa','de','icr','gnpa','nnpa','qs','qp','s3','p3','s5','p5','cc','jump','lump','ois','one','pr','fi','di','pl','dfi','ddi','dpr']
    for o in R: o['own']=o.get('np')
    R.sort(key=lambda o:(-(o.get('mc') or 0),o['s']))
    with open(OUT+'stocks.csv','w') as fh:
        w=csv.writer(fh);w.writerow(keys)
        for o in R: w.writerow(['' if o.get(k) is None else (int(o[k]) if isinstance(o[k],float) and o[k]==int(o[k]) else o[k]) for k in keys])
    # announcements
    skip=re.compile('Newspaper|Trading Window|Certificate|ESOP|Spurt|Price movement|Shareholders meeting|Loss of|Duplicate|Allotment|General Updates$|Clarification|Record Date|Limited Review|Book Closure|Address|Options to purchase|Change in Company|Amendment',re.I)
    A=json.load(open('ANN.json'));an=collections.defaultdict(list);docs=collections.defaultdict(list);feed=[];seen=set()
    A.sort(key=lambda x:x['sort_date'],reverse=True)
    def clean(x):
        t=html.unescape(x['attchmntText'] or '');t=re.sub(r'\s+',' ',t).strip()
        t=re.sub(r'^.{3,90}? has (informed|submitted to) the Exchange\s*(about|regarding|that|of|,|a copy of)?\s*','',t,flags=re.I).strip(" '\"")
        m=re.search("titled\\W+(.+)",t)
        if m: t=m[1]
        t=re.sub("^press release\\W*","",t,flags=re.I).strip(" '\".-")
        t=t[:1].upper()+t[1:]
        d=x['desc'];return (d if len(t)<12 or t.lower() in d.lower() else (t[:150].rsplit(' ',1)[0]+'…' if len(t)>150 else t))
    for x in A:
        s=x['symbol'];u=x['attchmntFile'] or ''
        if s not in C or not u.startswith('https') : continue
        k=(s,x['desc'],x['sort_date'][:10])
        t=(x['attchmntText'] or '');day=x['sort_date'][:10]
        if re.search('transcript',t,re.I) and len(docs[s])<4: docs[s].append([day,'Call transcript',u]);continue
        if x['desc']=='Investor Presentation' and len(docs[s])<6: docs[s].append([day,'Investor presentation',u]);continue
        if skip.search(x['desc']) or k in seen or re.search('schedule of|audio record|video record|trading window|newspaper',t,re.I): continue
        seen.add(k)
        if len(an[s])<10: an[s].append([day,x['desc'][:60],clean(x),u])
        if day>='2026-12-21' and re.search('order|Acqui|Credit Rating|Merger|Press Release|commercial production|Buyback|Dividend|Fund',x['desc'],re.I) and (next((o.get('mc') or 0 for o in [ix[s]]),0))>5000 and len(feed)<40: feed.append([day,s,x['desc'][:60],clean(x),u])
    D=json.load(open('DEALS.json'));dl=collections.defaultdict(dict);big=[]
    for x in D:
        s=x['BD_SYMBOL']
        if s not in C: continue
        q=float(x['BD_QTY_TRD']);p=float(x['BD_TP_WATP']);r=[pd(x['BD_DT_DATE']).isoformat(),re.sub(r'\s+',' ',x['BD_CLIENT_NAME']).title()[:60],'Bulk' if x['k']=='bulk_deals' else 'Block','Buy' if x['BD_BUY_SELL'].upper().startswith('B') else 'Sell',int(q),p,r2(q*p/CR,1)]
        dl[s].setdefault((r[0],re.sub('[^a-z]','',r[1].lower())[:18],r[3],r[4]),r)
    for s,v in dl.items():
        dl[s]=sorted(v.values(),key=lambda r:(r[0],r[6]),reverse=True)
        big+=[[s]+r for r in dl[s] if r[0]>='2026-12-17']
    big.sort(key=lambda r:-r[7])
    H=collections.defaultdict(dict)
    for o in R:
        x=C[o['s']];r=dict(isin=x['isin'],listed=x['listed'],basis=x.get('basis'),type=x.get('t'))
        for k in('q','ttm','npa','seg','segq','seg0','own','hold'):
            if x.get(k): r[k]=x[k]
        r.setdefault('q',{});r['a']={k:x['a'][k] for k in sorted(x['a'])};r['b']={k:x['b'][k] for k in sorted(x['b'],key=lambda z:(z[0]=='S',z))};r['c']={k:x['c'][k] for k in sorted(x['c'])}
        r['act']=sorted(x.get('act',[]),reverse=True)[:12];r['ann']=an.get(o['s'],[]);r['docs']=docs.get(o['s'],[]);r['deals']=list(dl.get(o['s'],[]))[:15]
        H[sum(ord(c)*(i+1) for i,c in enumerate(o['s']))%30][o['s']]=r
    for h in range(30): json.dump(H[h],open(f'{OUT}c{h:02d}.json','w'),ensure_ascii=False,separators=(',',':'))
    json.dump(dict(built='2026-12-24'),open(OUT+'meta.json','w'))
ix={o['s']:o for o in R}
if __name__=='__main__':
    write();print('wrong-unit years dropped',len(FIXED),FIXED[:8])
    for k in('KOHINOOR','SPARC','JSWSTEEL','INDIGO','HDFCBANK','TRENT','RELIANCE','TCS'): print(k,{a:ix[k].get(a) for a in('own','adj','op','roe','roce','de','lease','qp','p3','jump','lump','ois','one','lend','cc','fcf')})
    print({k:sum(1 for o in R if o.get(k)) for k in('jump','lump','lend','lease')},len(R))
