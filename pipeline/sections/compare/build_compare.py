"""Builds xdata/compare/peers.json and isin.json from the shared data. Usage: python3 build_compare.py WEB_DIR
peers.json: seg = share of segment revenue by plain topic, gov = government-owned, kind = life or general insurer, splits = splits and bonus issues by ex-date."""
import json,glob,re,sys,os,collections,csv
W=sys.argv[1].rstrip('/');NSE='/home/claude/nse/'
B={}
for f in sorted(glob.glob(W+'/data/c[0-9][0-9].json')): B.update(json.load(open(f)))
# first match wins, so the narrower words come first
T=[('Not a business',r'unalloc|un-alloc|unallocable|eliminat|inter.?segment|^less|^total|discontinued|exceptional|profit|loss|\btax\b|expens|refer|^-?$|share of|allocable'),
('Sugar',r'sugar|cogen|co-gen'),('Alcohol and ethanol',r'distill|distell|ethanol|alcohol|liquor|spirit|\bimfl\b|wine|beer|brewer|potable'),('Tea and coffee',r'\btea\b|coffee|plantation|bought leaf'),
('Life insurance',r'life insurance|participating|annuit|linked|pension'),('Insurance',r'insurance|\bmotor\b|\bmarine\b|\bfire\b|health - '),
('Broking and markets',r'brok|capital market|securities|depositor|equity market'),('Wealth and asset management',r'wealth|asset manag|mutual fund|portfolio manag|investment manag|fund manag'),
('Housing loans',r'housing loan|housing finance|mortgage'),('Treasury',r'treasury'),('Corporate banking',r'corporate.*bank|wholesale.*bank|corporate/'),('Digital banking',r'digital bank'),('Retail banking',r'retail.*bank|bank.*retail'),
('Lending',r'lending|\bloan|financ(e|ing)|vehicle financ|\bnbfc|leasing|microfin|gold loan'),
('Construction and projects',r'energy project|hydrocarbon|\bepc\b|turnkey'),('Solar and wind',r'solar|wind|renewable|green energy|hydro|photovolt'),('Power transmission',r'transmission|power distribution|distribution of (power|electric)'),('Power generation',r'power|electricity|generation|thermal|energy'),
('Oil refining and fuels',r'refin|petro|oil to chem|oil and gas|oil & gas|crude|lubric|\blpg\b|fuel'),('Gas',r'\bgas\b|\blng\b|\bcng\b'),('Coal and mining',r'coal|\bmin(e|es|ing)\b|\bore\b'),
('Aluminium',r'alumin'),('Copper',r'copper'),('Zinc and lead',r'zinc|\blead\b|silver'),('Pipes and tubes',r'pipe|plumb|tube|\bpvc\b'),('Steel and iron',r'steel|\biron\b|alloy|ispat|sponge|billet|forging|casting|foundry'),
('Cement and building materials',r'cement|clinker|concrete|\btile|building (material|product)|ceramic|granite|marble|glass'),('Paints',r'paint|coating'),
('Fertiliser and crop care',r'fertili|crop|agro.?chem|pestic|agri.?input|nutrient|seed'),('Hospitals and tests',r'hospital|health.*(diagnos|pharmacy|serv)|diagnos'),('Medicines',r'pharma|drug|formulation|\bapi\b|\bapis\b|medicin|vaccine|biolog|biosimilar|crams|cdmo|cro\b'),('Hospitals and tests',r'hospital|healthcare serv|health care serv|diagnos|clinic|pharmacy|medical'),
('Chemicals',r'chem|fluor|pigment|dye|carbon|resin|polymer|ingredient|solvent|explosive'),('Plastics and packaging',r'packag|plastic|film|laminat|flexib|container'),('Media',r'newspaper|publish'),('Paper and wood',r'paper|pulp|board|plywood|laminate|\bmdf\b|timber|wood'),
('Textiles',r'textil|yarn|fabric|garment|apparel|cotton|spinning|denim|fibre|fiber|viscose|cloth|weav|home furnish|linen|jute'),
('Cars and bikes',r'automobile|passenger vehic|commercial vehic|two.?wheel|tractor|farm equip|electric vehic|\bcars?\b'),('Vehicle parts',r'auto|tyre|bearing|battery|batteries|braking|mobility'),
('Defence',r'defen[cs]e|aerospace|ship'),('Cables and wires',r'cable|wire'),('Appliances',r'applianc|cooling|air.?condition|consumer dur|lighting|fans?\b|kitchen|consumer electric'),
('Electronics',r'electronic|semiconduct|\bems\b'),('Electrical equipment',r'electrif|electrical|motor|transform|switchgear|automation'),
('Telecom',r'telecom|mobile serv|digital serv|tower|optical|broadband|network|airtel'),('Software and IT services',r'software|information tech|\bit\b|digital|technolog|cloud|saas|data|bfsi|banking, financial|engineering serv|platform|communication, media'),
('Media',r'media|radio|televis|broadcast|film|music|advert|publish|print|content|entertain|event'),('Hotels and travel',r'hotel|hospitality|travel|tour|resort|leisure|restaurant|food serv'),
('Property',r'real.?estate|propert|realty|residential|co-?work|rental|commercial'),('Ports and logistics',r'\bports?\b|logistic|shipping|freight|transport|warehous|supply chain|cargo|express|courier|rail'),
('Airports and roads',r'airport|toll|\broad|highway|\bbot\b|annuity|concession'),('Construction and projects',r'construct|\bepc\b|infra|contract|project|turnkey|civil'),
('Online marketplaces',r'food delivery|quick commerce|e.?commerce|online|marketplace'),('Jewellery and watches',r'jewel|gold|diamond|watch|eyewear|\bgems?\b'),('Shops',r'retail|store|supermarket'),
('Food, tobacco and household goods',r'food|dairy|milk|edible|oils|rice|snack|beverage|bever|grocery|fmcg|nutrition|flour|poultry|agri|feed|seafood|shrimp|cigarette|tobacco|personal care|home care|beauty|consumer'),
('Education',r'educat|school|training|learning|publication|stationery'),('Staffing and support services',r'staff|facility|manpower|security serv|bpo|business process|outsourc'),
('Machinery and engineering',r'machin|engineer|equipment|pump|valve|compressor|industrial|manufactur|tool'),('Trading',r'trading|trade|distribution|export|merchan'),('Investments',r'invest')]
T=[(a,re.compile(b,re.I)) for a,b in T]
IND={r['s']:r['ind'] for r in csv.DictReader(open(W+'/data/stocks.csv'))}
IT={'Information Technology Services','Software - Application','Software - Infrastructure','Consulting Services'}
seg={};miss=collections.Counter()
for s,x in B.items():
    if x.get('type') in('LI','GI'): seg[s]={'Life insurance' if x['type']=='LI' else 'Insurance':100};continue
    if IND[s] in IT and s not in('PAYTM','CCAVENUE','PINELABS'): continue   # these file segments by customer industry, not by what they sell
    c=collections.Counter()
    for n,v in x.get('seg',[]):
        if v<=0: continue
        t=next((a for a,r in T if r.search(n)),None)
        if t=='Not a business': continue
        if not t: miss[n]+=1;continue
        if t=='Vehicle parts' and IND[s]=='Auto Manufacturers': t='Cars and bikes'
        if t=='Power generation' and IND[s]=='Engineering & Construction': t='Construction and projects'
        c[t]+=v
    k=sum(v for n,v in x.get('seg',[]) if v>0 and not T[0][1].search(n)) # unclassified lines stay in the total, so shares are never overstated
    if k>0:
        d={a:round(v/k*100) for a,v in c.most_common(6) if v/k>=.03}
        if d: seg[s]=d
