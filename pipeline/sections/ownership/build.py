"""Builds web/xdata/ownership from raw/. Usage: python3 build.py [hist] [trades] [filings] [calls]"""
import json,re,sys,os,glob,collections,csv,html,gzip,base64,datetime as dt
from names import *
from fetch import Q,order
OUT='web/xdata/ownership/';os.makedirs(OUT+'call',exist_ok=True)
SY=order();SYS=set(SY);hsh=lambda s:'%02d'%(sum(ord(c)*(i+1) for i,c in enumerate(s))%30)
meta=json.load(open('stats.json')) if os.path.exists('stats.json') else {}
def put(f,d): open(OUT+f,'w').write(json.dumps(d,separators=(',',':'),ensure_ascii=False))
def shards(p,D,pack=False):
    S=collections.defaultdict(dict)
    for s,v in D.items(): S[hsh(s)][s]=v
    for i in range(30):
        x=S['%02d'%i];put(f'{p}{i:02d}.json',{'z':base64.b64encode(gzip.compress(json.dumps(x,separators=(',',':'),ensure_ascii=False).encode(),9,mtime=0)).decode()} if pack else x)
    return sum(os.path.getsize(OUT+f'{p}{i:02d}.json') for i in range(30))
r2=lambda v:None if v is None else round(v,2)
iso=lambda s:dt.datetime.strptime(s[:11].title(),'%d-%b-%Y').date().isoformat()
def num(v):
    try: return float(str(v).strip())
    except (TypeError,ValueError): return None

