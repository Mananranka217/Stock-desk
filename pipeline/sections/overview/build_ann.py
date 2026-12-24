"""Year of price-relevant filings and deals per company -> raw/ev.json. Rows: [date, hhmm, kind, text, file]"""
import json,glob,re,csv,html,collections,datetime as dt
R='/home/claude/work/overview/raw/';W='/home/claude/work/overview/web/data/';N='/home/claude/nse/'
P={r['s']:float(r['tov'] or 0) for r in csv.DictReader(open(W+'prices.csv'))};MIN=1
B='https://nsearchives.nseindia.in/corporate/'
QE={'Dec 2025':(2025,12),'Mar 2026':(2026,3),'Jun 2026':(2026,6),'Sep 2026':(2026,9)}
KIND=[ # first match on the exchange's own category wins: (pattern, kind, weight)
('^(News Verification|Rumour)','news',8),('Merger|Scheme of Arr|Demerger|Restructuring','merger',8),('Fraud|Default|Insolvency|Forensic|Delay/default|Rescission|Initiation of For','trouble',8),
('^Acquisition','deal',7),('Sale or disposal|Disinvestment','sale',7),('Bagging|Awarding','order',7),('Buyback|Buy Back|^Bonus|Stock split','capital',7),('Qualified Inst|^Rights|Preferential|Offer for sale|Open Offer|Issue of Sec','money',7),
(r'Action\(s\)|Litigation','legal',6),('Granting|licen','licence',6),('Monthly Business','update',6),('commercial production|Capacity|Closure of op|Disruption|Strikes','plant',5),('^Credit Rating','rating',4),('^Dividend','dividend',4),
('Agreement|Memorandum|tie up|Product launch|new line','agreement',5),('^Resignation of Stat','people',5),('Resignation|Change in Management|Appointment|Cessation|Change in Director|Demise|Retirement','people',5),
('^Press Release','press',5),('^(General Updates|Updates|Disclosure of material|Others)$','other',3)]
KIND=[(re.compile(a,re.I),b,c) for a,b,c in KIND]
SKIP=re.compile(r'schedule of|audio|video record|transcript|trading window|newspaper|machine read|legible|book closure|record date|postal ballot|annual general|\bAGM\b|\bEGM\b|e-voting|annual report|KYC|physical share|dematerial|RTA\b|registrar|share transfer|structured digital|certificate|compliance|corrigendum|loss of share|duplicate share|ESOP|ESOS|stock option|stock unit|employee stock|allotment of (commercial|equity shares pursuant to exercise)|commercial paper|redemption of|interest payment|payment of interest|notice of (the )?(board|post|annual|extra)|investor (meet|present|conference)|analyst|cost auditor|secretarial audit|internal audit|re-?constitution|reg(ulation)?\.? ?(7|29|31|74|40|8|10|39|24|44|46|32|76|55|50|57)\b|SAST|insider trading|web ?link|website|shareholder communic|letter to (the )?shareholder|tax deduct|TDS|unclaimed|IEPF|monitoring agency|deviation|KMP for the purpose|authori[sz]ed? (person|KMP|key)|address|e-?mail|address|credit (of|confirm)|closure of trading|sustainab|BRSR|scrutini[sz]er|voting result|proceedings|reminder|clarification sought|material subsidiary policy|disclosures? of related|related party|fine[s]? levied|board comments',re.I)
TOP=re.compile(r'\b(MD|CEO|CFO|Managing Director|Chief Executive|Chief Financial|Chairman|Chairperson|Promoter|Statutory Auditor)\b',re.I)
LOW=re.compile(r'independent director|company secretary|compliance officer|nominee director',re.I)
GEN=re.compile(r'^(general updates?|updates?|others?|disclosure of material issue|press release\.?|intimation|regulation 30|disclosure|announcement|acquisition|outcome.*|.{0,40}regulation 30.{0,170}|.*listing obligations.{0,60}|w\.?r\.?t.*|\d+\w* meeting.*|by .{3,60} court|s on .*)$',re.I)
NAME=dict(news='Reply to the exchange about a news report',merger='Merger or scheme of arrangement',trouble='Default, fraud or insolvency notice',deal='Acquisition',sale='Sale of a business or stake',order='New order or contract',capital='Buyback, bonus or split',money='Raising money or a share sale',legal='Regulator or court action',licence='Licence or regulatory approval',update='Monthly business update',plant='Plant or capacity update',rating='Credit rating',dividend='Dividend',agreement='Agreement or tie-up',people='Change in top management',press='Press release',other='Company update')
def clean(x,k):
    t=re.sub(r'\s+',' ',html.unescape(x['attchmntText'] or '')).replace('�',' ').strip()
    if k=='news':
        m=re.search(r'(?:captioned|titled|regarding)\W+(.+?)(?:\.\s+The [Rr]esponse|\.\.|$)',t);return 'Asked about a news report: '+m[1].strip(' "\'.')[:120] if m and 'sought clar' in t else NAME['news']
    t=re.sub(r'^(please find |we |pursuant to regulation 30[^,]*, ?[^,]*,? ?\d*,? ?)','',t,flags=re.I)
    t=re.sub(r'^.{3,90}? (has|have) (informed|submitted to|intimated)( the Exchanges?)?\s*(about|regarding|that|of|,|a copy of)?\s*','',t,flags=re.I).strip(" '\"")
    if re.search(r'offer for sale|\bOFS\b',t,re.I): return 'Offer for sale of shares by a large holder'
    m=re.search(r"\btitled\W+(.+)",t);t=m[1] if m else t
    t=re.sub(r"^((a )?press release|media release|disclosure|intimation|update)\s*(dated [\w ,]+?\d{4},?)?(under|pursuant to)?\s*(regulation 30[^-:]*?(20\d\d))?\W*(of|about|regarding|on|for|-)?\s*",'',t,flags=re.I).strip(" '\".-:")
    t=re.sub(r'^(general updates?( -)? ?(outcome of board meeting)?|bagging/receiving of orders/contracts|awarding of orders?/contracts?|acquisition(?= ?-)|action\(s\) [\w ]*?(passed)|updates?(?= ?-)|(the )?(disclosures? |intimation )?(under |pursuant to )?reg(ulation)?\.? 30.{0,60}?(\(LODR\) ?Regulations|listing obligations.{0,50}?regulations|regulations)?,? ?(20\d\d|sebi listing regulations \)|$))[ ,\-:.()]*','',t,flags=re.I).strip(" '\".-:(") 
    t=re.sub(r'^(receipt of|the|exchange regarding|company has( has)?) (?=[a-z])','',t,flags=re.I)
    t=t[:1].upper()+t[1:]
    if len(t)<14 or GEN.match(t) or t.lower() in x['desc'].lower() or x['desc'].lower()==t.lower().rstrip('.'): return NAME[k]
    return t if len(t)<=120 else t[:120].rsplit(' ',1)[0]+'…'
