"""Turns one NSE result filing into figures in Rs crore. Same definitions as the app's build.py, without its rounding."""
CR=1e7
def g(f,*ks):
    for k in ks:
        if f.get(k): return f[k]
    return 0.0 if any(k in f for k in ks) else None
def pl(f,bank=False):
    if not f: return None
    if bank or 'InterestExpended' in f:
        o=dict(rev=g(f,'InterestEarned'),oi=g(f,'OtherIncome'),int=g(f,'InterestExpended'),exc=g(f,'ExceptionalItems'),pbt=g(f,'ProfitLossFromOrdinaryActivitiesBeforeTax'),np=g(f,'ProfitLossAfterTaxesMinorityInterestAndShareOfProfitLossOfAssociates','ProfitLossForThePeriod'));o['own']=o['np']
    elif 'ProfitLossAfterTaxAndExtraordinaryItems' in f or 'NetPremiumWritten' in f:
        o=dict(rev=g(f,'NetPremiumIncome','PremiumEarned','NetPremiumWritten'),oi=g(f,'IncomeFromInvestmentsNet'),pbt=g(f,'ProfitLossBeforeTax','ProfitOrLossBeforeTax'),np=g(f,'ProfitLossAfterTaxAndExtraordinaryItems','ProfitLossAfterTax'));o['own']=o['np']
    else:
        o=dict(rev=g(f,'RevenueFromOperations','Income'),oi=g(f,'OtherIncome'),int=g(f,'FinanceCosts'),dep=g(f,'DepreciationDepletionAndAmortisationExpense'),exc=g(f,'ExceptionalItemsBeforeTax'),pbt=g(f,'ProfitBeforeTax'),np=g(f,'ProfitLossForPeriod','ProfitLossForPeriodFromContinuingOperations'),own=g(f,'ProfitOrLossAttributableToOwnersOfParent'))
        b=g(f,'ProfitBeforeExceptionalItemsAndTax')
        if b is None and o['pbt'] is not None: b=o['pbt']-(o['exc'] or 0)
        if b is not None: o['op']=b+(o['int'] or 0)+(o['dep'] or 0)-(o['oi'] or 0)
        if not o['own']: o['own']=o['np']
    if o['own'] is not None:                          # owners' profit without one-time items, at an assumed 25% tax
        e=o.get('exc') or 0;n=o.get('np') or 0;r=o['own']/n if n and 0<o['own']/n<=1.2 else 1;o['adj']=o['own']-.75*e*r
    return {k:v/CR for k,v in o.items() if v is not None}
def bs(f):
    if not f or not g(f,'Assets','EquityAndLiabilities','CapitalAndLiabilities'): return None
    S=lambda *k:sum(f.get(x) or 0 for x in k)
    if 'CapitalAndLiabilities' in f: o=dict(eq=S('Capital','ReservesAndSurplus'),debt=f.get('Borrowings'),adv=f.get('Advances'),cash=S('CashAndBalancesWithReserveBankOfIndia','BalancesWithBanksAndMoneyAtCallAndShortNotice'),tot=g(f,'Assets','CapitalAndLiabilities'))
    elif 'FinancialLiabilities' in f and ('DebtSecurities' in f or 'Loans' in f): o=dict(eq=g(f,'EquityAttributableToOwnersOfParent','Equity'),debt=S('DebtSecurities','Borrowings','Deposits','SubordinatedLiabilities'),adv=f.get('Loans'),cash=S('CashAndCashEquivalents','BankBalanceOtherThanCashAndCashEquivalents'),tot=f.get('Assets'))
    else: o=dict(eq=g(f,'EquityAttributableToOwnersOfParent','Equity'),mi=f.get('NonControllingInterest'),debt=S('BorrowingsNoncurrent','BorrowingsCurrent'),ofl=S('OtherNoncurrentFinancialLiabilities','OtherCurrentFinancialLiabilities'),rec=S('TradeReceivablesCurrent','TradeReceivablesNoncurrent'),cash=S('CashAndCashEquivalents','BankBalanceOtherThanCashAndCashEquivalents'),tot=g(f,'Assets','EquityAndLiabilities'))
    return {k:v/CR for k,v in o.items() if v is not None}
def cf(f):
    c=f and g(f,'CashFlowsFromUsedInOperatingActivities')
    if not c: return None
    l=abs(f.get('PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities') or 0);x=sum(abs(f.get(k) or 0) for k in('PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities','PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities','PurchaseOfIntangibleAssetsUnderDevelopment'))
    return dict(cfo=c/CR,lease=l/CR,fcf=(c-l-x)/CR)
def shares(*fs):
    """Shares outstanding, in crore, from paid-up capital and face value"""
    for f in fs:
        a,b=(f or {}).get('PaidUpValueOfEquityShareCapital'),(f or {}).get('FaceValueOfEquityShareCapital')
        if a and b and b>0: return a/b/CR