def PLG(p,tot): return r2(min(100,(p or 0)*(1 if tot>5000 else 100)))
def hist():
    R={}
    for l in open('raw/shpx.jsonl'):
        try: d=json.loads(l)
        except ValueError: continue
        if 'err' not in d: R[tuple(d['k'])]=d
    D={};inv={};cnt=collections.Counter();bad=[]
    PL=collections.defaultdict(dict)   # promoter share from NSE's list, all 12 quarters
    for i,x in enumerate(Q):
        for y in json.load(open(f'raw/shp_{x}.json')):
            if y['date']==x and num(y['pr_and_prgrp']) is not None and num(y['public_val']) is not None and 99<=num(y['pr_and_prgrp'])+num(y['public_val'])<=100.1: PL[y['symbol']][i]=num(y['pr_and_prgrp'])
    OL=collections.defaultdict(dict)   # shared cache: up to 5 quarters, holder names for September 2026 only, no category
    for l in open('/home/claude/nse/own.jsonl'):
        y=json.loads(l)
        if 'err' not in y and y['q'] in Q and (y.get('tot') or 0)>50: OL[y['s']][Q.index(y['q'])]=y
    for s in SY:
        q=[R.get((s,x)) for x in Q]
        if not any(q) and s not in OL and s not in PL: continue
        V=[]
        for i,x in enumerate(q):
            if not x:
                y=OL[s].get(i)
                if y:
                    f=100/y['tot'];z=[(y[k] or 0)*f for k in('prom','fii','mf','dii','gov')];p=num(y['pl'][1]) if y.get('pl') else 0
                    if sum(z)-z[2]<=100.3:
                        V.append([r2(z[0]),r2(z[1]),r2(z[2]),None,r2(max(0,z[3]-z[2])),r2(z[4]),None,int(num(y['n'])) if num(y['n']) else None,PLG(p,y['tot'])]);cnt['cache quarters']+=1;continue
                V.append([PL[s][i]] if i in PL[s] else None)
                if i in PL[s]: cnt['promoter only quarters']+=1
                continue
            c={k.lower():v for k,v in x['c'].items()};g=lambda k:c.get(k.lower(),0) or 0
            pr,fi,mf,ins,di,gv=g('ShareholdingOfPromoterAndPromoterGroup'),g('InstitutionsForeign'),g('MutualFundsOrUTI'),g('InsuranceCompanies'),g('InstitutionsDomestic'),c.get('governments',c.get('goverments',0)) or 0
            small=g('ResidentIndividualShareholdersHoldingNominalShareCapitalUpToRsTwoLakh')
            p=x['pl'];v=num(p.get('EncumberedSharesHeldAsPercentageOfTotalNumberOfShares') or p.get('PledgedOrEncumberedSharesHeldAsPercentageOfTotalNumberOfShares') or p.get('EncumberedShareUnderPledgedAsPercentageOfTotalNumberOfShares') or 0) or 0
            pub=100-pr-fi-di-gv
            if pub<-.2 or pr>100.1: bad.append((s,x['k'][1],pr,fi,di,gv));V.append(None);continue
            V.append([r2(pr),r2(fi),r2(mf),r2(ins),r2(max(0,di-mf-ins)),r2(gv),r2(small),int(num(x['n'])) if num(x['n']) else None,r2(min(100,v*100/x['tot']))])
        if not any(V): continue
        # named holders, one row each
        H={}
        for i,x in enumerate(q):
            y=OL[s].get(i) if not x else None
            if (not x and not(y and y.get('h'))) or not V[i]: continue
            for c,n,v in x['h'] if x else [('?',n,v*100/y['tot']) for n,v in y['h'] if v*100/y['tot']>=.05]:
                g=group(c) if x else guess(n)
                if g in 'XU' and GENERIC.match(re.sub(r'\s+',' ',n).strip()) or GENERIC.match(n.strip()) or len(key(n))<4: continue
                k,nm=canon(n,g);h=H.setdefault((g if g=='P' else 'x',k),{'g':g,'n':nm or show(n),'fx':bool(nm),'a':[],'v':{}})
                h['v'][i]=h['v'].get(i,0)+v
                if n not in h['a']: h['a'].append(n)
        # the same holder spelled two ways never appears twice in one quarter: join those
        K=sorted(H,key=lambda k:min(H[k]['v']))
        for a in list(K):
            if a not in H: continue
            for b in list(K):
                if b==a or b not in H or a not in H or b[0]!=a[0] or H[a]['g']!=H[b]['g'] or set(H[a]['v'])&set(H[b]['v']): continue
                if alike(a[1],b[1]): H[a]['v'].update(H[b]['v']);H[a]['a']+=H[b]['a'];del H[b]
        rows=[]
        for (z,k),h in H.items():
            top=max(h['v'].values())
            if h['g']!='P':
                h['v']={i:v for i,v in h['v'].items() if v>=.995}
                if not h['v']: continue
            elif top<.1: continue
            rows.append((k,h))
        rows.sort(key=lambda r:(r[1]['g']!='P',-(r[1]['v'].get(0,0)),-max(r[1]['v'].values())))
        P=[r for r in rows if r[1]['g']=='P'];O=[r for r in rows if r[1]['g']!='P'];cutp=max(0,len(P)-15)
        last=next((i for i in range(len(Q)-1,-1,-1) if V[i]),0)+1
        arr=lambda h:[r2(h['v'][i]) if i in h['v'] else None for i in range(last)]
        D[s]=dict(v=V[:last],h=[[h['n'],h['g'],arr(h),k if max(h['v'].values())>=.995 and public(k,h['g']) else ''] for k,h in P[:15]+O[:45]],u=[x['u'].replace('https://nsearchives.nseindia.in/corporate/','') if x else None for x in q[:last]])
        if cutp: D[s]['p']=cutp
        full=sum(map(bool,q));cnt['co']+=1;cnt['q']+=full;cnt[f'n{full}']+=1;cnt['p12']+=sum(map(bool,V))==12;cnt['p8']+=sum(map(bool,V))>=8;cnt['i5']+=sum(bool(v) and len(v)>1 for v in V)>=5;cnt['named']+=bool(rows)
        for k,h in P+O:
            if max(h['v'].values())<.995 or not public(k,h['g']): continue
            y=inv.setdefault(k,{'n':collections.Counter(),'g':collections.Counter(),'a':collections.Counter(),'h':{}});y['n'][h['n']]+=1;y['g'][h['g']]+=1;y['a'].update(h['a'])
            w=[(r2(h['v'][i]) if h['v'].get(i,0)>=.995 else None) if q[i] or (i in OL[s] and OL[s][i].get('h')) else -1 for i in range(last)]
            old=y['h'].get(s);y['h'][s]=[h['g'],[max(a,b) if None not in(a,b) else a if b is None else b for a,b in zip(old[1],w)] if old else w]
    # join spellings across companies only when one is a cut-off form of the other
    ks=sorted(inv);
    JO={}
    for a,b in zip(ks,ks[1:]):
        if len(a)>=30 and b.startswith(a) and a in inv: 
            for s,x in inv[a]['h'].items(): inv[b]['h'].setdefault(s,x)
            for f in 'nga': inv[b][f]+=inv[a][f]
            del inv[a];JO[a]=b
    ix=[];I={};used={};SL={}
    for k,y in inv.items():
        slug=re.sub(r'[^a-z0-9]+','',(k if not k.startswith('MF ') else k[3:]+' mutual fund').lower())[:60]
        if not slug: continue
        if slug in used: slug+=str(used[slug]);
        used[slug]=used.get(slug,1)+1;SL[k]=slug
        g=y['g'].most_common(1)[0][0];cur=sum(1 for _,w in y['h'].values() if any(v and v>0 for v in w[:1]));nm=y['n'].most_common(1)[0][0]
        I[slug]=dict(n=nm,g=g,h=[[s,x[0],x[1]] for s,x in y['h'].items()],a=[a[:90] for a,_ in y['a'].most_common(12)] if len(y['a'])>1 else [])
        ix.append([slug,nm,g,cur,len(y['h'])])
    for d in D.values():
        for h in d['h']: h[3]=SL.get(JO.get(h[3],h[3]),'')
    ix.sort(key=lambda x:(-x[3],-x[4],x[1]));put('inv.json',ix)
    meta['hist']=dict(companies=cnt['co'],filings=cnt['q'],full12=cnt['n12'],promoter12=cnt['p12'],promoter8=cnt['p8'],inst5=cnt['i5'],named=cnt['named'],cache_quarters=cnt['cache quarters'],promoter_only_quarters=cnt['promoter only quarters'],eight=sum(v for k,v in cnt.items() if re.fullmatch(r'n\d+',k) and int(k[1:])>=8),dist={k:v for k,v in cnt.items() if re.fullmatch(r'n\d+',k)},rejected=len(bad),investors=len(ix),investors2=sum(x[3]>1 for x in ix),size=shards('h',D)+shards('i',I)+os.path.getsize(OUT+'inv.json'))
    meta['quarters']=[dt.datetime.strptime(x.title(),'%d-%b-%Y').strftime('%b %Y') for x in Q];print(meta['hist'],bad[:8]);print(ix[:25])