FLUFF=re.compile(r'\bESG\b|to announce|recogni[sz]ed|award(s|ed)? (?!an? (order|contract)|a contract|an international)|great place|best (bank|employer|brand|workplace)|brand ambassador|foundation (day|stone)|library|inaugurat|celebrat|sponsor|ranked|ranks|leader in|positioned as|most ethical|CSR|independent director|senior management|\bSMP\b|guarantee|surety|incorporat|name change|change in name|UDIN|report of auditors|fact sheet|presentation|20-F|sub-division certificate|newspaper|to be held|board meeting (scheduled|intimation)|campaign|festiv|deduction|dedection|regulation 36|demat report|investment in (its |the )?wholly|further investment in|branches|closing bell|notice to the shareholders|plant visit|official x|refund of|group structure|status -|charge required',re.I)
UP=[(r'\b(order|orders|contract)\b.*(win|bag|secur|receiv|award|worth|valued|Rs|₹|million|crore)|(win|bag|secur|receiv|award)\w*\b.*\b(order|orders|contract)\b','order'),(r'red herring|\bIPO\b|public offer','money'),(r'(SEBI|CCI|competition commission|NCLT|RBI|exchange|government|regulator)\W+(\w+\W+)?approval|approval (from|of) (the )?(SEBI|CCI|RBI|competition)|receives? approval','licence'),(r'transaction charges|tariff|price (increase|hike|revision)|excise|import duty','update'),(r'USFDA|US FDA|\bFDA\b|\bEIR\b|Form 483|in-principle|RBI (approval|licen)|licen[sc]e|ANDA','licence'),(r'to acquire|acquisition of|acquires|takeover','deal'),(r'NCLT|amalgamat|demerg|scheme of arr|merger','merger'),(r'business update|provisional|sales (volume|for)|for the month|quarterly update|operational update|turnover|disbursement','update'),(r'block (deal|trade|market)|QIP|qualified inst|preferential|fund ?rais|rights issue|offer for sale|stake','money'),(r'media report|news (item|report|article)|market rumou?r|price (movement|volatil)','news'),(r'fire\b|accident|strike|shutdown|flood|shut ?down','plant'),(r'commercial (production|operation)|commissioning|commissioned|new plant|capacity','plant'),(r'court|tribunal|SEBI order|penalty|show cause|\\bsearch\\b|\\braid\\b|arbitra','legal')]
UP=[(re.compile(a,re.I),b) for a,b in UP]
A={}
for f in sorted(glob.glob(R+'ann/*')):
    for a in json.load(open(f)):
        if P.get(a['symbol'],0)>=MIN: A[a['seq_id']]=a