gov=sorted(s for s,x in B.items() if x.get('type')=='BANKING' and any(b>50 and re.search(r'president of india|government of india|govt|governor of|government|central government',a,re.I) and not re.search('singapore|norway|pension',a,re.I) for a,b in x.get('hold',[])))
kind={s:x['type'] for s,x in B.items() if x.get('type') in('LI','GI')}
import datetime as dt
sp=collections.defaultdict(list)
for x in json.load(open(NSE+'ca.json')):
    s=x['symbol'];sub=x['subject']
    if s not in B or x['exDate'] in('-',None): continue
    d=dt.datetime.strptime(x['exDate'].title(),'%d-%b-%Y').date()
    if d>dt.date(2026,12,24): continue
    k=1;m=re.search(r'[Bb]onus\s+(\d+)\s*:\s*(\d+)',sub)
    if m: k*=(int(m[1])+int(m[2]))/int(m[2])
    m=re.search(r'[Ff]rom R[se]\.?\s*([\d.]+).*?[Tt]o R[se]\.?\s*([\d.]+)',sub)
    if m and float(m[2])>0: k*=float(m[1])/float(m[2])
    if k!=1 and [d.isoformat(),round(k,4)] not in sp[s]: sp[s].append([d.isoformat(),round(k,4)])
O=W+'/xdata/compare/';os.makedirs(O,exist_ok=True)
json.dump(dict(built=json.load(open(W+'/data/meta.json'))['built'],seg=seg,gov=gov,kind=kind,splits={s:sorted(v) for s,v in sorted(sp.items())}),open(O+'peers.json','w'),separators=(',',':'),ensure_ascii=False)
json.dump({x['isin']:s for s,x in sorted(B.items()) if x.get('isin')},open(O+'isin.json','w'),separators=(',',':'))
print('segments',len(seg),'gov',len(gov),gov,'kind',kind,'splits',len(sp));print(miss.most_common(60),sum(miss.values()))