def trades():
    T=collections.defaultdict(lambda:dict(it=[],sa=[],pl=[],ra=[]));c=collections.Counter()
    CAT={'promoters':'Promoter','promoter':'Promoter','promoter group':'Promoter group','promoter and director':'Promoter','promoter immediate relative':'Promoter family','director':'Director','directors immediate relative':'Director family','key managerial personnel':'Senior management','kmp':'Senior management','employees/designated employees':'Employee','designated person':'Employee','employee':'Employee','employees immediate relative':'Employee family','immediate relative':'Relative','trust':'Trust','connected person':'Connected person'}
    MODE={'market purchase':'Bought in the market','market sale':'Sold in the market','esop':'Staff share scheme','esos':'Staff share scheme','off market':'Off-market transfer','pledge creation':'Pledge created','pledge release':'Pledge released','revokation of pledge':'Pledge released','revocation of pledge':'Pledge released','invocation of pledge':'Pledge taken over by lender','gift':'Gift','inter-se-transfer':'Transfer within the group','preferential offer':'Shares issued by the company','allotment':'Shares issued by the company','buy back':'Sold in buyback','block deal':'Block deal','inheritance':'Inheritance','conversion of security':'Conversion','public right':'Rights issue','bonus':'Bonus','scheme of amalgamation/merger/demerger/arrangement':'Merger or demerger','-':'Not stated','others':'Other'}
    rows=collections.defaultdict(list)
    SH={r['s']:float(r['sh'])*1e7 for r in csv.DictReader(open('web/data/stocks.csv')) if r['sh']}
    def pcts(s,b,a,nb,na):
        # new filings give a fraction, older ones a percentage, and some filers mix them up: keep the scale that fits the share count, or show nothing
        sh=SH.get(s)
        if not sh: return None,None
        def one(p,n):
            if n==0: return 0.0
            if p is None or n is None or p<=0: return None
            e=n/sh*100;o=[q for q in(p,p*100) if e/2.5<q<e*2.5]
            return round(min(o,key=lambda q:abs(q-e)),3) if o else None
        return one(b,nb),one(a,na)
    def add(s,fid,d,who,cat,ty,mode,sh,val,b,a,instr,url,filed):
        if s not in SYS: return
        rows[s].append((fid,d,re.sub(r'\s+',' ',html.unescape(who or '')).strip(' ?')[:80],CAT.get((cat or '').strip().lower(),'Other' if (cat or '-').strip('- ') else 'Not stated'),{'Pledge Revoke':'Pledge released','Pledge Invoke':'Pledge taken over','Pledge':'Pledged'}.get(ty,ty if ty in('Buy','Sell') else 'Not stated'),MODE.get((mode or '-').strip().lower(),(mode or '')[:40]),sh,val,b,a,instr,url,filed))
    for x in json.load(open('raw/pit_old.json')):
        if x['secType'] not in('Equity Shares',None): c['old non-equity']+=1;continue
        add(x['symbol'],'o'+str(x['pid']),iso(x['acqtoDt'] if (x['acqtoDt'] or '-')!='-' else x['date']),x['acqName'],x['personCategory'],x['tdpTransactionType'],x['acqMode'],num(x['secAcq']),num(x['secVal']),*pcts(x['symbol'],num(x['befAcqSharesPer']),num(x['afterAcqSharesPer']),num(x['befAcqSharesNo']),num(x['afterAcqSharesNo'])),'',x.get('xbrl'),iso(x['date']))
    L={(x['symbol'],x['appId']):x for x in json.load(open('raw/pit_new.json'))};gone={(x['symbol'],str(x['prevAppId'])) for x in L.values() if x.get('prevAppId')}
    for l in open('raw/pitx.jsonl'):
        j=json.loads(l);k=tuple(j['k'])
        if 'x' not in j: c['pit files not read']+=1;continue
        if k in gone: c['pit replaced by revision']+=1;continue
        c['pit files']+=1;F=collections.defaultdict(dict)
        for t,ctx,v in re.findall(r'<in-bse-co:(\w+) contextRef="(Disclosure\d+)"[^>]*>([^<]*)<',j['x']): F[ctx][t]=html.unescape(v).strip()
        for f in F.values():
            if not f.get('NameOfThePerson') or 'SecuritiesAcquiredOrDisposedNumberOfSecurity' not in f: continue
            if 'equity' not in f.get('TypeOfInstrument','').lower(): c['new non-equity']+=1;continue
            pc=lambda n:num(f.get(n))
            b,a=pc('SecuritiesHeldPriorToAcquisitionOrDisposalPercentageOfShareholding'),pc('SecuritiesHeldPostAcquistionOrDisposalPercentageOfShareholding')
            add(k[0],'n'+k[1],f.get('DateOfAllotmentAdviceOrAcquisitionOfSharesOrSaleOfSharesSpecifyToDate') or iso(L[k]['broadcastDateTime']),f['NameOfThePerson'],f.get('CategoryOfPerson'),f.get('SecuritiesAcquiredOrDisposedTransactionType'),f.get('ModeOfAcquisitionOrDisposal'),num(f.get('SecuritiesAcquiredOrDisposedNumberOfSecurity')),num(f.get('SecuritiesAcquiredOrDisposedValueOfSecurity')),*pcts(k[0],b,a,pc('SecuritiesHeldPriorToAcquisitionOrDisposalNumberOfSecurity'),pc('SecuritiesHeldPostAcquistionOrDisposalNumberOfSecurity')),'',L[k].get('ixbrl') or j['u'],iso(L[k]['broadcastDateTime']))
    read={tuple(json.loads(l)['k']) for l in open('raw/pitx.jsonl')};un=collections.defaultdict(list)
    for (s,a),x in L.items():
        if (s,a) not in read and (s,a) not in gone and s in SYS and x.get('ixbrl'): un[s].append([iso(x['broadcastDateTime']),x['ixbrl'].replace('https://nsearchives.nseindia.in/corporate/','')])
    c['pit filings listed but not opened']=sum(map(len,un.values()))
    px={}
    for l in open('/home/claude/nse/px.jsonl'):
        s,p=json.loads(l)
        if s in rows and p: px[s]=[(x[0],x[4]) for x in p['p'][-330:]]
    import bisect
    for s,v in rows.items():
        # one line per person, day-range end, type and mode inside one filing; exact repeats (same trade filed twice) dropped
        seen=set();M={}
        for x in sorted(v,key=lambda x:x[12]):
            z=(x[1],x[2].lower(),x[4],x[6],x[7],x[9])
            if z in seen and x[0] not in {y[0] for y in M}: c['repeat rows']+=1;continue
            seen.add(z);k=(x[0],x[1],x[2],x[4],x[5]);m=M.get(k)
            if m: m[6]=(m[6] or 0)+(x[6] or 0);m[7]=(m[7] or 0)+(x[7] or 0);m[9]=x[9]
            else: M[k]=list(x)
        out=[];agg=dict(pb=0,ps=0,ob=0,os=0,n=0,x=0)
        P=px.get(s,[]);days=[d for d,_ in P]
        for m in M.values():
            okv=None
            if m[6] and m[7] and P:
                i=max(0,bisect.bisect_right(days,m[1].replace('-',''))-1);r=m[7]/m[6]/P[i][1] if P[i][1] else 1;okv=.4<r<2.5
            mk=m[5] in('Bought in the market','Sold in the market','Block deal')
            if mk and m[4] in('Buy','Sell') and m[7]:
                if okv is False: agg['x']+=1
                else: agg[('p' if m[3].startswith('Promoter') else 'o')+m[4][0].lower()]+=m[7]/1e7;agg['n']+=1
            if not mk and okv is False and m[7]/m[6]<P[i][1]: okv=None   # staff schemes, gifts and transfers are often below the market price
            out.append([m[1],m[2],m[3],m[4],m[5],int(m[6]) if m[6] is not None else None,round(m[7]/1e7,3) if m[7] and okv is not False else None,m[8],m[9],(m[11] or '').replace('https://nsearchives.nseindia.in/corporate/',''),1 if okv is False else 0])
        out.sort(key=lambda x:x[0],reverse=True);c['insider rows']+=len(out);c['insider companies']+=1
        T[s]['it']=out[:50];T[s]['in']=len(out);T[s]['ag']={k:round(v,2) for k,v in agg.items()}
    seen=set()
    for x in json.load(open('raw/sast29.json')):
        s=x['symbol'];k=(s,x['acquirerName'],x['acquirerDate'],x['noOfShareAft'],x['acqSaleType'],x['noOfShareAcq'],x['noOfShareSale'])
        if s not in SYS or k in seen: continue
        seen.add(k);sale=x['acqSaleType']=='Sale';n=num(x['noOfShareSale'] if sale else x['noOfShareAcq']);p=num(x['totSaleShare'] if sale else x['totAcqShare'])
        try: d=iso(x['acquirerDate'].split(' to ')[-1])
        except Exception: d=iso(x['timestamp'])
        T[s]['sa'].append([d,re.sub(r'\s+',' ',x['acquirerName'] or '')[:120],'Promoter' if x['promoterType']=='Y' else 'Other',{'Acquisition':'Bought','Sale':'Sold','Both':'Bought and sold'}.get(x['acqSaleType'],'Other'),x['acquisitionMode'] or '',int(n) if n else None,p,num(x['totAftShare']),(x['attachement'] or '').replace('https://nsearchives.nseindia.in/corporate/','')]);c['sast rows']+=1
    for x in json.load(open('raw/sast31.json')):
        s=x['symbol']
        if s not in SYS: continue
        T[s]['pl'].append([iso(x['eventDetailsToDate'] or x['reportingDate']),re.sub(r'\s+',' ',x['promoterName'] or '')[:120],{'Creation':'Pledged','Release':'Released','Invocation':'Taken over by lender'}.get(x['eventDetailsType'],x['eventDetailsType']),x['eventDetailsTypeEncumb'],re.sub(r'\s+',' ',x['eventDetailsEntity'] or '')[:100],int(num(x['eventDetailsHolding']) or 0) or None,num(x['eventDetailsPerc']),num(x['postEventHoldingPerc']),(x['attachment'] or '').replace('https://nsearchives.nseindia.in/corporate/','')]);c['pledge rows']+=1
    RA=collections.defaultdict(dict)
    act={'Re-affirm':'Kept','Reaffirmed':'Kept','Upgrade':'Upgraded','New':'New','new':'New','Assigned':'New','Downgrade':'Downgraded','Downgraded':'Downgraded'}
    for x in json.load(open('raw/rating.json')):
        s=x['symbol']
        if s not in SYS or not x['creditRating']: continue
        d=iso(x['dateOfCurrentCredit']) if x['dateOfCurrentCredit'] else iso(x['broadcastDateTime']);a=act.get(x['currentAction'],'Other')
        k=(d,x['creditAgencyName'],x['creditRating'].strip(),(x['outlook'] or '').title(),a);e=RA[s].setdefault(k,[0,set(),x['detailsOfRatingLink'],x['typeOfRating']]);e[0]+=1;e[1].add((x['ratingAssigned'] or '').strip()[:60])
    for s,v in RA.items():
        AG=lambda n:re.sub(r'\s*(Ratings?|Valuation|and|&|Research|India|Private|Limited|Ltd)\b.*','',n).strip() if not n.startswith('India') else 'India Ratings'
        R=[[k[0],AG(k[1]),k[2][:40],k[3] if k[3] not in('None','Na','-','Not Applicable') else '',k[4],'; '.join(sorted(filter(None,e[1])))[:110],e[0],(e[2] or '') if str(e[2]).startswith('https://') else ''] for k,e in v.items()]
        R.sort(key=lambda r:(r[0],r[4] in('Upgraded','Downgraded')),reverse=True);T[s]['ra']=R[:20];T[s]['rn']=len(R);c['rating rows']+=len(R);c['rating companies']+=1
    for s,v in T.items():
        for k in('sa','pl'):
            v[k].sort(key=lambda x:x[0],reverse=True);v[k+'n']=len(v[k]);v[k]=v[k][:30]
        for k in('it','sa','pl','ra'):
            if not v[k]: del v[k];v.pop({'it':'in','sa':'san','pl':'pln','ra':'rn'}[k],None)
    for s,v in un.items(): T[s]['un']=sorted(v,reverse=True)[:12];T[s]['unn']=len(v)
    c['sast companies']=sum('sa' in v for v in T.values());c['pledge companies']=sum('pl' in v for v in T.values())
    meta['trades']=dict(c,size=shards('t',T));print(meta['trades'])

