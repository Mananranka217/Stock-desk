#!/usr/bin/env python3
"""Daily filings, deals, results and dates for the Stock desk home page. Needs: pip install requests.
Usage: python3 fetch_home.py WEB_DIR     run it after refresh.py, every weekday evening, only while NSE allows it
Reads  WEB_DIR/data/stocks.csv and the c-shards (earlier quarters). Writes WEB_DIR/xdata/home/:
  feed.json    filings of the last 14 days that matter to a shareholder, by type
  deals.json   bulk and block deals of the last 10 days, without same-day round trips
  results.json newest quarterly results with the same quarter a year earlier
  actions.json dividends, splits, bonuses, buybacks and board meetings still to come
  names.json   earlier company names, for search
A source that fails keeps its old file. Exit code 1 if any source failed. One request at a time. The run ends at the first 401 or 403, keeping every old file."""
import csv,html,io,json,os,re,sys,time,datetime as dt,requests
A=[a for a in sys.argv[1:] if not a.startswith('--')];WEB=A[0].rstrip('/')
OUT=WEB+'/xdata/home/';os.makedirs(OUT,exist_ok=True)
NOW=dt.datetime.now(dt.timezone(dt.timedelta(hours=5.5)));DAY=NOW.date();CR=1e7;bad=[]
S=requests.Session();S.headers.update({'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36','Referer':'https://www.nseindia.com/','Accept':'*/*'})
def get(u):
    for k in range(4):
        try:
            r=S.get(u,timeout=60)
            if r.status_code==200: return r
            if r.status_code in(401,403): sys.exit(f'NSE refused the request ({r.status_code}), so the run stopped')
            if r.status_code==404: return None
        except requests.RequestException: pass
        time.sleep(3*(k+1))
def api(p):
    r=get('https://www.nseindia.com/api/'+p);time.sleep(.4)
    try: return r.json()
    except Exception: return None
F=lambda d:d.strftime('%d-%m-%Y');sp=lambda t:re.sub(r'\s+',' ',html.unescape(html.unescape(t or ''))).strip()
def date(s,f='%d-%b-%Y'):
    try: return dt.datetime.strptime(s.strip().title(),f)
    except Exception: return None