L=sorted(A.values(),key=lambda a:a['sort_date']);print('announcements for covered companies',len(L))
by=collections.defaultdict(list)
for a in L: by[a['symbol']].append(a)
# result dates
def key(x): return dt.datetime.strptime(x['creation_Date'],'%d-%b-%Y %H:%M:%S')
LD=collections.defaultdict(dict)
for f,q in(('31-Dec-2025','Dec 2025'),('31-Mar-2026','Mar 2026'),('30-Jun-2026','Jun 2026'),('30-Sep-2026','Sep 2026')):
    j=json.load(open(N+f'L_{f}.json'));j=j if isinstance(j,list) else j['data']
    for x in j:
        k=key(x);s=x['symbol'];LD[s][q]=min(LD[s].get(q,k),k)
MO=dict(dec=12,mar=3,jun=6,sep=9,december=12,march=3,june=6,september=9)
# sessions near a move of 3% or more: the only dates for which untitled notices are kept
BIGD=collections.defaultdict(set)
for l in open(N+'px.jsonl'):
    s,z=json.loads(l)
    if not z or s not in by: continue
    z=[(f'{x[0][:4]}-{x[0][4:6]}-{x[0][6:]}',x[4]) for x in z['p'][-264:]]
    for i in range(1,len(z)):
        if z[i-1][1] and abs(z[i][1]/z[i-1][1]-1)>=.03:
            a=dt.date.fromisoformat(z[i-1][0]);b=dt.date.fromisoformat(z[min(i+1,len(z)-1)][0])
            while a<=b: BIGD[s].add(str(a));a+=dt.timedelta(1)
EV={};st=collections.Counter()
for s in by:
    rows=[];used=set();res={}
    for q,(y,m) in QE.items():
        end=dt.datetime(y,m,28);f=LD[s].get(q);c=[]
        for a in by[s]:
            t=dt.datetime.fromisoformat(a['sort_date'])
            if not dt.timedelta(3)<t-end<dt.timedelta(130 if f is None else (f-end).days+3): continue
            x=a['attchmntText'] or ''
            if a['desc'] not in('Outcome of Board Meeting','Press Release','Integrated Filing- Financial','Updates','General Updates'): continue
            if re.search('newspaper|machine|legible|clarif|schedule|to be held|postpone|intimation of board|monitoring',x,re.I): continue
            p=re.search(r'(?:period|quarter|year|months?)[^.]{0,60}? ended\W{0,3}(?:on )?(?:(\d{1,2})\w{0,2} )?([A-Za-z]+)\W+(?:(\d{1,2})\w{0,2}\W+)?(\d{4})',x,re.I)
            hit=re.search('financial result',x,re.I) and p and MO.get(p[2].lower())==m and int(p[4])==y
            near=a['desc']=='Outcome of Board Meeting' and f and -dt.timedelta(hours=40)<t-f<dt.timedelta(hours=3) and not(p and MO.get(p[2].lower())!=m)
            if hit or near: c.append(a)
        if c: a=min(c,key=lambda a:a['sort_date']);res[q]=1;used.add(a['seq_id']);rows.append([a['sort_date'][:10],int(a['sort_date'][11:13]+a['sort_date'][14:16]),'results',q,(a['attchmntFile'] or '').replace(B,'')]);st['results from board outcome']+=1
        elif f: rows.append([f.strftime('%Y-%m-%d'),f.hour*100+f.minute,'results',q,'']);st['results from filing list only']+=1
    rd={r[0] for r in rows};rd2=rd|{str(dt.date.fromisoformat(d)+dt.timedelta(1)) for d in rd};seen=set()
    for a in by[s]:
        if a['seq_id'] in used: continue
        x=a['attchmntText'] or '';d=a['desc'];k=next(((b,c) for p,b,c in KIND if p.search(d)),None)
        if not k and d=='Outcome of Board Meeting': k=('board',0)
        if not k or not ((a['attchmntFile'] or '').startswith('https') or k[0]=='news'): continue
        k,w=k
        if k!='news' and SKIP.search(x): st['skipped as routine']+=1;continue
        if k=='legal' and re.search(r'GST|goods and services? tax|income.tax|tax (demand|order|authorit)|assessment|customs|penalty of Rs|commercial tax|state tax',x,re.I): st['skipped small tax orders']+=1;continue
        if k=='people' and (LOW.search(x) or not TOP.search(x)): continue
        if a['sort_date'][:10] in rd and k in('dividend','press','other','people') : 
            if k!='people': continue
        if re.search('financial result|unaudited|audited|earnings',x,re.I) and k in('press','other'): continue
        if k in('deal','sale','other','press','agreement') and FLUFF.search(x): st['skipped publicity and group housekeeping']+=1;continue
        if k in('press','other','sale'): k=next((b for p,b in UP if p.search(x)),k)
        if k in('merger','capital','money') and re.search(r'step.?down|wholly.owned|rights issue.*partly|partly paid',x,re.I) and not re.search('scheme|buyback',x,re.I): k='other'
        if k=='order' and re.search('order book',x,re.I) and a['sort_date'][:10] in rd2: continue
        if k=='rating' and re.search('reaffirm|ESG',x,re.I): continue
        if k=='board':
            if a['sort_date'][:10] in rd2 or FLUFF.search(x) or re.search('audit|financial result',x,re.I): continue
            t='Outcome of a board meeting';k='blank'
        else: t=clean(a,k)
        if k in('other','press') and (t==NAME[k] or len(t)<14 or re.search('listing obligations',t,re.I)): t='Company update';k='blank'
        if k=='blank' and a['sort_date'][:10] not in BIGD[s]: continue
        if k=='other' and len(t)<25: continue
        z=(a['sort_date'][:10],k)
        if z in seen: continue
        seen.add(z);f=a['attchmntFile'] if (a['attchmntFile'] or '').startswith('https') else '';rows.append([a['sort_date'][:10],int(a['sort_date'][11:13]+a['sort_date'][14:16]),k,t,f.replace(B,'')]);st[k]+=1
    EV[s]=sorted(rows,key=lambda r:(r[0],r[1]))