ROUT=re.compile(r'newspaper|trading window|certificate|^esop|spurt|price movement|loss of|duplicate|address change|structural digital|book closure|registrar|company secretary|trading plan|statement of deviation|monitoring agency|committee meeting|amendment to aoa|quarterly compliance|governance|name and symbol|options to purchase|allotment of securities|record date|corrigendum|addendum|shareholders meeting',re.I)
def kind(desc,t):
    """(type, importance 2 high / 1 normal / 0 routine)"""
    if re.search(r"newspaper (publication|advert|clipping)|publication (of|in) newspaper|published in (the )?newspaper",t,re.I): return "other",0
    d=desc.lower();x=(d+' '+t).lower();has=lambda p:re.search(p,x)
    if has(r'transcript') and 'analyst' in d or re.search(r'transcript of|call transcript',x): return 'call',1
    if d=='investor presentation' or has(r'investor presentation|earnings presentation'): return 'pres',1
    if 'credit rating' in d or has(r'credit rating'): return 'rating',2 if has('downgrad|upgrad|new|revision|withdraw') else 1
    if 'analyst' in d or 'con. call' in d: return 'meet',0
    if ROUT.search(d): return ('fund',0) if 'allotment' in d or 'deviation' in d or 'monitoring' in d else ('div',1) if 'record date' in d else ('other',0)
    if re.search(r'fraud|default|insolvency|forensic|litigation|action\(s\)|disruption|suspension|strike|cancellation|closure of operations|delay',d): return 'legal',2 if re.search(r'fraud|default|insolvency|forensic|suspension|closure of op|disruption|orders passed',d) else 1
    if re.search(r'order',d) and re.search(r'bagging|awarding|receiv',d): return 'order',2
    if re.search(r'acquisition|amalgamation|merger|scheme of|demerger|sale or disposal|disinvestment|takeover|open offer|restructuring',d): return 'deal',1 if 'takeover' in d else 2
    if re.search(r'dividend|bonus|split|buyback|buy back',d): return 'div',2
    if re.search(r'issue of securities|qualified institutional|rights issue|preferential|offer for sale|raising|authorised capital|utilisation of funds',d): return 'fund',2
    if re.search(r'change in director|management|appointment|resignation|cessation|retirement|demise|auditor',d): return 'mgmt',2 if re.search(r'managing director|chief executive|\bceo\b|\bcfo\b|chief financial|statutory auditor',x) and not has(r'internal auditor|secretarial auditor|cost auditor') else 1
    if 'financial result' in d or has(r'financial results?|un-?audited results|audited results'): return 'result',0 if re.search('clarification|non-submission',d) else 2 if 'outcome' in d or 'integrated' in d else 1
    if has(r'\b(bag(s|ged)|receiv\w+|secur\w+|award\w*|won)\b[^.]{0,60}\b(order|contract|loa|letter of (award|intent))'): return 'order',2
    if has(r'\b(acqui(re|sition)|amalgamation|demerger|joint venture|slump sale|stake (sale|purchase))\b') and not has('land acq'): return 'deal',2
    if 'outcome of board' in d: return ('fund',2) if has(r'qip|raising of funds|rights issue|preferential|debentures|\bncds?\b') else ('div',2) if has(r'dividend|bonus|split|buy.?back') else ('other',1)
    if re.search(r'capacity|commencement|product launch|agreements|memorandum|tie up|monthly business|licen|new line',d): return 'biz',2 if 'monthly' not in d and 'agreement' not in d else 1
    if 'press release' in d: return 'biz',1
    if re.search(r'updates?$',d): return ('biz',1) if has(r'monthly|production|sales|business update|commission|launch|plant|project|usfda|approval') else ('other',0)
    return 'other',1 if re.search(r'rumour|news verif|material|disclosure',d) else 0
