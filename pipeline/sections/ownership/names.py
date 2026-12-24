"""Holder names: tidy spelling so one holder is one row, and decide which holders may have a cross-company page (funds, institutions, companies: never people)."""
import re,difflib,html
G={}
for k,v in {'P':'IndividualsOrHUF SharesHeldByIndividualsOrHUF OthersIndianShareholders OtherIndianShareholders NonResidentIndividualsOrForeignIndividuals ForeignGovernment ForeignInstitutions ForeignPortfolioInvestor OtherForeignShareholders CentralGovernmentOrStateGovernmentS CentralGovernmentOrStateGovernments IndianFinancialInstitutionsOrBanks','M':'MutualFundsOrUTI','I':'InsuranceCompanies','D':'VentureCapitalFunds AlternativeInvestmentFunds Banks ProvidentFundsOrPensionFunds AssetReconstructionCompanies SovereignWealthFundsDomestic NBFCsRegisteredWithRBI OtherFinancialInstitutions OtherInstitutionsDomestic','F':'ForeignDirectInvestment ForeignVentureCapitalInvestors SovereignWealthFundsForeign InstitutionsForeignPortfolioInvestorOne InstitutionsForeignPortfolioInvestorTwo InstitutionsForeignPortfolioInvestorCategoryOne InstitutionsForeignPortfolioInvestorCategoryTwo OverseasDepositories OtherInstitutionsForeign ForeignCompanies','G':'CentralGovernmentOrPresidentOfIndia StateGovernmentsOrGovernors ShareholdingByCompaniesOrBodiesCorporateWhereCentralOrStateGovernmentIsPromoter','B':'BodiesCorporate'}.items():
    for x in v.split(): G[x.lower()]=v and k
def group(c):
    k=re.sub(r'^(DetailsOf|Details)?(SharesHeldBy)?','',c).lower();k=k.replace('catergory','category')
    return G.get(k) or G.get(k.rstrip('s')) or ('B' if 'bodiescorporate' in k else 'F' if 'foreign' in k and 'national' not in k else 'X')
GENERIC=re.compile(r'^(clearing members?|huf|hindu undivided.*|others?|any other.*|unclaimed.*|.*suspense.*|.*escrow account.*|iepf.*|investor education.*|non.?resident.*|nri.*|trusts?|llps?|limited liability partnerships?|bodies corporate|body corporate|foreign nationals?|foreign portfolio.*|resident individuals?|directors.*|employees?|individuals?|public|market makers?|firms?|partnership firms?|societ(y|ies)|not applicable|na|nil|-|\.|overseas corporate bodies|qualified institutional buyer|alternative? invest\w* funds?|mutual funds?|foreign compan(y|ies)|insurance compan(y|ies)|banks?|unclaimed.*|key managerial.*|relatives.*|n\.?a\.?|other)$',re.I)
HOUSE=[('SBI','SBI'),('HDFC','HDFC'),('ICICI PRU','ICICI Prudential'),('NIPPON','Nippon India'),('RELIANCE','Nippon India'),('KOTAK','Kotak'),('AXIS','Axis'),('ADITYA BIRLA','Aditya Birla Sun Life'),('UTI','UTI'),('MIRAE','Mirae Asset'),('DSP','DSP'),('TATA','Tata'),('FRANKLIN','Franklin Templeton'),('TEMPLETON','Franklin Templeton'),('CANARA','Canara Robeco'),('MOTILAL','Motilal Oswal'),('QUANTUM','Quantum'),('QUANT ','Quant'),('PARAG','PPFAS'),('PPFAS','PPFAS'),('INVESCO','Invesco India'),('SUNDARAM','Sundaram'),('EDELWEISS','Edelweiss'),('BHARAT BOND','Edelweiss'),('HSBC','HSBC'),('L AND T','HSBC'),('BANDHAN','Bandhan'),('IDFC','Bandhan'),('BARODA','Baroda BNP Paribas'),('LIC MF','LIC'),('LIC MUTUAL','LIC'),('WHITEOAK','WhiteOak Capital'),('WHITE OAK','WhiteOak Capital'),('PGIM','PGIM India'),('MAHINDRA','Mahindra Manulife'),('JM ','JM Financial'),('UNION','Union'),('ITI ','ITI'),('SAMCO','Samco'),('HELIOS','Helios'),('NAVI','Navi'),('GROWW','Groww'),('INDIABULLS','Groww'),('ZERODHA','Zerodha'),('BAJAJ','Bajaj Finserv'),('360 ONE','360 ONE'),('IIFL','360 ONE'),('OLD BRIDGE','Old Bridge'),('TRUSTMF','Trust'),('TRUST M','Trust'),('SHRIRAM','Shriram'),('TAURUS','Taurus'),('NJ ','NJ'),('BANK OF INDIA','Bank of India'),('CPSE','Nippon India'),('ABAKKUS','Abakkus'),('JIO','JioBlackRock')]
def key(n):
    s=html.unescape(n).upper().replace('&',' AND ');s=re.sub(r"[.,'\"()/\\\-–_*]+",' ',s);s=re.sub(r'\s+',' ',s).strip()
    s=re.sub(r'^(M S|THE|MESSRS|MR|MRS|MS|SHRI|SMT|DR)\s+','',s)
    for a,b in((r'\bLTD\b','LIMITED'),(r'\bPVT\b','PRIVATE'),(r'\bCO\b','COMPANY'),(r'\bCORPN\b|\bCORP\b','CORPORATION'),(r'\bFUNDS\b','FUND'),(r'\bINVT\b','INVESTMENT'),(r'\bINV\b','INVESTMENT'),(r'\bLIMITE$|\bLIMIT$|\bLIMI$','LIMITED'),(r'\bGOVT\b','GOVERNMENT'),(r'\bINTL\b','INTERNATIONAL')): s=re.sub(a,b,s)
    return s
