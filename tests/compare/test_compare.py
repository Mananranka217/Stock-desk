"""Tests for compare.js. Every expected figure is worked out again here in Python from the CSV and shard files, not taken from the page."""
import sys,http.server,threading,functools,json,csv,glob,re,io,random,datetime as dt
from playwright.sync_api import sync_playwright
W='/home/claude/work/compare/web';PORT=8217
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',PORT),functools.partial(H,directory=W));threading.Thread(target=srv.serve_forever,daemon=True).start()
U=f'http://127.0.0.1:{PORT}/'
num=lambda v:None if v in('',None) else float(v)
F={r['s']:r for r in csv.DictReader(open(W+'/data/stocks.csv'))};PX={r['s']:r for r in csv.DictReader(open(W+'/data/prices.csv'))};MK=json.load(open(W+'/data/market.json'));C={};PS={}
for f in glob.glob(W+'/data/c[0-9]*.json'): C.update(json.load(open(f)))
for f in glob.glob(W+'/data/p[0-9]*.json'): PS.update(json.load(open(f)))
ok=bad=0
def T(n,c,x=''):
    global ok,bad
    if c: ok+=1
    else: bad+=1;print('FAIL',n,x)
near=lambda a,b,e=1e-6:(a is None and b is None) or (a is not None and b is not None and abs(a-b)<=e*max(1,abs(b)))
errs=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);ctx=b.new_context(viewport=dict(width=1366,height=850),accept_downloads=True,permissions=['clipboard-read','clipboard-write']);g=ctx.new_page();g.on('pageerror',lambda e:errs.append(str(e)))
    def go(h,ms=900): g.goto(U+'#'+h);g.wait_for_timeout(ms)
    def ev(j,a=None): return g.evaluate(j,a)
    def tx(s): return g.inner_text(s)
    def click(s,ms=350): g.click(s);g.wait_for_timeout(ms)
    go('home',2500)
    # ---- portfolio maths
    random.seed(11);pool=[s for s in F if num(PX[s]['px'])]
    hs=[{'s':s,'q':random.choice([1,7,25,130.5]),'avg':random.choice([10,250.5,3000])} for s in ['HDFCBANK','LICI','ETERNAL','TCS','IDEA','20MICRONS','KOTAKBANK','VEDL']+random.sample(pool,17)]
    hs=list({h['s']:h for h in hs}.values())
    r=ev("h=>{const f=comparePf(h);return {value:f.value,cost:f.cost,gain:f.gain,gp:f.gp,day:f.day,dp:f.dp,pe:f.pe,dy:f.dy,roe:f.roe,like:f.like,top5:f.top5,sec:f.sec,m1:f.back('r1y')}}",hs)
    V=0;K=0;day=0;prev=0;ev_=er=0;dv=dd=0;bk=be=0;sec={};vals=[];then=now=0
    for h in hs:
        a=F[h['s']];x=PX[h['s']];px=float(x['px']);v=h['q']*px;V+=v;K+=h['q']*h['avg'];vals.append(v);sec[a['sec']]=sec.get(a['sec'],0)+v;sf=num(x['sf']) or 1
        if num(x['chg']) is not None: q=v/(1+float(x['chg'])/100);prev+=q;day+=v-q
        sh=num(a['sh'])
        if sh and num(a['adj']) is not None:
            eps=float(a['adj'])*1e7/(sh*sf*1e7);ev_+=v;er+=eps*h['q']
            if num(a['eq']) is not None: bk+=float(a['eq'])/(sh*sf)*h['q'];be+=eps*h['q']
        if num(a['dps']) is not None: dv+=v;dd+=float(a['dps'])/sf*h['q']
        if num(x['r1y']) is not None: now+=v;then+=v/(1+float(x['r1y'])/100)
    for n,e in dict(value=V,cost=K,gain=V-K,gp=(V/K-1)*100,day=day,dp=day/prev*100,pe=ev_/er if er>0 else None,dy=dd/dv*100,roe=be/bk*100 if bk>0 else None,like=V*V/sum(v*v for v in vals),top5=sum(sorted(vals)[-5:])/V*100).items(): T('pf '+n,near(r[n],e),(r[n],e))
    T('pf 1y',near(r['m1']['v'],(now/then-1)*100),r['m1']);T('pf sector',all(near(v,sec[k]/V*100) for k,v in r['sec']))
    two=ev("comparePf([{s:'TCS',q:1,avg:1},{s:'ZZZ',q:1,avg:1}]).ok.length");T('unknown symbol left out',two==1)
    # ---- yearly history against the filed figures, and against stocks.csv for the latest
    for s in ['TCS','TATASTEEL','HDFCBANK','SBILIFE','ETERNAL','IDEA','BAJFINANCE','20MICRONS','ITC','HDBFS','INDIGO','ICICIGI']:
        c=C[s];fin=F[s]['fin']=='1'
        for y in c['a']:
            a=c['a'][y];z=c['b'].get(y);cf=c['c'].get(y) or {}
            got=ev("async([s,y])=>{const c=await api.company(s);return Object.fromEntries(Object.keys(COMPARE_YEAR).map(k=>[k,compareYear(BY[s],c,k,y)]))}",[s,y])
            pay=4*(cf.get('lease') or 0);ls=0 if fin or not z else round(min(pay,z.get('ofl') or pay))
            eq=z and z.get('eq');eq=eq if eq and eq>0 else None
            exp=dict(rev=a.get('rev'),adj=a.get('adj'),debt=None if fin or not z else (z.get('debt') or 0)+ls,de=None if fin or not eq else ((z.get('debt') or 0)+ls)/eq,roe=a['adj']/eq*100 if eq and a.get('adj') is not None else None)
            exp['opm']=None if not (a.get('rev') or 0)>0 else (a['own'] if fin else a['op'])/a['rev']*100 if (a.get('own') if fin else a.get('op')) is not None else None
            if fin: exp['roce']=a['own']/z['tot']*100 if z and (z.get('tot') or 0)>0 and a.get('own') is not None else None
            else: exp['roce']=(a['pbt']-(a.get('exc') or 0)+(a.get('int') or 0))/(eq+(z.get('mi') or 0)+(z.get('debt') or 0)+ls)*100 if eq and a.get('pbt') is not None else None
            for k,v in exp.items(): T(f'year {s} {y} {k}',near(got[k],v,1e-3),(got[k],v))
    # ---- returns: one-year return of the chart equals prices.csv, falls are checked by brute force
    A=['TCS','INFY','HDFCBANK','TATASTEEL','M&M']
    rr=ev("async A=>{const o=A.map(s=>BY[s]),d=await Promise.all(A.map(s=>api.prices(s)));return Object.fromEntries(Object.keys(COMPARE_RANGE).map(r=>[r,compareReturns(o,d,r).use.map(u=>[u.name,u.ret,u.fall,u.data.length])]))}",A)
    for i,s in enumerate(A):
        cl=[x[3] if x else None for x in PS[s]['d']]
        for rng,n in(('1M',21),('6M',125),('1Y',249)):
            z=cl[-n-1:];T(f'ret {s} {rng}',near(rr[rng][i][1],(z[-1]/z[0]-1)*100),rr[rng][i]);T(f'fall {s} {rng}',near(rr[rng][i][2],min((z[j]/max(z[:j+1])-1)*100 for j in range(len(z)))),rr[rng][i])
        T(f'1Y csv {s}',abs(rr['1Y'][i][1]-float(PX[s]['r1y']))<.2,(rr['1Y'][i],PX[s]['r1y']))
        w=PS[s]['w'];T(f'5Y {s}',near(rr['5Y'][i][1],(w[-1]/w[0]-1)*100))
    nd=MK['nifty']['day'];T('nifty 6M',near(rr['6M'][5][1],(nd[-1]/nd[-126]-1)*100))
    # ---- ranks and medians
    for s in ['TATASTEEL','HDFCBANK','TCS','IDEA','BALRAMCHIN']:
        for k,low in(('roe',0),('gnpa',1),('s3',0),('de',1)):
            g1=[float(r[k]) for r in F.values() if r['ind']==F[s]['ind'] and r[k]!=''];grp=g1 if len(g1)>=8 else [float(r[k]) for r in F.values() if r['sec']==F[s]['sec'] and r[k]!='']
            m=ev("([s,k])=>comparePlace(BY[s],k)",[s,k])
            if F[s][k]=='' or len(grp)<5: T(f'rank none {s} {k}',m is None,m);continue
            v=float(F[s][k]);gs=sorted(grp);md=(gs[(len(gs)-1)//2]+gs[len(gs)//2])/2;T(f'rank {s} {k}',m['rank']==1+sum(1 for x in grp if (x<v if low else x>v)) and near(m['mid'],md),(m,md))
    # ---- splits
    r=ev("""()=>{const o={s:'X',sf:5,px:20};return [compareSplit(o,{d:'2026-01-01',sf:1,b:META.built},{X:[['2026-02-01',2],['2025-12-01',3]]}),compareSplit(o,{d:'2026-03-01',sf:5,b:META.built},{}),compareSplit({s:'X',sf:1,px:1},{d:'2026-12-24',sf:1,b:'old'},{X:[['2027-01-05',10]]}),compareSince({s:'NUVAMA',px:300,sf:1},{d:'2025-12-20',px:1000,sf:1,b:META.built})]}""");T('split maths',r[:3]==[10,1,10] and near(r[3],50),r)
    # ---- reading tables
    P=lambda t:ev("async t=>{await compareLoadIsin();return compareParse(t,compareFind)}",t)
    z=P('Instrument,Qty.,Avg. cost,LTP,Cur. val,P&L,Net chg.,Day chg.\n"TCS",10,"3,150.50",2474.9,24749,-6756,-21.4,-1\n"M&M",5,2800,3000,15000,1000,7,1\nGOLDBEES,100,55.2,60,6000,480,8,1\nBAJAJ-AUTO,2,9000.00,9500,19000,1000,5,0\n')
    T('kite',z['rows']==[{'s':'TCS','q':10,'avg':3150.5},{'s':'M&M','q':5,'avg':2800},{'s':'BAJAJ-AUTO','q':2,'avg':9000}] and len(z['bad'])==1 and 'GOLDBEES' in z['bad'][0]['text'],z)
    z=P('\ufeffClient ID,AB1234\r\n\r\nEquity Holdings Statement as on 2026-12-24\r\n\r\nSymbol,ISIN,Sector,Quantity Available,Quantity Discrepant,Quantity Long Term,Quantity Pledged (Margin),Average Price,Previous Closing Price\r\nINFY-EQ,INE009A01021,IT,"1,200",0,1200,50,1450.255,1500\r\n,,,,,,,,\r\nTotal,,,1200,,,,,\r\n')
    T('console',z['rows']==[{'s':'INFY','q':1200,'avg':1450.255}] and not z['bad'] and any('pledged' in n for n in z['notes']),z)
    z=P('Stock Name\tISIN\tQuantity\tAverage buy price\tBuy value\nHDFC BANK LTD\tINE040A01034\t25\t₹1,480.00\t37000\nReliance Industries Limited\t\t3\tRs. 1200\t3600\nSome Bond\tINE000000000\t1\t1000\t1000')
    T('groww',[x['s'] for x in z['rows']]==['HDFCBANK','RELIANCE'] and z['rows'][0]['avg']==1480 and len(z['bad'])==1,z)
    z=P('Company;Quantity;Invested Value\nITC;10;4,000\nITC;30;18,000\nSBIN;0;100\nSBIN;-5;100\nSBIN;abc;100\nSBIN;4;-')
    T('semicolons, invested, twice, bad numbers',z['rows']==[{'s':'ITC','q':40,'avg':550}] and len(z['bad'])==4 and any('combined' in n for n in z['notes']),z)
    z=P('tcs 10 3200\nNSE:INFY, 5, 1,500.50\nState Bank of India 12 @ 800\nWIPRO,10,1,500\nfoo\nitc\t4\t410\nHDFCBANK.NS;7;1500\n"M&M",3,2900')
    T('loose lines',[(x['s'],x['q'],x['avg']) for x in z['rows']]==[('TCS',10,3200),('INFY',5,1500.5),('SBIN',12,800),('ITC',4,410),('HDFCBANK',7,1500),('M&M',3,2900)] and len(z['bad'])==2 and 'commas' in z['bad'][0]['why'],z)
    z=P('PK\u0003\u0004junk');T('workbook refused',not z['rows'] and 'Excel' in z['notes'][0]);T('html is data',P('<img src=x onerror=alert(1)>,5,10')['bad'][0]['text'].startswith('<img'))
    T('numbers',ev("['1,23,456.50','₹ 99','(12)','-','1.234,56','1e5','12%','', '10,1','Rs.5'].map(compareNum)")==[123456.5,99,-12,None,None,None,None,None,None,5],ev("['1,23,456.50','₹ 99','(12)','-','1.234,56','1e5','12%','', '10,1','Rs.5'].map(compareNum)"))
    # every company is found by its own symbol, name and ISIN
    miss=ev("async()=>{await compareLoadIsin();return S.filter(o=>compareFind(o.s)!==o||compareFind('NSE:'+o.s+'-EQ')!==o||compareFind(o.n)!==o).map(o=>o.s+'|'+o.n)}");wrong=ev("async()=>S.filter(o=>{const x=compareFind(o.n);return x&&x!==o}).map(o=>o.s+'|'+o.n+'>'+compareFind(o.n).s)");print('name leads to another company:',wrong);print('not found by symbol, symbol with suffix, or name:',len(miss),miss[:12])
    T('symbols',ev("S.every(o=>compareFind(o.s)===o)"));T('isins',ev("Object.entries(compareInfo.isin).every(([i,s])=>!BY[s]||compareFind('',i)===BY[s])"))
    z=ev("compareSymbols('TCS, infy\\nHDFC Bank\\nfoo; SBIN ITC, State Bank of India')");T('symbol list',z=={'ok':['TCS','INFY','HDFCBANK','SBIN','ITC'],'bad':['foo']},z)
    # ---- alert tests
    z=ev("""()=>{const o={px:100,sf:1,rsi:29,pe:null},t=(c,st,ev,p)=>compareTest(o,c,st,ev,p);return [t(['px','>',100]),t(['px','<',99]),t(['pe','<',50]),t(['px','x>',95],{v:{px:90},sf:1}),t(['px','x>',95],{v:{px:96},sf:1}),t(['px','x<',105],{v:{px:110},sf:1}),t(['px','x>',95],{v:{px:96},sf:1},{},[90,97]),t(['px','x>',95],null),compareTest({px:50,sf:2},['px','x<',60],{v:{px:104},sf:1}),t(['results','new'],null,{results:1})]}""");T('alert tests',z==[True,False,False,True,False,True,True,False,False,True],z)
    # ---- the page itself: watchlists
    go('watchlist');T('old list kept',ev("watch")==['RELIANCE','HDFCBANK','TCS'])
    click('[data-compare-view="new"]');g.fill('#compare-lname','<b>Banks</b>');g.keyboard.press('Enter');g.wait_for_timeout(400);T('list made','<b>Banks</b> 0' in tx('main'))
    click('[data-compare-view="paste"]');g.fill('#compare-psym','SBIN, AXISBANK\nHDFC Bank\nnope');click('.compare-paste .btn.go',600);T('paste',ev("compareIn(compareWl.cur)")==['SBIN','AXISBANK','HDFCBANK'] and 'nope' in tx('.compare-say'),tx('.compare-say'));T('watch untouched',ev("store.get('watch',0)||watch")==['RELIANCE','HDFCBANK','TCS'])
    click('[data-compare-order]');click('[data-compare-move="HDFCBANK|0"]');click('[data-compare-move="HDFCBANK|1"]');T('move',ev("compareIn(compareWl.cur)")==['SBIN','HDFCBANK','AXISBANK'],ev("compareIn(compareWl.cur)"));T('focus kept',ev("document.activeElement.dataset.compareMove")=='HDFCBANK|1');click('[data-compare-order]')
    click('[data-compare-edit="SBIN"]');g.fill('#compare-nt','Wait for <script>results');g.fill('#compare-tg','psu, core, psu');g.fill('#compare-ad','2026-06-01');g.fill('#compare-ap','500');click('.compare-ed .btn.go');T('note','Wait for <script>results' in tx('main') and ev("compareNotes.SBIN.tags")==['psu','core']);T('since',near(ev("compareSince(BY.SBIN,compareAdded[compareWl.cur].SBIN)"),(float(PX['SBIN']['px'])/500-1)*100))
    click('[data-compare-tag="psu"]');T('tag filter',tx('.tbar b')=='1 stock');click('[data-compare-tag=""]');click('[data-compare-sort="w|pe"]');T('sorted',g.locator('.compare-wt th[aria-sort]').count()==1);click('[data-compare-sort="w|"]')
    click('[data-compare-pick]');g.check('[data-compare-col="roce"]');g.wait_for_timeout(300);T('column','ROCE' in tx('.compare-wt thead'));click('[data-compare-pick]');g.screenshot(path='/tmp/compare/t_watch.png',full_page=True)
    click('[data-compare-out="SBIN"]');T('removed',ev("compareIn(compareWl.cur).length")==2);click('[data-compare-undo]');T('undo',ev("compareIn(compareWl.cur)[0]")=='SBIN' and ev("compareAdded[compareWl.cur].SBIN.px")==500)
    go('stock-infy-overview',900);click('[data-star="INFY"]');T('star goes to main',ev("watch[0]")=='INFY' and ev("compareAdded.main.INFY.px")==float(PX['INFY']['px']) and not ev("!!compareAdded.main.INFY.old"))
    # ---- portfolio page
    go('portfolio');T('empty',"Enter what you own" in tx('main'));g.fill('#compare-hadd-q','tcs');g.wait_for_timeout(200);g.keyboard.press('Enter');g.fill('#compare-hq','10');g.fill('#compare-ha','-3');click('.compare-add .btn.go');T('bad price refused','above zero' in tx('#compare-herr'));g.fill('#compare-ha','3000');click('.compare-add .btn.go');T('added',ev("store.get('holdings',0)")==[{'s':'TCS','q':10,'avg':3000}],ev("store.get('holdings',0)"))
    click('[data-compare-view="import"]');open('/tmp/compare/h.csv','w').write('Instrument,Qty.,Avg. cost\nTCS,10,2000\nHDFCBANK,40,1500\nTATASTEL,100,120\nLIQUIDBEES,2,1000\n20MICRONS,40000,150\nIDEA,500,9\n');g.set_input_files('#compare-file','/tmp/compare/h.csv');click('.compare-paste .btn.go',700);T('preview','4 holdings matched' in tx('#compare-preview') and '2 lines left out' in tx('#compare-preview'),tx('#compare-preview')[:300]);T('nothing saved yet',ev("compareHold.length")==1);T('suggestion',g.locator('[data-compare-near$="|TATASTEEL"]').count()==1);g.screenshot(path='/tmp/compare/t_import.png',full_page=True)
    click('[data-compare-take="add"]',600);T('merged',ev("compareHold.find(x=>x.s==='TCS')")=={'s':'TCS','q':20,'avg':2500});click('[data-compare-undo]');T('import undone',ev("store.get('holdings',0)")==[{'s':'TCS','q':10,'avg':3000}])
    ev("h=>{compareSetHold(h,h.map(x=>x.s));render()}",[{'s':'TCS','q':20,'avg':2500},{'s':'HDFCBANK','q':40,'avg':1500},{'s':'20MICRONS','q':40000,'avg':150},{'s':'IDEA','q':500,'avg':9},{'s':'VISL','q':10,'avg':15}]);g.wait_for_timeout(500);click('[data-compare-chart]',2500);T('chart',g.locator('#compare-pc svg').count()==1);g.screenshot(path='/tmp/compare/t_pf.png',full_page=True)
    ev("BY.TCS.sf=2;render()");g.wait_for_timeout(400);T('split flagged','had a split' in tx('main'));click('[data-compare-split="TCS"]');T('split applied',ev("compareHold.find(x=>x.s==='TCS')")=={'s':'TCS','q':40,'avg':1250});ev("BY.TCS.sf=null;compareHeld.TCS.sf=1;compareSetHold(compareHold,[])")
    click('[data-compare-hedit="IDEA"]');g.fill('#compare-eq','600');g.keyboard.press('Enter');g.wait_for_timeout(400);T('edited',ev("compareHold.find(x=>x.s==='IDEA').q")==600);click('[data-compare-hdel="IDEA"]');T('deleted',ev("compareHold.length")==4);click('[data-compare-undo]');T('delete undone',ev("compareHold.length")==5)
    # ---- phone width in the dark
    m=b.new_context(viewport=dict(width=390,height=850),color_scheme='dark',storage_state=ctx.storage_state()).new_page();m.on('pageerror',lambda e:errs.append(str(e)))
    for h in('portfolio','watchlist','alerts','backup','compare','stock-tcs-peers'):
        m.goto('about:blank');m.goto(U+'#'+h);m.wait_for_timeout(2200);T('width '+h,m.evaluate('document.documentElement.scrollWidth')<=390);m.screenshot(path=f'/tmp/compare/m_{h}.png',full_page=True)
        small=m.evaluate("()=>[...document.querySelectorAll('main button,main select,main input:not([type=checkbox])')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<32).map(e=>e.outerHTML.slice(0,80))");T('control height '+h,not small,small[:3])
    # ---- alerts
    go('alerts');click('.compare-af .btn.go');T('level needed','Enter a number' in tx('#compare-aerr'));lv=float(PX['INFY']['px']);g.fill('#compare-asym-q','infosys');g.wait_for_timeout(200);g.keyboard.press('Enter');g.wait_for_timeout(400);g.select_option('#compare-co0','x>');g.fill('#compare-cv0',str(lv+5));click('[data-compare-cadd]');T('kept value',g.input_value('#compare-cv0')==str(lv+5) and g.input_value('#compare-co0')=='x>');g.select_option('#compare-ck1','rsi');g.wait_for_timeout(300);g.fill('#compare-cv1','1');click('.compare-af .btn.go',700);T('alert saved',ev("alerts[0].c.length")==2 and ev("alerts[0].s")=='INFY',ev('alerts[0]'))
    g.select_option('#compare-scope','@watch');g.wait_for_timeout(300);g.select_option('#compare-ck0','filing');g.wait_for_timeout(300);click('.compare-af .btn.go',900);T('group alert',ev("alerts[0].s")=='@watch' and ev("alerts[0].c[0][1]")=='new');T('no false trigger',ev("compareLog.length")==0,ev("compareLog"))
    # a new evening: Infosys rises through the level and a filing appears
    def later(route):
        def f(ro):
            r=ro.fetch();t=r.text()
            if 'market' in ro.request.url: j=json.loads(t);j['asOf']='2026-12-28T15:38';j['days']=j['days'][1:]+['20261228'];j['feed']=[['2026-12-28','TCS','Press Release','A <b>new</b> order','https://example.com/x.pdf']]+j['feed'];t=json.dumps(j)
            else: t=re.sub(r'(?m)^INFY,[^,]*',f'INFY,{lv+20}',t)
            ro.fulfill(status=200,body=t)
        g.route('**/data/market.json',f);g.route('**/data/prices.csv',f)
    later(1);g.goto('about:blank');g.goto(U+'#home');g.wait_for_timeout(3000);T('badge',g.locator('.compare-badge').count()==1 and tx('.compare-badge').startswith('2'),ev('JSON.stringify([compareLog,MENU.alerts])'));click('#menu a[href="#alerts"]',500);T('triggered list',"Infosys" in tx('.compare-hot') and 'A <b>new</b> order' in tx('.compare-hot'),tx('main')[:400]);T('badge gone',g.locator('.compare-badge').count()==0);g.screenshot(path='/tmp/compare/t_alerts.png',full_page=True)
    g.goto('about:blank');g.goto(U+'#alerts');g.wait_for_timeout(2500);T('moved to history',g.locator('.compare-hot').count()==0 and 'A <b>new</b> order' in tx('main') and ev("compareLog.length")==2)
    # ---- backup
    go('backup');
    with g.expect_download() as d: g.click('[data-compare-bk="file"]')
    raw=open(d.value.path()).read();J=json.loads(raw);T('backup file',J['app']=='stock-desk' and len(J['holdings'])==5 and J['notes']['SBIN']['tags']==['psu','core'])
    before=ev("JSON.stringify([watch,compareWl,compareNotes,compareHold,compareAdded])")
    for t,m in(('nonsense','not valid JSON'),('{"a":1}','does not come from this app'),(json.dumps({**J,'version':9}),'newer version')): g.fill('#compare-btext',t);click('[data-compare-form="open"] .btn');T('refused '+m,m in tx('.compare-say'),tx('.compare-say'))
    evil={**J,'watch':['TCS','<img>','SBIN'],'holdings':J['holdings']+[{'s':'ITC','q':5,'avg':400},{'s':'"><img onerror=x>','q':1,'avg':1},{'s':'SBIN','q':'9','avg':1}],'screens':{'<i>x</i>':[['roe','>','"><b>']],'ok':[['roe','>',15]]},'ratios':['constructor','pe'],'alerts':[{'s':'TCS','k':'__proto__','op':'>','v':1},{'s':'TCS','k':'pe','op':'<','v':10}],'notes':{'__proto__':{'t':'x'},'ITC':{'t':'n','tags':['a']}}}
    g.fill('#compare-btext',json.dumps(evil));click('[data-compare-form="open"] .btn',500);T('nothing changed on opening',ev("JSON.stringify([watch,compareWl,compareNotes,compareHold,compareAdded])")==before);T('unreadable counted','3 entries' in tx('main') or '2 entries' in tx('main'),tx('main'));g.screenshot(path='/tmp/compare/t_backup.png',full_page=True)
    click('[data-compare-form="restore"] .btn.go');T('no choice, no change','Choose at least one' in tx('.compare-say'))
    g.select_option('#compare-r-holdings','merge');g.select_option('#compare-r-notes','merge');g.select_option('#compare-r-screens','swap');click('[data-compare-form="restore"] .btn.go',600);T('holdings merged',ev("compareHold.length")==6 and ev("compareHold.find(x=>x.s==='TCS').q")==40);T('watch left alone',ev("watch.length")==4);T('bad screen dropped',ev("Object.keys(saved)")==['ok']);T('notes merged',ev("Object.keys(compareNotes).sort()")==['ITC','SBIN'])
    click('[data-compare-bk="undo"]',600);T('import undone',json.loads(ev("JSON.stringify([watch,compareWl,compareNotes,compareHold,compareAdded])"))==json.loads(before),(before,ev("JSON.stringify([watch,compareWl,compareNotes,compareHold,compareAdded])")))
    ev("localStorage.clear()");g.goto('about:blank');g.goto(U+'#backup');g.wait_for_timeout(2500);g.fill('#compare-btext',raw);click('[data-compare-form="open"] .btn',500)
    for s in g.locator('[id^="compare-r-"]').all(): s.select_option('swap')
    click('[data-compare-form="restore"] .btn.go',900);T('queries kept',J['queries']=={'saved':{},'own':[]} and ev("(()=>{store.set('scr.saved',{a:{text:'ROE > 15',liq:true}});const x=compareOpen(JSON.stringify(compareData()));COMPARE_PARTS.queries[5]({saved:{},own:[]});compareApply(x.parts,k=>k==='queries'&&'merge');const y=store.get('scr.saved',{}).a.text;store.set('scr.saved',{});return y})()")=='ROE > 15');T('full restore',ev("compareHold.length")==5 and ev("compareWl.order.length")==2 and ev("compareNotes.SBIN.t")=='Wait for <script>results' and ev("alerts.length")==len(J['alerts']))
    # ---- compare page controls, link and Excel
    go('compare',1500);click('[data-compare-range="5Y"]',500);click('[data-compare-nifty]',500);click('[data-compare-year="roce"]',500);T('controls',g.get_attribute('[data-compare-range="5Y"]','aria-pressed')=='true' and 'Return on capital, %' in tx('main'));click('[data-compare-year="rev"]');click('[data-compare-index]');T('index',g.locator('#compare-yc svg').count()==1)
    g.select_option('#compare-g','IT services');g.wait_for_timeout(500);click('[data-compare-group]',900);T('group',ev("cmp")==ev("compareGroup('IT services','Large').map(o=>o.s)") and len(ev('cmp'))==5);click('[data-compare-copy]');T('link',ev("navigator.clipboard.readText()").endswith('#compare-tcs-infy-hcltech-wipro-techm'),ev("navigator.clipboard.readText()"))
    click('[data-compare-del="WIPRO"]',700);T('removed one',len(ev('cmp'))==4);go('compare-hdfcbank-tatasteel',1800);T('link opened',ev('cmp')==['HDFCBANK','TATASTEEL'] and 'not alike' in tx('main') and len(ev("store.get('cmp',0)"))==4);g.screenshot(path='/tmp/compare/t_unlike.png',full_page=True);T('no unfair marks',ev("['pe','opm','roe','de'].every(k=>!compareRank([BY.HDFCBANK,BY.TATASTEEL],k))"));click('[data-compare-mine]',900);T('own comparison back',len(ev('cmp'))==4)
    ev("()=>{window.__f=[];downloads={save:async x=>{const b=new Uint8Array(await x.data.arrayBuffer());__f.push([x.filename,Array.from(b)])}};return render()}");g.wait_for_timeout(1200);click('[data-compare-xl="compare"]',700);go('portfolio',700);click('[data-compare-xl="hold"]',700);go('watchlist',700);click('[data-compare-xl="watch"]',700)
    import openpyxl
    for n,by in ev('__f'):
        wb=openpyxl.load_workbook(io.BytesIO(bytes(by)));print(n,[(w.title,w.max_row,w.max_column) for w in wb]);
        if n.startswith('compare'): v={r[0].value:r for r in wb['Figures'].iter_rows()};T('excel figure',near(v['Return on equity'][2].value,float(F['TCS']['roe'])),v['Return on equity'][2].value);T('excel return',near(wb['Returns']['D4'].value,ev("async()=>compareReturns([BY.TCS],[await api.prices('TCS')],'1Y').use[0].ret"),1e-3))
    T('excel files',len(ev('__f'))==3)
    # ---- blocked storage is reported
    ev("()=>{Storage.prototype.setItem=()=>{throw new Error('full')}}");go('portfolio',500);click('[data-compare-hdel="IDEA"]');T('storage failure told','refused to save' in tx('.compare-say'),tx('.compare-say'))
    T('no false alert after a restore',ev('compareLog.every(x=>!/^Already/.test(x.more))'),ev('compareLog'))
    # every company page and peers draw without error
    bads=ev("()=>{const out=[];for(const o of S){try{const h=V.peers(o);if(/NaN|undefined|Infinity|\\[object/.test(h))out.push(o.s+' text')}catch(e){out.push(o.s+' '+e.message)}}redraw=[];return out}");T('peers for all',not bads,bads[:10]);print('no peers',ev("S.filter(o=>!comparePeers(o).length).map(o=>o.s)").__len__(),'with segments',ev("Object.keys(compareInfo.seg).length"))
print('passed',ok,'failed',bad,'page errors',errs or 'none')