def clean(t,desc):
    t=re.sub(r'\s+',' ',html.unescape(t or '')).strip()
    for _ in 'ab': t=re.sub(r"^.{0,90}?\b(has|have) (informed|submitted to|filed with|intimated)( to)?( the)? exchanges?,?( (about|regarding|that|a copy of|of))?( the)?\s*",'',t,flags=re.I)
    t=re.sub(r"^(pursuant to|in compliance with|in terms of) regulation.{0,160}?(\d{4}|regulations),?\s*",'',t,flags=re.I).strip(" '\"")
    t=re.sub(r"^((in continuation|with reference|further) (of|to) .{0,80}?,\s*)?(this is to|we (wish|would like|hereby|are pleased)( to)?) (inform|intimate|notify)( you)?( that)?\s*",'',t,flags=re.I);t=t[:1].upper()+t[1:]
    return (t[:170].rsplit(' ',1)[0]+'…' if len(t)>170 else t) or desc
def filings():
    F=collections.defaultdict(list);c=collections.Counter();seen=set();A=json.load(open('/home/claude/nse/ANN.json'))
    for x in sorted(A,key=lambda x:x['sort_date'],reverse=True):
        s=x['symbol'];u=x['attchmntFile'] or ''
        if s not in SYS or not u.startswith('https://') or (s,u) in seen: continue
        seen.add((s,u));k,i=kind(x['desc'],(x['attchmntText'] or '')+' '+u.split('/')[-1].replace('_',' '));t=clean(x['attchmntText'],x['desc'])
        if k=='call' and re.search('annual general|AGM',t): k,i='meet',0
        if i==0 and x['desc'].lower().startswith(('copy of newspaper','trading window','certificate under','structural digital')): c['left out: newspaper copies and certificates']+=1;continue
        if t.lower() in('transcript','presentation') or len(t)<8: t=x['desc'] if k not in('call','pres') else {'call':'Call transcript','pres':'Investor presentation'}[k]
        F[s].append([x['sort_date'][:10],k,i,t,u.replace('https://nsearchives.nseindia.in/corporate/','')]);c['kept']+=1;c['type '+k]+=1;c[f'level {i}']+=1
    c['first']=min(x['sort_date'][:10] for x in A);c['last']=max(x['sort_date'][:10] for x in A)
    # results filings, back to March 2025
    for q in('30-Sep-2026','30-Jun-2026','31-Mar-2026','31-Dec-2025','30-Sep-2025','31-Mar-2025'):
        best={}
        for x in json.load(open(f'/home/claude/nse/L_{q}.json'))['data']:
            if x['symbol'] in SYS and (x.get('ixbrl') or '').startswith('https://'):
                k=(x['symbol'],x['consolidated']);d=dt.datetime.strptime(x['creation_Date'],'%d-%b-%Y %H:%M:%S')
                if k not in best or d>best[k][0]: best[k]=(d,x['ixbrl'])
        for (s,b),(d,u) in best.items(): F[s].append([d.date().isoformat(),'result',2 if b=='Consolidated' or (s,'Consolidated') not in best else 1,f"Results for the quarter to {dt.datetime.strptime(q,'%d-%b-%Y').strftime('%-d %B %Y')}, {'whole group' if b=='Consolidated' else 'company alone'}",u.replace('https://nsearchives.nseindia.in/corporate/','')]);c['results files']+=1
    for v in F.values(): v.sort(key=lambda x:x[0],reverse=True)
    meta['filings']=dict(c,companies=len(F),size=shards('f',F,True));print(meta['filings'])