def canon(n,g):
    """(key, display name or None, sure)"""
    k=key(n)
    if g=='M':
        for a,b in HOUSE:
            if k.startswith(a) or (a=='UTI' and k.startswith('UNIT TRUST')): return 'MF '+b.upper(),b+' Mutual Fund'
    if re.match(r'(LIFE INSURANCE CORPORATION|LIC OF INDIA|LIC)\b',k) and 'HOUSING' not in k or (g=='I' and k.startswith('LICI ')): return 'LIC','Life Insurance Corporation of India'
    if re.match(r'(NPS TRUST|NATIONAL PENSION SYSTEM TRUST)',k): return 'NPS TRUST','NPS Trust'
    if re.search(r'PRESIDENT OF INDIA',k) or k in('GOVERNMENT OF INDIA','CENTRAL GOVERNMENT'): return 'PRESIDENT OF INDIA','President of India (Government of India)'
    if re.match(r'SBI LIFE INS',k): return 'SBI LIFE','SBI Life Insurance'
    if re.match(r'HDFC LIFE INS|HDFC STANDARD LIFE',k): return 'HDFC LIFE','HDFC Life Insurance'
    if re.match(r'ICICI PRU\w* LIFE',k): return 'ICICI PRU LIFE','ICICI Prudential Life Insurance'
    if re.match(r'NEW INDIA ASSURANCE',k): return 'NEW INDIA ASSURANCE','The New India Assurance Company'
    if re.match(r'GENERAL INSURANCE CORPORATION',k): return 'GIC RE','General Insurance Corporation of India'
    if re.match(r'GOVERNMENT PENSION FUND GLOBAL',k): return 'GPFG','Government Pension Fund Global (Norway)'
    if re.match(r'GOVERNMENT OF SINGAPORE',k): return 'GOVERNMENT OF SINGAPORE','Government of Singapore'
    return k,None