# deals: net position of each client on each day; day traders who buy and sell the same shares are left out
D=collections.defaultdict(dict);MC={r['s']:float(r['sh'] or 0) for r in csv.DictReader(open(W+'stocks.csv'))}
seen=set()
for f in sorted(glob.glob(R+'deals/*'))+[N+'DEALS.json']:   # the exchange returns at most 70 rows a request, so neither source is complete
    for x in json.load(open(f)):
        s=x['BD_SYMBOL']
        if s not in EV: continue
        d=dt.datetime.strptime(x['BD_DT_DATE'].title(),'%d-%b-%Y').date().isoformat();k='bulk' if 'bulk' in (x.get('k') or f) else 'block';c=re.sub(r'\s+',' ',x['BD_CLIENT_NAME']).strip().title()[:48];q=float(x['BD_QTY_TRD']);p=float(x['BD_TP_WATP']);sd=1 if x['BD_BUY_SELL'].upper().startswith('B') else -1
        u=(s,d,c,sd,q,p)
        if u in seen: continue
        seen.add(u);z=D[s].setdefault((d,c),[0,0,0,k]);z[0]+=sd*q;z[1]+=q;z[2]+=q*p
DL={}
for s,v in D.items():
    by_=collections.defaultdict(list)
    for (d,c),(net,g,val,k) in v.items():
        if abs(net)<.6*g: st['two-way traders left out']+=1;continue
        cr=round(abs(net)*val/g/1e7,1);pc=abs(net)/1e7/MC[s]*100 if MC.get(s) else 0
        if cr>=2: by_[d].append([d,k,c,1 if net>0 else -1,cr,round(pc,2)])
    r=[]
    for d,a in by_.items(): r+=sorted(a,key=lambda z:-z[4])[:4]
    if r: DL[s]=sorted(r)
json.dump(dict(ev=EV,deals=DL),open(R+'ev.json','w'),ensure_ascii=False,separators=(',',':'))
print(st);print('companies',len(EV),'rows',sum(map(len,EV.values())),'deal rows',sum(map(len,DL.values())),'bytes ev',len(json.dumps(EV,ensure_ascii=False,separators=(',',':')).encode()),'deals',len(json.dumps(DL,separators=(',',':'))))