def calls():
    import callshards as cs
    n0=n1=0;ix={};why=collections.Counter();miss=[];C=collections.defaultdict(list)
    for f in glob.glob('pdf/*.pdf.json'):
        s,d,u=json.load(open(f))
        try: P=cs.read(f[:-5])
        except Exception as e: why['unreadable']+=1;continue
        x,e=cs.one(P,s,d,u)
        if x: C[s].append(x)
        else: why[e]+=1;miss.append((s,d,e))
    notes=json.load(open('web/data/notes.json'))
    # earlier calls already on this machine for the three hand-checked companies
    for s,m,lab,f in(('RELIANCE','Nov2026','Nov 2026','2026-11-01'),('RELIANCE','Jul2026','Jul 2026','2026-07-24'),('BHARTIARTL','Nov2026','Nov 2026','2026-11-12'),('BHARTIARTL','Aug2026','Aug 2026','2026-08-10'),('IOC','Oct2026','Oct 2026','2026-11-06'),('IOC','Aug2026','Aug 2026','2026-08-08')):
        if lab[:3] in('Nov','Oct') and C.get(s): continue
        x,e=cs.one(open(f'/home/claude/raw/{s}_{m}.txt').read().split('\f'),s,f,notes[s]['calls'][lab])
        if x: x['f']=None;C[s].append(x)
    pre=[]
    for f in glob.glob(OUT+'call/*'): os.remove(f)
    tot=0
    for s in SY:
        L=C.get(s)
        if not L: continue
        L.sort(key=lambda x:(x['f'] or x['d'] or ''),reverse=True)
        # same call filed twice: keep the newer copy
        keep=[]
        for x in L:
            if not any(y['d'] and y['d']==x['d'] for y in keep): keep.append(x)
        res=[x for x in keep if x['k']=='results'] or keep;L=res[:2]
        z=base64.b64encode(gzip.compress(json.dumps([{k:v for k,v in x.items()} for x in L],separators=(',',':'),ensure_ascii=False).encode(),9,mtime=0)).decode()
        fn=re.sub(r'[^A-Z0-9-]','_',s);put(f'call/{fn}.json',{'z':z});tot+=len(z);ix[s]=[fn,[[x['d'],x['f'],x['n'],x['u']] for x in L]]
    put('calls.json',ix);top=set(SY[:100])
    meta['calls']=dict(companies=len(ix),two=sum(len(v[1])>1 for v in ix.values()),top100=sum(s in ix for s in top),top100_missing=[s for s in SY[:100] if s not in ix],failed=dict(why),size=tot);print(meta['calls']);print(miss[:40]);print([s for s,v in ix.items() if len(v[1])>1],sum(v[1][0][0] is None for v in ix.values()))
if __name__=='__main__':
    for a in sys.argv[1:]: globals()[a]()
    json.dump(meta,open('stats.json','w'),indent=1)
    put('meta.json',dict(quarters=meta.get('quarters'),filed='2026-12-24',ann=[meta.get('filings',{}).get('first'),meta.get('filings',{}).get('last')],hist={k:meta.get('hist',{}).get(k) for k in('companies','eight','full12','promoter8','inst5','named','investors')},calls={k:meta.get('calls',{}).get(k) for k in('companies','two','top100')}))
    print('total MB',round(sum(os.path.getsize(p) for p in glob.glob(OUT+'**/*.json',recursive=True))/1e6,2))