def write(name,rows,least,**more):
    if rows is None or len(rows)<least: bad.append(name);print('kept the old',name,'because',len(rows or []),'rows came back');return
    t=OUT+name+'.tmp'
    with open(t,'w') as fh: json.dump(dict(fetched=NOW.strftime('%Y-%m-%dT%H:%M'),**more,rows=rows),fh,ensure_ascii=False,separators=(',',':'))
    os.replace(t,OUT+name);print(name,len(rows),'rows',os.path.getsize(OUT+name)//1024,'KB')
SY={r['s']:r for r in csv.DictReader(open(WEB+'/data/stocks.csv'))}

# ---------- filings ----------
TYPE=[('orders',r'^Bagging|^Awarding of order'),('ratings',r'^Credit Rating'),('deals',r'^Acquisition|Amalgamation|Scheme of Arrangement|^Demerger|Sale or disposal|Disinvestment|Other Restructuring'),
 ('payouts',r'^Dividend|^Bonus|^Stock split|^Buyback|^Record Date|^Revised Record'),('funds',r'Qualified Institutional|Preferential issue|^Rights Issue|^Issue of Securities|^Offer for sale'),
 ('growth',r'^Capacity addition|^Commencement of commercial|^Product launch|tie up|^Memorandum'),('people',r'^Change in Management|^Resignation|^Change in Auditors|^Change in Director|^Demise'),
 ('trouble',r'^Action\(s\)|Insolvency|^Fraud|Litigation|^Suspension of Trading|^Disruption|^Delisting|^Strikes|^Reasons for Delayed|^Rumour|^News Verification|^Clarification - Financial')]
FALL=dict(orders='New order or contract',ratings='Credit rating update',deals='Update on a deal',payouts='Update for shareholders',funds='Raising money',growth='Business update',people='Change in top people',trouble='Notice from an authority or court')
SAY={'Awarding of order(s)/contract(s)':'Order or contract given out','Amalgamation/Merger':'Update on a merger','Demerger':'Update on a demerger','Sale or disposal':'Sale of a business or asset','Acquisition':'Update on an acquisition','Buyback':'Update on a buyback of shares','Record Date':'Record date set','Bonus':'Update on bonus shares','Change in Auditors':'Change of auditor','Resignation of Statutory Auditor':'The auditor resigned','Corporate Insolvency Resolution Process':'Update on insolvency proceedings','Clarification - Financial Results':'NSE asked questions about the results it filed','Dividend':'Update on a dividend','Stock split':'Update on a share split','Scheme of Arrangement':'Update on a restructuring scheme','Suspension of Trading':'Trading suspension notice','Press Release':'Press release','Demise':'Death of a director or senior manager','Resignation':'A director or senior manager resigned','Resignation of Director/KMP/SMP':'A director or senior manager resigned','Change in Director(s)':'Change of director','Rumour Verification - Regulation 30(11)':'Reply to a news report','News Verification':'Reply to a news report'}
GUESS=[('results',r'financial results? (for|of)|results for the (quarter|period)'),('orders',r'\b(bags|bagged|secures?|secured|wins?|won|receiv\w+)\b.{0,60}\b(orders?|contracts?|project)\b|letter of (award|intent|acceptance)|lowest bidder'),('deals',r'\bacqui(re|res|red|sition)\b|\bmerger\b|\bdemerger\b|share purchase agreement'),('growth',r'commission(s|ed|ing) (of|a|its)|capacity (addition|expansion)|\blaunch(es|ed)?\b|commercial production')]
JUNK=re.compile(r'newspaper|trading window|schedule of|intimation under regulation 7|certificate of interest|insider trading|loss of share|physical shares|postal ballot|esop|esps|employee stock option|scrutini|dematerial|machine readable|frequently asked questions|commercial papers?',re.I)
def words(x):
    t=sp(x['attchmntText']);t=re.sub(r'^.{3,90}? (has|have) (informed|submitted to|intimated) the (Stock )?Exchanges?\s*(about|regarding|that|of|,|a copy of)?\s*','',t,flags=re.I)
    t=re.sub(r'^(this is to (inform|intimate|notify)( you)?( that)?|we (wish|would like) to inform( you)?( that)?|we are pleased to inform.{0,40}? that)\s*','',t,flags=re.I)
    m=re.search(r'titled\W+(.+)',t,re.I);t=(m[1] if m else t).strip(' \'".,-:');t=re.sub(r'^(press release|press note)\W*','',t,flags=re.I);t=re.sub(r'^(the )?Board of Directors at its meeting held on [A-Z]\w+ \d+, \d{4},? ','Board ',t);t=t[:1].upper()+t[1:]
    if re.search(r'please find|pursuant to|under regulation|regulation 30|^in continuation|^intimation$|^announcement$|^enclosed|^as per nse|^disclosure under',t[:75],re.I): return ''
    t=re.sub(r'^titled\W+','',t,flags=re.I)
    plain=lambda s:re.sub(r'\W','',s).lower()
    return '' if len(t)<16 or plain(t) in plain(x['desc']) or plain(x['desc']) in plain(t)[:len(plain(x['desc']))+12] and len(t)<len(x['desc'])+16 else t if len(t)<=130 else t[:130].rsplit(' ',1)[0]+'…'
def feed():
    L=[];d=DAY-dt.timedelta(13)
    while d<=DAY:
        e=min(d+dt.timedelta(3),DAY);x=api(f'corporate-announcements?index=equities&from_date={F(d)}&to_date={F(e)}')
        if not isinstance(x,list): return None
        L+=x;d=e+dt.timedelta(1)
    out=[];seen=set()
    for x in sorted(L,key=lambda x:x['sort_date'],reverse=True):
        s,desc,u,t=x['symbol'],x['desc'] or '',x['attchmntFile'] or '',x['attchmntText'] or ''
        if s not in SY or not u.startswith('https://nsearchives.nseindia.') or JUNK.search(t): continue
        k=next((k for k,r in TYPE if re.search(r,desc,re.I)),None);w=words(x)
        if desc=='Outcome of Board Meeting' and re.search(r'financial results?',t,re.I): k='results'
        if not k and desc in('Press Release','Updates','General Updates','Outcome of Board Meeting','Agreements'):
            k=next((k for k,r in GUESS if re.search(r,t,re.I)),None) or('press' if desc=='Press Release' else None)
        if not k: continue
        if k=='results':
            if re.search('presentation',t,re.I): continue
            m=re.search(r'ended (?:on )?([A-Z][a-z]+ \d+, \d{4}|\d+-[A-Z][a-z]+-\d{4})',t);w=('Corrected results' if re.search('revised|corrigend',t,re.I) else 'Results')+(' for the period ended '+m[1].replace('-',' ') if m else ' filed')
        w=re.sub(r'^Bagging/Receiving of orders/contracts\W*','',w);w=w[:1].upper()+w[1:]
        w=w or SAY.get(desc) or FALL.get(k) or ('Quarterly results filed' if k=='results' else desc)
        key=(s,k,x['sort_date'][:10],w)
        if key in seen: continue
        seen.add(key);out.append([x['sort_date'][:16].replace(' ','T'),s,k,w,u.split('/corporate/',1)[-1] if '/corporate/' in u and u.startswith('https://nsearchives.nseindia.in/') else u])
    return out
write('feed.json',feed(),50,base='https://nsearchives.nseindia.in/corporate/')

# ---------- bulk and block deals ----------
def deals():
    B={};ok=0
    for i in range(10):
        d=DAY-dt.timedelta(i)
        if d.weekday()>4: continue
        for t in('bulk_deals','block_deals'):
            z=api(f'historicalOR/bulk-block-short-deals?optionType={t}&from={F(d)}&to={F(d)}')
            if not isinstance(z,dict): continue
            ok+=1
            for x in z.get('data') or []:
                if x['BD_SYMBOL'] not in SY: continue
                q=float(x['BD_QTY_TRD']);p=float(x['BD_TP_WATP']);iso=date(x['BD_DT_DATE']).date().isoformat();n=sp(x['BD_CLIENT_NAME']).title()[:56]
                r=B.setdefault((x['BD_SYMBOL'],iso,n,t[1]=='u'),{'Buy':[0,0],'Sell':[0,0]})['Buy' if x['BD_BUY_SELL'].upper().startswith('B') else 'Sell'];r[0]+=q;r[1]+=q*p
    if ok<6: return None
    out=[];trips=0
    for (s,iso,n,bulk),v in B.items():
        b,c=v['Buy'],v['Sell']
        if b[0] and c[0] and min(b[0],c[0])>.9*max(b[0],c[0]): trips+=1;continue
        for side,(q,a) in v.items():
            if q: out.append([s,iso,n,'Bulk' if bulk else 'Block',side,int(q),round(a/q,2),round(a/CR,1)])
    # the same trade can be reported on both lists; keep the block deal
    one={}
    for r in sorted(out,key=lambda r:r[3]=='Bulk'): one.setdefault((r[0],r[1],r[2],r[4],r[5]),r)
    print('reported twice:',len(out)-len(one));out=list(one.values())
    print('same-day round trips left out:',trips);return sorted(out,key=lambda r:(r[1],r[7]),reverse=True)
write('deals.json',deals(),10)

# ---------- latest results ----------
FACT=re.compile(r'<[\w-]+:(\w+) [^>]*?contextRef="OneD"[^>]*>([^<]*)<');SH={}
def quarters(s):
    h=f'{sum(ord(c)*(i+1) for i,c in enumerate(s))%30:02d}'
    if h not in SH: SH[h]=json.load(open(f'{WEB}/data/c{h}.json'))
    return SH[h].get(s) or {}
def read(u):
    """[sales, owners' profit, profit without one-offs] in Rs crore, by the same rules as build.py"""
    r=get(u);time.sleep(.3)
    if not r: return None
    f={}
    for k,v in FACT.findall(r.text):
        if re.fullmatch(r'-?\d+(\.\d*)?|-?\.\d+',v.strip()): f.setdefault(k,float(v))
    g=lambda *ks:next((f[k] for k in ks if f.get(k)),0.0 if any(k in f for k in ks) else None)
    if 'InterestExpended' in f: rev,np,own,exc=g('InterestEarned'),g('ProfitLossAfterTaxesMinorityInterestAndShareOfProfitLossOfAssociates','ProfitLossForThePeriod'),None,g('ExceptionalItems')
    elif 'NetPremiumWritten' in f or 'ProfitLossAfterTaxAndExtraordinaryItems' in f: rev,np,own,exc=g('NetPremiumIncome','PremiumEarned','NetPremiumWritten'),g('ProfitLossAfterTaxAndExtraordinaryItems','ProfitLossAfterTax'),None,None
    else: rev,np,own,exc=g('RevenueFromOperations','Income'),g('ProfitLossForPeriod','ProfitLossForPeriodFromContinuingOperations'),g('ProfitOrLossAttributableToOwnersOfParent'),g('ExceptionalItemsBeforeTax')
    if np is None or rev is None: return None
    own=own or np;k=own/np if np and 0<own/np<=1.2 else 1
    return [round(v/CR,1) for v in(rev,own,own-.75*(exc or 0)*k)]
def results():
    m=DAY.month;y=DAY.year-(m<4);qe=dt.date(y,{0:12,1:3,2:6,3:9}[(m-1)//3],{0:31,1:31,2:30,3:30}[(m-1)//3]) if m>3 else dt.date(DAY.year-1,12,31)
    prev={12:(9,30,0),9:(6,30,0),6:(3,31,0),3:(12,31,1)}[qe.month];pe=dt.date(qe.year-prev[2],prev[0],prev[1]);L={}
    for q in(pe,qe):
        z=api(f"integrated-filing-results?index=equities&period_ended={q.strftime('%d-%b-%Y')}&type=Integrated%20Filing-%20Financials&page=1&size=6000")
        if not isinstance(z,dict): return None
        for x in z.get('data') or []:
            d=date(x['creation_Date'],'%d-%b-%Y %H:%M:%S')
            if x['symbol'] not in SY or not d: continue
            r=L.setdefault((x['symbol'],q),{});b=r.setdefault(x['consolidated'],[]);b.append((d,x['type_Sub']!='Revision',x['xbrl']))
    out=[]
    for (s,q),r in L.items():
        first=min(d for b in r.values() for d,_,_ in b)
        if any(o for b in r.values() for _,o,_ in b) or q==qe: out.append([first,s,q,r])
    out.sort(key=lambda x:x[0],reverse=True);rows=[];asked=0
    for first,s,q,r in out[:420]:
        c=quarters(s);a,b=q.strftime('%b %Y'),f"{q.strftime('%b')} {q.year-1}";Q=c.get('q') or {};pick=lambda v:v and [v.get('rev'),v.get('own'),v.get('adj')]
        basis=c.get('basis') if c.get('basis') in r else 'Consolidated' if 'Consolidated' in r else 'Standalone';now=pick(Q.get(a));old=pick(Q.get(b)) if basis==c.get('basis') else None
        if not now and asked<150: asked+=1;now=read(max(r[basis])[2])
        if now: rows.append([first.strftime('%Y-%m-%d'),s,a,*now,*(old or [None]*3),basis[0]])
    print('results read straight from filings:',asked);return rows
write('results.json',results(),50,columns=['filed','symbol','quarter','sales','profit','profit without one-offs','sales a year ago','profit a year ago','without one-offs a year ago','basis'])

# ---------- dates to come ----------
def actions():
    end=DAY+dt.timedelta(75);a=api(f'corporates-corporateActions?index=equities&from_date={F(DAY)}&to_date={F(end)}');b=api(f'corporate-board-meetings?index=equities&from_date={F(DAY)}&to_date={F(end)}')
    if not isinstance(a,list) or not isinstance(b,list): return None
    out={}
    for x in a:
        d=date(x['exDate'] or '')
        if not d or x['symbol'] not in SY or x['series'] not in('EQ','BE','BZ'): continue
        t=sp(x['subject']);k=next((k for k,r in(('Split','split|sub-division'),('Bonus','bonus'),('Buyback','buy ?back'),('Rights','rights'),('Dividend','dividend'),('Demerger','demerger|spin')) if re.search(r,t,re.I)),None)
        if k: out[(d.date().isoformat(),x['symbol'],k)]=t[:110]
    # a newer notice for the same company and purpose replaces an older date
    N={}
    for x in sorted(b,key=lambda x:date(x['bm_timestamp'],'%d-%b-%Y %H:%M:%S') or dt.datetime.min):
        d=date(x['bm_date'] or '')
        if d and x['bm_symbol'] in SY: N.setdefault(x['bm_symbol'],[]).append((d.date().isoformat(),x['bm_purpose'] or '',sp(x['bm_desc'])))
    for s,L in N.items():
        for d,p,t in L:
            ks=[k for k,r in(('Results','financial result'),('Dividend meeting','dividend'),('Buyback meeting','buy ?back'),('Bonus meeting','bonus'),('Split meeting','split|sub-division'),('Fund raising meeting','fund ?raising|raising of funds')) if re.search(r,p if p!='Board Meeting Intimation' else t,re.I)]
            for k in ks: out.setdefault((d,s,k),'')
    return [[d,s,k,t] for (d,s,k),t in sorted(out.items()) if d>=DAY.isoformat()]
write('actions.json',actions(),3)

# ---------- earlier names ----------
def names():
    g=lambda f:get('https://nsearchives.nseindia.com/content/equities/'+f);a,b=g('namechange.csv'),g('symbolchange.csv')
    if not a: return None
    new={}
    for r in csv.reader(io.StringIO(b.text if b else '')):
        if len(r)>3: new[r[1].strip()]=r[2].strip()
    out={}
    for r in csv.reader(io.StringIO(a.text)):
        if len(r)<3: continue
        s=r[0].strip()
        for _ in range(4): s=s if s in SY else new.get(s,s)
        o=re.sub(r'\s+(Limited|Ltd\.?|Co\.? Ltd\.?)$','',sp(r[1]),flags=re.I)
        if s in SY and re.sub(r'\W','',o).lower() not in re.sub(r'\W','',SY[s]['n']).lower() and o not in out.setdefault(s,[]): out[s].append(o)
    return {s:v for s,v in out.items() if v}
write('names.json',names(),200)
sys.exit(1 if bad else 0)
