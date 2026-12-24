"""Step 2. Turns raw filings into one clean record per company and writes xdata/financials/fNN.json.
Reads only files already on disk. Run: python3 -I proc.py  (writes web/xdata/financials and stats.json)"""
import json,csv,re,os,gzip,html,collections,math,statistics as st
NS='/home/claude/nse/';W='/home/claude/work/financials/';OUT=W+'web/xdata/financials/';CR=1e7
MON=dict(Jan=1,Feb=2,Mar=3,Apr=4,May=5,Jun=6,Jul=7,Aug=8,Sep=9,Oct=10,Nov=11,Dec=12)
qi=lambda q:(int(q[-4:])*4+(MON[q[3:6]]-1)//3)            # quarter number
ql=lambda i:['Mar','Jun','Sep','Dec'][i%4]+f' {i//4}'
LASTQ=qi('30-Sep-2026')
num=re.compile(r'-?\d+(\.\d*)?|-?\.\d+')
cre=re.compile(r'<(?:xbrli:)?context id="([^"]+)"[^>]*>(.*?)</(?:xbrli:)?context>',re.S);fre=re.compile(r'<[\w-]+:(\w+) [^>]*?contextRef="([^"]+)"[^>]*>([^<]*)<')
def parse(t):
    f=collections.defaultdict(dict);g={};m={}
    dim={a for a,b in cre.findall(t) if 'explicitMember' in b or 'typedMember' in b}
    for k,c,v in fre.findall(t):
        v=v.strip()
        if c in('OneD','FourD','OneI'):
            if num.fullmatch(v): f[c].setdefault(k,float(v))
            elif k.startswith('DateOf') and 'Reporting' in k: m[c+k[6:9]]=v
        elif c in dim and 'egment' in k: g.setdefault(c,{})[k]=v
    return f,g,m
def S(f,*k):
    v=[f[x] for x in k if f.get(x) is not None];return sum(v) if v else None
def F(f,*ks):
    for k in ks:
        if f.get(k): return f[k]
    return 0.0 if any(k in f for k in ks) else None
def kind(f):
    if 'InterestExpended' in f: return 'bk'
    if 'InsuranceRevenue' in f: return 'ix'
    if 'GrossPremiumsWritten' in f or 'IncurredClaimRatio' in f: return 'gi'
    if 'NetPremiumIncome' in f or 'IncomeFirstYearPremium' in f: return 'li'
    if 'ImpairmentOnFinancialInstruments' in f or 'FeesAndCommissionExpense' in f: return 'nb'
    return 'co'
Z=lambda v:v or 0
def adj(o,f):
    if o.get('own') is None: return
    n=Z(o.get('np'));r=o['own']/n if n and 0<o['own']/n<=1.2 else 1
    o['adj']=o['own']-.75*Z(o.get('exc'))*r-Z(o.get('disc'))*r
def pl(f,k):
    if not f: return None
    if k=='bk':
        o=dict(rev=F(f,'InterestEarned'),int=F(f,'InterestExpended'),oi=F(f,'OtherIncome'),emp=F(f,'EmployeesCost'),opx=F(f,'OperatingExpenses'),op=F(f,'OperatingProfitBeforeProvisionAndContingencies'),prov=F(f,'ProvisionsOtherThanTaxAndContingencies'),exc=F(f,'ExceptionalItems'),pbt=F(f,'ProfitLossFromOrdinaryActivitiesBeforeTax'),tax=F(f,'TaxExpense'),np=F(f,'ProfitLossForThePeriod'),own=F(f,'ProfitLossAfterTaxesMinorityInterestAndShareOfProfitLossOfAssociates','ProfitLossForThePeriod'),eps=F(f,'BasicEarningsPerShareAfterExtraordinaryItems'))
        if o['oi'] is not None and o['opx'] is not None and o['emp'] is not None: o['oth']=o['opx']-o['emp']
    elif k=='li':
        o=dict(fyp=F(f,'IncomeFirstYearPremium'),rnp=F(f,'IncomeRenewalPremium'),sgp=F(f,'IncomeSinglePremium'),rev=F(f,'NetPremiumIncome'),oi=F(f,'IncomeFromInvestmentsNet'),ben=F(f,'BenefitsPaidNet'),com=F(f,'NetCommission'),opx=F(f,'OperatingExpensesRelatedToInsuranceBusiness'),trf=F(f,'TransferFromPolicyholdersAccount'),pbt=F(f,'ProfitLossBeforeTax'),tax=F(f,'ProvisionsForTaxes'),np=F(f,'ProfitLossAfterTaxAndExtraordinaryItems'),eps=F(f,'BasicAndDilutedEPSAfterExtraordinaryItemsNetOfTaxExpenseForThePeriodNotToBeAnnualized'));o['own']=o['np']
    elif k=='gi':
        o=dict(gpw=F(f,'GrossPremiumsWritten'),npw=F(f,'NetPremiumWritten'),rev=F(f,'PremiumEarned'),clm=F(f,'IncurredClaims'),com=F(f,'NetCommission'),opx=F(f,'OperatingExpensesRelatedToInsuranceBusiness'),uw=F(f,'UnderwritingProfitOrLoss'),oi=S(f,'IncomeFromInvestmentsNet','ShareholdersAccountIncomeFromInvestments'),pbt=F(f,'ProfitOrLossBeforeTax'),tax=F(f,'ProvisionForTax'),np=F(f,'ProfitLossAfterTax'),eps=F(f,'BasicAndDilutedEPSAfterExtraordinaryItemsNetOfTaxExpenseForThePeriodNotToBeAnnualized'));o['own']=o['np']
    elif k=='ix':
        o=dict(rev=F(f,'InsuranceRevenue'),clm=F(f,'IncurredClaims'),com=F(f,'Commission'),pbt=F(f,'ProfitBeforeTax','ProfitLossBeforeTax'),tax=F(f,'TaxExpense'),np=F(f,'ProfitLossForPeriod','ProfitLossForThePeriod'),eps=F(f,'BasicEarningsLossPerShareFromContinuingAndDiscontinuedOperations','BasicEarningsLossPerShareFromContinuingOperations'));o['own']=F(f,'ProfitOrLossAttributableToOwnersOfParent') or o['np']
    else:
        o=dict(rev=F(f,'RevenueFromOperations','Income'),mat=S(f,'CostOfMaterialsConsumed','PurchasesOfStockInTrade','ChangesInInventoriesOfFinishedGoodsWorkInProgressAndStockInTrade'),emp=F(f,'EmployeeBenefitExpense'),oth=F(f,'OtherExpenses'),fee=F(f,'FeesAndCommissionExpense'),imp=S(f,'ImpairmentOnFinancialInstruments','NetLossOnDerecognitionOfFinancialInstrumentsUnderAmortisedCostCategory'),fvl=F(f,'NetLossOnFairValueChanges'),
            oi=F(f,'OtherIncome'),int=F(f,'FinanceCosts'),dep=F(f,'DepreciationDepletionAndAmortisationExpense','DepreciationAndAmortisationExpense'),exc=S(f,'ExceptionalItemsBeforeTax') if 'ExceptionalItemsBeforeTax' in f else S(f,'ExceptionalItems','ExtraordinaryItems'),pbt=F(f,'ProfitBeforeTax'),tax=F(f,'TaxExpense'),jv=F(f,'ShareOfProfitLossOfAssociatesAndJointVenturesAccountedForUsingEquityMethod','ShareOfProfitLossOfAssociates'),disc=F(f,'ProfitLossFromDiscontinuedOperationsAfterTax'),reg=F(f,'NetMovementInRegulatoryDeferralAccountBalancesRelatedToProfitOrLossAndTheRelatedDeferredTaxMovement'),
            np=F(f,'ProfitLossForPeriod','ProfitLossForPeriodFromContinuingOperations','ProfitLossForPeriodBeforeMinorityInterest','ProfitLossForThePeriod'),eps=F(f,'BasicEarningsLossPerShareFromContinuingAndDiscontinuedOperations','BasicEarningsLossPerShareFromContinuingOperations'))
        if k=='nb' or 'InterestEarned' in f: o['ii']=F(f,'InterestEarned')
        b=F(f,'ProfitBeforeExceptionalItemsAndTax','ProfitBeforeExceptionalAndExtraordinaryItemsAndTax');p=o['pbt'];e=Z(o['exc']);tol=max(2e5,abs(Z(p))*.01)
        if b is None and p is not None: b=p-e
        if b is not None and p is not None and e and abs(b+e-p)>tol:
            if abs(b-e-p)<=tol: o['exc']=-e                      # filed with the sign reversed
            elif abs(b-p)<=tol: b=p-e if abs(e)<abs(p)*50 else b # not deducted between the two lines
        if b is not None: o['op']=b+Z(o['int'])+Z(o['dep'])-Z(o['oi'])
        w=F(f,'ProfitOrLossAttributableToOwnersOfParent');o['own']=w or o['np']
        if 'ProfitLossOfMinorityInterest' in f and not w: o['own']=F(f,'ProfitLossForThePeriod')
    adj(o,f);return o if o.get('rev') is not None and o.get('np') is not None else None
def bs(f):
    tot=F(f,'Assets','EquityAndLiabilities','CapitalAndLiabilities')
    if not tot: return None
    if 'CapitalAndLiabilities' in f: o=dict(sc=f.get('Capital'),eq=S(f,'Capital','ReservesAndSurplus'),depo=f.get('Deposits'),debt=f.get('Borrowings'),adv=f.get('Advances'),inv=f.get('Investments'),cash=S(f,'CashAndBalancesWithReserveBankOfIndia','BalancesWithBanksAndMoneyAtCallAndShortNotice'),fa=f.get('FixedAssets'),tot=tot)
    elif 'PolicyholdersFunds' in f: o=dict(sc=f.get('ShareCapital'),eq=S(f,'ShareCapital','ReservesAndSurplus'),debt=f.get('Borrowings'),phf=f.get('PolicyholdersFunds'),inv=F(f,'Investments') or S(f,'InvestmentsShareholders','InvestmentsPolicyholders','AssetsHeldToCoverLinkLiabilities'),tot=max(Z(f.get('ApplicationOfFunds')),Z(f.get('Assets'))) or None)
    elif 'InsuranceContractAssets' in f: o=dict(sc=f.get('EquityShareCapital'),eq=F(f,'EquityAttributableToOwnersOfParent','Equity'),inv=f.get('Investments'),tot=tot)
    elif 'ShareholdersFunds' in f and 'LongTermBorrowings' in f: o=dict(sc=f.get('ShareCapital'),eq=f.get('ShareholdersFunds'),mi=f.get('MinorityInterest'),dl=f.get('LongTermBorrowings'),ds=f.get('ShortTermBorrowings'),debt=S(f,'LongTermBorrowings','ShortTermBorrowings'),pay=F(f,'TradePayables'),cl=f.get('CurrentLiabilities'),fa=S(f,'PropertyPlantAndEquipment','IntangibleAssets'),cwip=S(f,'PropertyPlantAndEquipmentCapitalWorkInProgress','IntangibleAssetsUnderDevelopmentOrWorkInProgress'),inv=S(f,'NoncurrentInvestments','CurrentInvestments'),stk=f.get('Inventories'),rec=F(f,'TradeReceivables'),cash=S(f,'CashAndCashEquivalents','BankBalanceOtherThanCashAndCashEquivalents'),ca=f.get('CurrentAssets'),tot=tot)
    elif 'FinancialLiabilities' in f and ('DebtSecurities' in f or 'Loans' in f): o=dict(sc=f.get('EquityShareCapital'),eq=F(f,'EquityAttributableToOwnersOfParent','Equity'),mi=f.get('NonControllingInterest'),depo=f.get('Deposits'),debt=S(f,'DebtSecurities','Borrowings','SubordinatedLiabilities'),adv=f.get('Loans'),inv=S(f,'Investments','InvestmentsAccountedForUsingEquityMethod'),cash=S(f,'CashAndCashEquivalents','BankBalanceOtherThanCashAndCashEquivalents'),rec=F(f,'TradeReceivables'),fa=S(f,'PropertyPlantAndEquipment','OtherIntangibleAssets','Goodwill'),tot=tot)
    else:
        o=dict(sc=f.get('EquityShareCapital'),eq=F(f,'EquityAttributableToOwnersOfParent','Equity'),mi=f.get('NonControllingInterest'),dl=F(f,'BorrowingsNoncurrent'),ds=F(f,'BorrowingsCurrent'),debt=S(f,'BorrowingsNoncurrent','BorrowingsCurrent'),pay=S(f,'TradePayablesCurrent','TradePayablesNoncurrent'),ofl=S(f,'OtherNoncurrentFinancialLiabilities','OtherCurrentFinancialLiabilities'),cl=f.get('CurrentLiabilities'),
            ppe=F(f,'PropertyPlantAndEquipment'),itg=S(f,'OtherIntangibleAssets','Goodwill'),fa=S(f,'PropertyPlantAndEquipment','OtherIntangibleAssets','Goodwill'),cwip=S(f,'CapitalWorkInProgress','IntangibleAssetsUnderDevelopment'),inv=S(f,'NoncurrentInvestments','CurrentInvestments','InvestmentsAccountedForUsingEquityMethod'),stk=F(f,'Inventories'),rec=S(f,'TradeReceivablesCurrent','TradeReceivablesNoncurrent'),cash=S(f,'CashAndCashEquivalents','BankBalanceOtherThanCashAndCashEquivalents'),ca=f.get('CurrentAssets'),tot=tot)
    return o if o.get('eq') is not None else None
A_=lambda f,*k:(lambda v:sum(abs(x) for x in v) if v else None)([f[x] for x in k if f.get(x) is not None])
def cf(f,k):
    c=F(f,'CashFlowsFromUsedInOperatingActivities')
    if not c: return None
    o=dict(cop=F(f,'CashFlowsFromUsedInOperations') if k in('co','nb') else None,cfo=c,cfi=F(f,'CashFlowsFromUsedInInvestingActivities'),cff=F(f,'CashFlowsFromUsedInFinancingActivities'),div=A_(f,'DividendsPaidClassifiedAsFinancingActivities'),net=F(f,'IncreaseDecreaseInCashAndCashEquivalents'))
    if k in('co','nb'):
        o.update(wst=F(f,'AdjustmentsForDecreaseIncreaseInInventories'),wrc=S(f,'AdjustmentsForDecreaseIncreaseInTradeReceivablesCurrent','AdjustmentsForDecreaseIncreaseInTradeReceivablesNoncurrent','AdjustmentsForDecreaseIncreaseInTradeReceivables'),wpy=S(f,'AdjustmentsForIncreaseDecreaseInTradePayablesCurrent','AdjustmentsForIncreaseDecreaseInTradePayablesNoncurrent','AdjustmentsForIncreaseDecreaseInTradePayables'),
            capex=A_(f,'PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities','PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities','PurchaseOfIntangibleAssetsUnderDevelopment'),sal=A_(f,'ProceedsFromSalesOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities'),lease=A_(f,'PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities'),bin=A_(f,'ProceedsFromBorrowingsClassifiedAsFinancingActivities'),brp=A_(f,'RepaymentsOfBorrowingsClassifiedAsFinancingActivities'),ipd=A_(f,'InterestPaidClassifiedAsFinancingActivities'))
        if k=='co': o['fcf']=c-Z(o['capex'])-Z(o['lease'])
    return o
def xr(f,k,adv):
    """Lender and insurer ratios that are filed as numbers"""
    o={}
    if k=='bk':
        g,n,G=f.get('PercentageOfGrossNpa'),f.get('PercentageOfNpa'),f.get('GrossNonPerformingAssets')
        if g:
            c=[g*100,g];g2=c[0]
            if G and adv: g2=min(c,key=lambda x:abs(math.log(x/(G/adv*100))))
            elif g>.3: g2=g
            if .05<g2<40: o['gnpa']=round(g2,2)
            if n and 'gnpa' in o: v=n*(g2/g);o['nnpa']=round(v,2) if v<=g2 else None
        c=f.get('CET1Ratio')
        if c: v=c*100 if c<=1 else c;o['cet']=round(v,2) if 5<v<90 else None
    elif k in('li','gi'):
        s=f.get('SolvencyRatio')
        if s:
            while s<.1: s*=100
            o['solv']=round(s if s<20 else s/100,2)
        p=f.get('PersistencyRatio13ThMonth');m=100
        if p: m=1e4 if p<.02 else 100;o['p13']=round(p*m,1)
        if f.get('PersistencyRatio61ThMonth'): o['p61']=round(f['PersistencyRatio61ThMonth']*m,1)
        for a,b in(('eom','ExpensesOfManagementRatio'),('icl','IncurredClaimRatio'),('comb','CombinedRatio')):
            v=f.get(b)
            if v:
                if b!='ExpensesOfManagementRatio' and v<.05: v*=100
                o[a]=round(v*(m if k=='li' else 100),1)
    return {a:b for a,b in o.items() if b is not None}
def segs(g,pre):
    """[name, revenue, result] for the period whose contexts start with pre"""
    R=collections.OrderedDict()
    for c,v in g.items():
        if not c.startswith(pre): continue
        n=v.get('DescriptionOfReportableSegment')
        if not n: continue
        n=re.sub(r'\s+',' ',html.unescape(html.unescape(n))).strip(' .:-')[:60]
        for i,t in((0,'SegmentRevenue'),(1,'SegmentProfitLossBeforeTaxAndFinanceCosts')):
            if t in v and num.fullmatch(v[t]):
                a=R.setdefault(n,[None,None]);a[i]=Z(a[i])+float(v[t])
    return R if R and any(Z(x[0]) for x in R.values()) else None
SY=[r['SYMBOL'] for r in csv.DictReader(open(NS+'eq.csv'))];C={s:{} for s in SY}
def put(s,q,b,f,g,src,m=None):
    """Stores one filing. f = {OneD, FourD, OneI}"""
    x=C[s].setdefault((qi(q),b),{});i=qi(q);ye=YE.get(s,0);one,four,I=f.get('OneD') or {},f.get('FourD') or {},f.get('OneI') or {}
    if len(four)<8 and i%4==ye: four={}
    k=kind(one or four);x['k']=k
    if m:                                    # filing periods, when the file states them
        import datetime as dt
        def ln(c):
            try: return (dt.date.fromisoformat(m[c+'End'])-dt.date.fromisoformat(m[c+'Sta'])).days
            except Exception: return None
        a,b_=ln('OneD'),ln('FourD')
        if a and not 80<a<100: one={};x['badq']=1
        if b_ and i%4!=ye and 350<b_<380: x['yr']=1        # the books closed here then, so the year end has moved since
        if b_ and i%4==ye and not 350<b_<380:
            if 440<b_<560: x['len']=round(b_/30.4)      # a 15 or 18 month year, when the year end moved
            else: four={}
    if 'q' not in x: x['q']=pl(one,k)
    if 'y' not in x: x['y']=pl(four,k)
    x.setdefault('pu',one.get('PaidUpValueOfEquityShareCapital') or four.get('PaidUpValueOfEquityShareCapital'))
    x.setdefault('fv',one.get('FaceValueOfEquityShareCapital') or four.get('FaceValueOfEquityShareCapital'))
    if 'b' not in x: x['b']=bs(I) if i%2==0 or i%4==ye else None
    if i%4==ye and 'c' not in x: x['c']=cf(four,k) or cf(one,k)      # FY21 files hold the cash flow in the other column
    if i%4==ye:
        pc=one.get('PaidUpValueOfEquityShareCapital') or four.get('PaidUpValueOfEquityShareCapital');rs=four.get('ReserveExcludingRevaluationReserves') or one.get('ReserveExcludingRevaluationReserves')
        if pc and rs and 'eq2' not in x: x['eq2']=pc+rs
        if I.get('NetSegmentAssets') and 'tot2' not in x: x['tot2']=I['NetSegmentAssets']
    adv=I.get('Advances');r=xr(one,k,adv)
    if r and 'r' not in x: x['r']=r
    if i%4==ye and 'ry' not in x: x['ry']=xr(four,k,adv) or (r if k=='bk' else None)
    if g:
        a=segs(g,'One');z=segs(g,'Four') if i%4==ye else None
        if a and 'sq' not in x: x['sq']=a
        if z and 'sy' not in x: x['sy']=z
base={};YE=collections.defaultdict(int)      # month the books close: 0 March, 3 December, 1 June, 2 September
_t={}
for l in open(NS+'filings.jsonl'):
    d=json.loads(l)
    if 'err' in d or d['b']=='NPA': continue
    a,b=d['f'].get('OneD') or {},d['f'].get('FourD') or {};a=F(a,'RevenueFromOperations','InterestEarned');b=F(b,'RevenueFromOperations','InterestEarned')
    if a and a>0: _t.setdefault(d['s'],{})[d['q']]=b/a if b else 1    # the first quarter has no year-to-date column
for s,v in _t.items():
    one=lambda q:abs(v.get(q,9)-1)<1e-4;more=lambda q:v.get(q,0)>1.25
    if one('31-Mar-2026') and more('30-Jun-2026') and more('30-Sep-2026') and more('31-Dec-2025'): YE[s]=3
    elif one('30-Sep-2026') and more('30-Jun-2026') and more('31-Dec-2025') and more('31-Mar-2026'): YE[s]=1
    elif one('31-Dec-2025') and more('31-Mar-2026') and more('30-Jun-2026') and more('30-Sep-2026'): YE[s]=2
print('year ends other than March',dict(YE))
for l in open(NS+'filings.jsonl'):
    d=json.loads(l)
    if 'err' in d or d['s'] not in C: continue
    if d['b']=='NPA': put(d['s'],d['q'],'S',d['f'],None,'i');continue
    base[d['s']]=d['b'][0];put(d['s'],d['q'],d['b'][0],d['f'],d['g'],'i')
for l in open(NS+'hist.jsonl'):
    d=json.loads(l)
    if 'err' in d or d['s'] not in C: continue
    put(d['s'],d['q'],base.get(d['s'],'C'),d['f'],None,'h')
J=json.load(open(W+'raw/jobs.json'));got=0;bad=0
for s,q,b,u in J:
    p=W+'raw/x/'+u.rsplit('/',1)[1]+'.gz'
    if not os.path.exists(p) or s not in C: continue
    try: f,g,m=parse(gzip.open(p,'rt',errors='replace').read())
    except Exception: bad+=1;continue
    if not f: bad+=1;continue
    got+=1;put(s,q,b,f,g,'x',m)
print('raw files read',got,'unreadable',bad,flush=True)
stats=collections.Counter();notes=collections.defaultdict(list)
FLOW=['rev','ii','int','oi','mat','emp','oth','fee','imp','fvl','op','opx','prov','dep','exc','pbt','tax','jv','disc','np','own','adj','eps','fyp','rnp','sgp','ben','com','trf','gpw','npw','clm','uw']
def cr(k,v):
    if v is None: return None
    if k=='eps': return round(v,2)
    v/=CR;return round(v,2) if abs(v)<10 else round(v,1) if abs(v)<100 else round(v)
def same(a,b): return a is not None and b is not None and abs(a-b)<=max(1e5,abs(a)*1e-4)
def cum(x,i,b):
    v=x.get((i,b));return v and v.get('y')
REC={}
for s,x in C.items():
    if not x: continue
    ye=YE.get(s,0);first=(ye+1)%4;Y0=qi('31-Mar-2017')+ye
    b0=base.get(s) or ('C' if any(b=='C' for _,b in x) else 'S')
    ks=collections.Counter(v['k'] for (i,b),v in x.items() if i>=LASTQ-5);K=x.get((LASTQ,b0),{}).get('k') or (ks.most_common(1)[0][0] if ks else 'co')
    if K=='co' and ks.get('nb'): K='nb'
    fam=lambda k:{'nb':'co','ix':'gi'}.get(k,k)
    per=lambda i:next(((b,x[(i,b)]) for b in((b0,'S' if b0=='C' else 'C')) if (i,b) in x and fam(x[(i,b)]['k'])==fam(K)),None)
    # paid-up capital shows a filing made in the wrong unit
    pus=[v['pu'] for v in x.values() if v.get('pu')];pm=st.median(pus) if pus else None
    # ---- quarters
    Q={}
    for i in range(LASTQ-15,LASTQ+1):
        h=per(i)
        if not h: continue
        b,v=h;q=v['q'];y=v['y'];fl=''
        if q and y and i%4!=first and same(q['rev'],y['rev']) and Z(q['rev'])>0:
            # the quarter repeats the year-to-date figure: use the difference if the earlier filing is there
            z=x.get((i-1,b),{});pr=(z.get('q') if (i-1)%4==first else z.get('y'))
            stats['q_repeated']+=1
            if pr and pr['rev'] is not None and y['rev']<=pr['rev']*1.02: pass    # the year-to-date column repeats the quarter, so the quarter is right
            elif pr is None or pr['rev'] is None: q=None
            else: q={k:y[k]-pr[k] for k in FLOW if y.get(k) is not None and pr.get(k) is not None};fl='d'
        if q and not y and i%4==(first+1)%4 and not any(x.get((i-j,b),{}).get('yr') for j in(1,5)):
            # a second quarter with no year-to-date column can hold the half-year: check it against the nine months filed next
            n=x.get((i+1,b),{});ny,nq=n.get('y'),n.get('q')
            if ny and nq and Z(ny['rev'])>Z(nq['rev'])>0 and Z(q['rev'])>1e7 and abs(q['rev']/(ny['rev']-nq['rev'])-1)<.01:
                pr=x.get((i-1,b),{}).get('q');notes['half_as_quarter'].append((s,ql(i),cr('rev',q['rev'])));stats['half_as_quarter']+=1
                if pr and Z(pr['rev'])>.05*q['rev']: q={k:q[k]-pr[k] for k in FLOW if q.get(k) is not None and pr.get(k) is not None};fl='d'
                elif not pr: q=None
        if q and q.get('rev') is not None and q.get('own') is not None: Q[i]=[b,q,fl,v]
    for i in list(range(LASTQ-15,LASTQ+1)):
        if i in Q or i%4!=1 or ye: continue       # June quarter = half-year to September less the September quarter
        for b in(b0,):
            v=x.get((i+1,b))
            if v and v['q'] and v['y'] and not same(v['q']['rev'],v['y']['rev']) and fam(v['k'])==fam(K) and v['y'].get('own') is not None:
                q={k:v['y'][k]-v['q'][k] for k in FLOW if v['y'].get(k) is not None and v['q'].get(k) is not None}
                if q.get('rev') is not None and q['rev']>=0: Q[i]=[b,q,'d',v];stats['q_derived']+=1
    # ---- years
    Y={}
    for i in range(Y0,LASTQ+1,4):
        h=per(i)
        if h and h[1]['y'] and h[1]['y'].get('own') is not None: Y[i]=[h[0],h[1]['y'],'',h[1]]
    # ---- wrong unit
    def unit(T,label,big=8):
        ks=sorted(T)
        for n,i in enumerate(ks):
            v=Z(T[i][1]['rev']);nb=[Z(T[k][1]['rev']) for k in ks[max(0,n-2):n]+ks[n+1:n+3]];nb=[z for z in nb if z>0]
            if not nb or v<=0: continue
            m=st.median(nb);r=v/m;pu=T[i][3].get('pu');pr=pu/pm if pu and pm else 1
            near=[Z(T[k][1]['rev']) for k in ks[max(0,n-1):n]+ks[n+1:n+2]]
            f=10.0**round(math.log10(pr)) if pr>0 else 1
            if f!=1 and abs(pr/f-1)<.03 and f/4<r<f*4: yield i,f                       # paid-up capital is out by the same power of ten: put it right
            elif ((pr<=.05 and r<.2) or (pr>=20 and r>5)) and not any(j!=i and abs(j-i)<=6 and w.get('pu') and abs(w['pu']/pu-1)<.05 for (j,_),w in x.items()): yield i,None
            elif len(near)==2 and min(near)>(1e10 if label=='q' else 1e9) and (v<min(near)/big or v>max(near)*big): yield i,None
    done=set()
    for T,l in((Q,'q'),(Y,'y')):
        for i,f in list(unit(T,l)):
            nm=ql(i) if l=='q' else f'FY{i//4%100:02d}';was=cr('rev',T[i][1]['rev'])
            if f:
                v=T[i][3];T[i][1]={k:(z if k=='eps' or z is None else z/f) for k,z in T[i][1].items()};T[i][2]+='u';stats['fixed_'+l]+=1
                if id(v) not in done and 'd' not in T[i][2]:
                    done.add(id(v))
                    for k in('b','c'):
                        if v.get(k): v[k]={a:(z if z is None else z/f) for a,z in v[k].items()}
                    for k in('sq','sy'):
                        if v.get(k): v[k]={a:[None if z is None else z/f for z in w] for a,w in v[k].items()}
                notes['unit_corrected'].append((s,nm,was,cr('rev',T[i][1]['rev'])))
            else: notes['wrong_unit'].append((s,nm,was,[cr('rev',T[k][1]['rev']) for k in sorted(T) if abs(k-i)<=(2 if l=='q' else 8)]));T.pop(i);stats['unit_'+l]+=1
    # quarter bigger than its own year
    for i,v in list(Q.items()):
        if i%4==ye and i in Y and Y[i][0]==v[0] and Z(v[1]['rev'])>Z(Y[i][1]['rev'])*1.05>0: notes['q4_over_year'].append((s,ql(i)));Q.pop(i);stats['q4_over_year']+=1
    # Owners' profit must agree with the filed EPS. Where it does not but total profit does, the owners' line is a filing slip.
    for T,l in((Y,'y'),(Q,'q')):
        for i in sorted(T):
            o=T[i][1];v=T[i][3]
            if not(o.get('eps') and v.get('pu') and v.get('fv') and o.get('own') is not None and 'd' not in T[i][2] and 'u' not in T[i][2]): continue
            sh=v['pu']/v['fv'];ex=o['eps']*sh;stats['eps_n_'+l]+=1;fit=lambda z:z and .75<z/ex<1.34
            if .6<o['own']/ex<1.67 or max(abs(ex),abs(o['own']))<2e7: continue
            nm=ql(i) if l=='q' else f'FY{i//4%100:02d}'
            if fit(o.get('np')) and abs(o['np']-o['own'])>.2*abs(o['np']):
                notes['own_fixed'].append((s,nm,cr('rev',o['own']),cr('rev',o['np'])));o['own']=o['np'];adj(o,{});T[i][2]+='o';stats['own_fixed_'+l]+=1
            elif l=='y':
                nb=[Y[k][1]['own'] for k in(i-4,i+4) if k in Y and Y[k][1].get('own')]
                if nb and min(nb)>0 and (o['own']>max(nb)*1.3 or o['own']<min(nb)*.6) and all(.5<ex/z<2 for z in nb):
                    notes['eps_clash'].append((s,nm,cr('rev',o['own']),cr('rev',ex),[cr('rev',z) for z in nb]))
                    for k in('op','opx','emp','oth','pbt','tax','np','own','adj'): 
                        if k in o: o[k]=None
                    T[i][2]+='p';stats['eps_clash']+=1
    # ---- arithmetic checks on kept figures
    for T in(Q,Y):
        for i,v in T.items():
            o=v[1];stats['pl_n']+=1
            if K in('co','nb') and o.get('np') is not None and o.get('pbt') is not None and v[2]!='d':
                e=o['pbt']-Z(o.get('tax'))+Z(o.get('jv'))+Z(o.get('reg'))+Z(o.get('disc'))-o['np']
                if abs(e)>max(2e6,abs(o['np'])*.02,abs(o['rev'])*.002): stats['pl_not_tie']+=1;v[2]+='t'
    moved=[i for (i,b),v in x.items() if v.get('yr')]
    for i in Y:
        p=[i-j for j in moved if 0<i-j<4]
        if p and not Y[i][3].get('len'):
            z=[Z(Q[j][1]['rev']) for j in range(i-3,i+1) if j in Q];r=Z(Y[i][1]['rev'])
            if z and r: Y[i][3]['len']=(p[0]+4)*3 if r>4.3*st.median(z) else p[0]*3 if r<3.5*st.median(z) else 12
    for i in Y:
        four=[Q.get(i-n) for n in range(4)]
        if all(four) and len({z[0] for z in four}|{Y[i][0]})==1:
            a=sum(Z(z[1]['rev']) for z in four);r=Y[i][1]['rev'];stats['sum_n']+=1
            if r and abs(a/r-1)>.02:
                e=[]
                for n in(2,3,5,6):                  # the 'year' equals 2, 3, 5 or 6 quarters: the year end moved
                    w=[Q.get(i-k) for k in range(n)]
                    if all(w): e.append((abs(sum(Z(z[1]['rev']) for z in w)/r-1),n))
                if e and min(e)[0]<(.05 if moved else .004) and not .88<a/r<1.12: Y[i][3]['len']=min(e)[1]*3
            if (Y[i][3].get('len') or 12)!=12: stats['long_year_q']+=1;continue
            if r and abs(a/r-1)>.02 and 'p' not in Y[i][2]: Y[i][2]+='s';stats['sum_off']+=1;notes['sum_off'].append((s,i//4,round(a/r,3)))
    for i in [i for i,v in Y.items() if (v[3].get('len') or 12)<12]: notes['short_year'].append((s,i//4));Y.pop(i)
    for i,v in Y.items():
        if (v[3].get('len') or 12)>12: v[2]+='m'+str(v[3]['len']);notes['long_year'].append((s,i//4,v[3]['len']))
    B={}
    for i in sorted({*range(Y0,LASTQ+1,4),LASTQ}):
        h=per(i)
        if not h or not h[1].get('b'): continue
        if i!=LASTQ and i not in Y and any(n[0]==s and n[1]==f'FY{i//4%100:02d}' for n in notes['wrong_unit'][-6:]): continue
        B[i]=[h[0],h[1]['b']]+(['u'] if id(h[1]) in done else [])
    # a balance sheet out by 50 times or more from both neighbours is in the wrong unit
    bk=sorted(B)
    for n,i in enumerate(bk):
        nb=[B[k][1]['tot'] for k in bk[max(0,n-1):n]+bk[n+1:n+2] if k in B]
        if nb and (B[i][1]['tot']<min(nb)/50 or B[i][1]['tot']>max(nb)*50) and (len(nb)>1 or (i in Y and Y[i][1]['rev'] and not .01<B[i][1]['tot']/abs(Y[i][1]['rev'])<1000)): notes['wrong_unit_bs'].append((s,i));del B[i];stats['unit_b']+=1
    # Before FY23 the filings carry no balance sheet. Net worth (paid-up capital plus reserves in the results) and total assets
    # (segment note) are used for those years only where the same two lines match every balance sheet on file within 1%.
    for fld,alt in(('eq','eq2'),('tot','tot2')):
        chk=[(x[(i,B[i][0])].get(alt),B[i][1].get(fld)) for i in B if i!=LASTQ and (i,B[i][0]) in x and x[(i,B[i][0])].get(alt)]
        ok=len(chk)>=2 and all(b and abs(a/b-1)<.01 for a,b in chk);stats[alt+('_ok' if ok else '_no')]+=1
        if ok:
            for i in Y:
                v=Y[i][3]
                if v.get(alt) and 'u' not in Y[i][2] and (i not in B or B[i][2:]==['e']):
                    B.setdefault(i,[Y[i][0],{},'e'])[1][fld]=v[alt];stats[alt+'_years']+=1
    for fld in('eq','tot'):                 # an estimate far from the years on both sides is some other company figure
        e=[i for i in sorted(B) if B[i][1].get(fld) is not None]
        for n,i in enumerate(e):
            if B[i][2:]!=['e']: continue
            nb=[z for z in(B[j][1][fld] for j in e[max(0,n-1):n]+e[n+1:n+2]) if z];v=B[i][1][fld]
            if nb and min(nb)>0 and (v<min(nb)*(.8 if len(nb)>1 else .5) or v>max(nb)*1.25): B[i][1][fld]=None;stats['est_dropped']+=1
    CF={}
    for i in Y:
        c=Y[i][3].get('c')
        if c:
            if None not in(c['cfi'],c['cff'],c['net']):
                stats['cf_n']+=1;f=''
                if abs(c['cfo']+c['cfi']+c['cff']-c['net'])>max(5e6,abs(c['cfo'])*.05): stats['cf_not_tie']+=1;f='t'
            else: f=''
            if i in B and B[i][1].get('tot') and abs(c['cfo'])>B[i][1]['tot']*5: stats['unit_c']+=1;notes['wrong_unit_cf'].append((s,i));continue
            CF[i]=[Y[i][0],c,f+('u' if 'u' in Y[i][2] else '')]
    if not Q and not Y: continue
    for T in(Q,Y):
        for i,v in T.items():
            if v[3]['k']=='ix': v[2]+='k'
    # ---- pack
    def pack(T,lab,keys):
        ks=sorted(T);o=dict(l=[lab(i) for i in ks],b=''.join(T[i][0] for i in ks))
        f=[T[i][2] if len(T[i])>2 else '' for i in ks]
        if any(f): o['f']=f
        o['r']={}
        for k in keys:
            v=[cr(k,T[i][1].get(k)) for i in ks]
            if any(v) or (k in('rev','own') and any(z is not None for z in v)): o['r'][k]=','.join('' if z is None else repr(z).replace('.0','') if isinstance(z,float) and z==int(z) else repr(z) for z in v)
        return o
    fy=lambda i:f'FY{i//4%100:02d}'
    R=dict(k=K,b=b0)
    if ye: R['ye']={3:'December',1:'June',2:'September'}[ye]
    drop={'np'} if all(same(v[1].get('np'),v[1].get('own')) or v[1].get('np')==v[1].get('own') for v in list(Q.values())+list(Y.values())) else set()
    if all(v[1].get('adj') is None or same(v[1]['adj'],v[1]['own']) or v[1]['adj']==v[1]['own'] for v in list(Q.values())+list(Y.values())): drop.add('adj')
    keys=[k for k in FLOW if k not in drop]
    for v in B.values():
        if v[1].get('dl') is not None or v[1].get('ds') is not None: v[1]['dl'],v[1]['ds']=Z(v[1].get('dl')),Z(v[1].get('ds'));v[1]['debt']=None
        if v[1].get('ppe') is not None or v[1].get('itg') is not None: v[1]['fa']=None
    # rows the browser can work out are not stored: adj when equal to own
    R['q']=pack(Q,ql,[k for k in keys if k not in('jv','fvl')]);R['y']=pack(Y,fy,keys)
    if B: R['bs']=pack(B,lambda i:'Sep 26' if i==LASTQ and ye!=2 else fy(i),['sc','eq','mi','depo','phf','dl','ds','debt','pay','ofl','cl','ppe','itg','fa','cwip','inv','adv','stk','rec','cash','ca','tot'])
    if CF: R['cf']=pack(CF,fy,['cop','wst','wrc','wpy','cfo','capex','sal','cfi','bin','brp','ipd','div','lease','cff'])
    # lender and insurer ratios; banks file bad loans on the standalone return
    rr={}
    for i in range(qi('31-Mar-2017'),LASTQ+1):
        for b in(('S','C') if K=='bk' else (b0,)):
            for k,v in ((x.get((i,b)) or {}).get('r') or {}).items():
                if i>=LASTQ-15: rr.setdefault(k,{}).setdefault(ql(i),v)
            if i%4!=ye: continue
            for k,v in ((x.get((i,b)) or {}).get('ry') or {}).items(): rr.setdefault(k,{}).setdefault(fy(i),v)
    if rr: R['x']=rr
    # ---- segments
    for key,T,lab,pick in(('sq',Q,ql,range(LASTQ-15,LASTQ+1)),('sy',Y,fy,range(Y0,LASTQ+1,4))):
        G={}
        for i in pick:
            h=per(i)
            if h and i in T and h[1].get(key) and h[0]==b0: G[i]=h[1][key]
        if not G: continue
        disp={};tot=collections.Counter()
        def nk(n):
            n=re.sub(r'\bothers?\b','other',re.sub(r'[^a-z0-9]+',' ',n.lower().replace('ize','ise').replace('&',' and ')).strip());return re.sub(r'\s+(business|segment|division)$','',re.sub(r'\band\b','',n)).replace(' ','') or n
        GG={}
        for i in sorted(G):
            a={}
            for n,v in G[i].items(): k=nk(n);disp[k]=n;a[k]=v if k not in a else [Z(a[k][0])+Z(v[0]),Z(a[k][1])+Z(v[1])]
            GG[i]=a
        for a in GG.values():
            for k,v in a.items(): tot[k]+=abs(Z(v[0]))+.01*abs(Z(v[1]))
        ks=sorted(GG);ns=[k for k,_ in tot.most_common(12) if tot[k]]
        # wrong unit against company sales
        for i in list(ks):
            t=sum(Z(v[0]) for v in GG[i].values());r=T[i][1]['rev']
            if r and t and not .2<t/r<30: ks.remove(i);stats['seg_unit']+=1
        if not ks or not ns: continue
        f=lambda k,j:','.join('' if k not in GG[i] or GG[i][k][j] is None else repr(cr('x',GG[i][k][j])).removesuffix('.0') for i in ks)
        R[key]=dict(l=[lab(i) for i in ks],n=[disp[k] if not disp[k].isupper() or len(disp[k])<6 else disp[k].capitalize() for k in ns],r=[f(k,0) for k in ns],p=[f(k,1) for k in ns])
        cut=[k for k in tot if k not in ns and tot[k]]
        if cut: R[key]['cut']=len(cut)
        if len(ns)>1: stats['seg_'+key]+=1
    REC[s]=R
os.makedirs(OUT,exist_ok=True);H=collections.defaultdict(dict)
for s,r in REC.items(): H[sum(ord(c)*(i+1) for i,c in enumerate(s))%30][s]=r
size=0
for h in range(30):
    t=json.dumps(H[h],ensure_ascii=False,separators=(',',':'));size+=len(t.encode());open(f'{OUT}f{h:02d}.json','w').write(t)
def run(L):  # longest unbroken run that ends at the latest quarter
    n=0;i=LASTQ
    have=set(L)
    while ql(i) in have: n+=1;i-=1
    return n
cov=dict(companies=len(REC),q8=sum(len(r['q']['l'])>=8 for r in REC.values()),q8run=sum(run(r['q']['l'])>=8 for r in REC.values()),q12run=sum(run(r['q']['l'])>=12 for r in REC.values()),q7run=sum(run(r['q']['l'])>=7 for r in REC.values()),y5=sum(len(r['y']['l'])>=5 for r in REC.values()),y8=sum(len(r['y']['l'])>=8 for r in REC.values()),mb=round(size/1e6,2),kinds=dict(collections.Counter(r['k'] for r in REC.values())),mixed_q=sum(len(set(r['q']['b']))>1 for r in REC.values()),mixed_y=sum(len(set(r['y']['b']))>1 for r in REC.values()))
json.dump(dict(cov=cov,stats=stats,notes={k:v for k,v in notes.items()}),open(W+'stats.json','w'),indent=0)
print(cov);print(dict(stats));print({k:(len(v),v[:14]) for k,v in notes.items()})