ACR='LLP LLC PLC SBI HDFC ICICI UTI LIC NPS DSP HSBC ETF IDBI IFCI UBS BNP GQG AIF II III IV VI VII VIII ODI BV NV SA AG PTE INC USA UK UAE REIT ESOP SICAV JFE GIC DFA MIT MFS JP TPG KKR EPF HUF CPSE PSU NBFC PCC ICAV'.split()
def show(n):
    n=html.unescape(n)
    n=re.sub(r'\s+',' ',n).strip(' .,*-')[:90]
    if n.upper()!=n: return n
    def w(x):
        b=re.sub(r'\W','',x)
        return x if b in ACR or not re.search('[AEIOUY]',b) and len(b)<5 and b not in('LTD','PVT','MR','DR','MRS','SHRI') else ('PVT' in b and x.replace('PVT','Pvt')) or x.capitalize() if not re.match(r'\(',x) else x.title()
    s=' '.join(w(x) for x in n.split(' '));return re.sub(r'\b(Of|And|The|For|In)\b',lambda m:m[0].lower(),s[:1]+s[1:])[:1].upper()+re.sub(r'\b(Of|And|The|For|In)\b',lambda m:m[0].lower(),s)[1:]
NOT=re.compile(r'\b(FAMILY|HUF|KARTA|ESTATE OF|BENEFICIARY|BENEFICIAL|PARTNERS? OF|PARTNERSHIP|PARTNER|ITS PARTNERS|REPRESENTED|JOINTLY|TRUSTEES? OF|ON BEHALF OF|LATE|MR|MRS|SMT|KUMARI|WELFARE|EMPLOYEES?|ESOP)\b')
CORP=re.compile(r'\b(LIMITED|LLP|LLC|INC|INCORPORATED|PLC|CORPORATION|GMBH|PTE|PTY|BHD|B V|N V|S A|S A R L|SARL|S P A|BANK|PRESIDENT OF INDIA|GOVERNMENT|GOVERNOR|MONETARY AUTHORITY)\b|\bNIGAM$')
FUND=re.compile(r'\b(FUND|TRUST|INVESTMENTS?|INVEST|CAPITAL|PORTFOLIO|MASTER|SICAV|PENSION|ETF|INDEX|PCC|ICAV|ODI|UCITS|EQUITY|VENTURES?|ASSET|INSURANCE|ASSURANCE|FINANCE|SUPERANNUATION|RETIREMENT|UNIVERSITY|ENDOWMENT|AIF|SCHEME|VCC|HOLDINGS?)\b')
STRICT=re.compile(r'\b(FUND|SICAV|PENSION|ICAV|UCITS|VCC|RETIREMENT)\b')
def public(k,g):
    """May this holder have a page across companies? Institutions and companies only. When in doubt, no."""
    if g in 'MI': return True
    if NOT.search(k): return False
    if CORP.search(k): return True
    if g=='U': return bool(STRICT.search(k)) or k=='NPS TRUST'
    return g in 'DFG' and bool(FUND.search(k))
def alike(a,b):
    if re.findall(r'\d+|\b(?:I|II|III|IV|V|VI|VII|VIII|IX|X)\b',a)!=re.findall(r'\d+|\b(?:I|II|III|IV|V|VI|VII|VIII|IX|X)\b',b): return False
    x,y=sorted((a,b),key=len)
    return (len(x)>=20 and y.startswith(x)) or (len(x)>11 and difflib.SequenceMatcher(None,a,b).ratio()>=.92)

def guess(n):
    """The September cache has no category, so only names that say what they are get one. U = not known."""
    k=key(n)
    if re.match(r'NPS TRUST|NATIONAL PENSION SYSTEM TRUST',k): return 'D'
    if 'PRESIDENT OF INDIA' in k or k=='GOVERNMENT OF INDIA': return 'G'
    if re.search(r'LIFE INS|INSURANCE|ASSURANCE|^LICI ',k): return 'I'
    if re.search(r'\bFUND\b|TRUSTEE|\bETF\b|SCHEME|NIFTY|SENSEX',k) and not re.search(r'PENSION|NPS|\bAIF\b|ALTERNATIVE|SERIES|VENTURE|PRIVATE EQUITY|ICAV|\bVCC\b|PCC|UCITS|SICAV|PLC|INDIAN|EMERGING MARKET|GLOBAL|MOTHER|PIPE|REAL ESTATE|CREDIT|INFLEXION|OFFSHORE|MAURITIUS|LVF|FUND (I|II|III|IV|V|\d)\b',k) and not re.search(r'\bFUNDS\b\s*[-–]',n.upper()) and any(k.startswith(a) for a,_ in HOUSE): return 'M'
    return 'U'
