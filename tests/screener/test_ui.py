"""Presses every new control in a real browser. python3 test_ui.py"""
import threading,functools,http.server,sys,json
from playwright.sync_api import sync_playwright
W='/home/claude/work/screener/web/';U='http://127.0.0.1:8212/'
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',8212),functools.partial(H,directory=W));threading.Thread(target=s.serve_forever,daemon=True).start()
ok=bad=0
def t(n,c,x=''):
    global ok,bad
    if c: ok+=1
    else: bad+=1;print('FAIL',n,x)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);er=[]
    def new(init='',**k):
        c=b.new_context(viewport=dict(width=k.get('w',1366),height=850),color_scheme=k.get('cs','light'),permissions=['clipboard-read','clipboard-write']);g=c.new_page();g.on('pageerror',lambda e:er.append(str(e)+(e.stack or "")[:300]));init and g.add_init_script(init);return g
    g=new();g.goto(U+'#screener');g.wait_for_selector('#scrout');w=lambda ms=450:g.wait_for_timeout(ms)
    n=lambda:g.inner_text('.scr-count strong');q=lambda:g.input_value('#scr-q')
    def put(x): g.fill('#scr-q',x);g.keyboard.press('Escape');w()
    t('start',n()=='115 stocks',n())
    # text to rules and back
    put('ROCE > 30 AND P/E < Industry P/E');t('two rules',g.locator('.scr-rule').count()==2);t('measure value',g.input_value('#scr-v1')=='i:pe')
    a=n();g.fill('#scr-v0','20');w();t('rule to text',q()=='ROCE > 20 AND P/E < Industry P/E',q());t('count moved',n()!=a);t('focus kept',g.evaluate('document.activeElement.id')=='scr-v0')
    g.select_option('#scr-o0','<=');w(100);t('op',q().startswith('ROCE <= 20'));g.select_option('#scr-l0','de');w(100);t('measure',q().startswith('Debt to equity <= 20'))
    g.click('[data-scr-kind="1"]');w(100);t('to number',q().endswith('P/E < 0'),q());g.click('[data-scr-new]');w(100);t('add',g.locator('.scr-rule').count()==3);g.click('[data-scr-del="1"]');w(100);t('delete',q()=='Debt to equity <= 20 AND ROE >= 15',q())
    put('ROCE > 20 AND (P/E < 25 OR Dividend yield > 3) AND Debt to equity < 0.5');t('complex',"simple list can't hold" in g.inner_text('#scr-rules'));t('complex terms',g.locator('.scr-term').count()==3)
    c=n();put('ROCE > 20 AND (P/E < 25');t('error',"never closed" in g.inner_text('#scr-info') and n()==c);t('mark',g.inner_text('#scr-info mark')=='(');g.click('[data-scr-goto]');t('go to',g.evaluate("(e=>e.value.slice(e.selectionStart,e.selectionEnd))(document.querySelector('#scr-q'))")=='(')
    put('ROCE > 20 AND Det to equity < 1');t('did you mean',g.locator('.scr-try button').first.inner_text()=='Debt to equity',g.inner_text('#scr-info'));g.locator('.scr-try button').first.click();w();t('swap',q()=='ROCE > 20 AND Debt to equity < 1',q());t('works',g.locator('.scr-rule').count()==2)
    # typing with suggestions
    g.fill('#scr-q','');g.click('#scr-q');g.keyboard.type('debt to eq');w(80);t('list',g.locator('.scr-ac [role=option]').first.inner_text().startswith('Debt to equity'));g.keyboard.press('Enter');g.keyboard.type('< 0.5 an');w(60);g.keyboard.press('Tab');g.keyboard.type('sales growth 3');w(60);g.keyboard.press('ArrowDown');g.keyboard.press('ArrowUp');g.keyboard.press('Enter');g.keyboard.type('> 10');w();t('typed',q()=='Debt to equity < 0.5 AND Sales growth 3Y > 10',q());g.keyboard.press('Escape')
    # effect, sectors, filters
    g.click('.scr-count [data-scr-tab=rules]');t('effect table',g.locator('#scrout tbody tr').count()==3);L=g.evaluate('scrEffect().map(e=>e.left)');t('left ends at count',L[-1]==g.evaluate('scrHits.rows.length'))
    e=g.evaluate("(()=>{const e=scrEffect()[0].only,n=scrHits.rows.length,a=ScrLang.parse('Sales growth 3Y > 10',scrNames);return [e+n,scrHits.pool.filter(o=>ScrLang.run(a,k=>scrVal(o,k))===true).length]})()");t('added if removed',e[0]==e[1],e)
    g.click('.scr-count [data-scr-tab=sectors]');x=g.locator('[data-scr-sec]').first;nm=x.inner_text();x.click();w(100);t('sector',g.input_value('#scr-sec')==nm);g.select_option('#scr-ind',index=1);w(100);t('industry',g.evaluate('scrHits.pool.every(o=>o.ind===scrQ.ind)'));g.select_option('#scr-ind','');g.select_option('#scr-sec','');g.uncheck('#scr-liq');w(100);t('thin',g.evaluate('scrHits.pool.length')==2663);g.check('#scr-liq')
    # own ratio
    g.click('.scr-nav [data-scr-panel=ratio]');g.fill('#scr-rn','P/E');g.fill('#scr-rq','Cash / Market cap * 100');g.click('[data-scr-form=ratio] .go');t('name taken','letter' in g.inner_text('#scr-rmsg') or 'already' in g.inner_text('#scr-rmsg'))
    g.fill('#scr-rn','Sales');g.click('[data-scr-form=ratio] .go');t('name taken 2','already' in g.inner_text('#scr-rmsg'));g.fill('#scr-rn','Cash share');g.fill('#scr-rq','Cash share * 2');g.keyboard.press('Escape');g.click('[data-scr-form=ratio] .go');t('self',"know" in g.inner_text('#scr-rmsg'))
    g.fill('#scr-rq','Cash / Market cap * 100');g.keyboard.press('Escape');w();t('preview','RELIANCE' in g.inner_text('#scr-rmsg'));g.select_option('#scr-ru','%');g.click('[data-scr-form=ratio] .go');t('saved','Saved' in g.inner_text('#scr-rmsg'),g.inner_text('#scr-rmsg'))
    v=g.evaluate("[scrVal(BY.TCS,'c:Cash share')-BY.TCS.cash/BY.TCS.mc*100,scrVal(BY.JPL,'c:Cash share'),S.filter(o=>o.cash==null&&scrVal(o,'c:Cash share')!=null).length]");t('ratio value, missing stays missing',abs(v[0])<1e-9 and v[1] is None and v[2]==0,v)
    put('Cash share > 20 AND ROCE > 15');t('ratio in rules',g.locator('.scr-rule').count()==2 and g.input_value('#scr-l0')=='c:Cash share');t('ratio column','Cash share' in g.inner_text('.scr-tab thead'));g.click('[data-scr-sort="scr|c:Cash share"]');z=g.evaluate("scrT.scr.sorted.map(o=>scrVal(o,'c:Cash share'))");t('ratio sort',z==sorted(z,reverse=True));g.locator('.scr-cell').first.click();t('working','Cash / Market cap' in g.inner_text('#scr-work'));g.click('[data-scr-close]')
    g.click('[data-scr-redit="Cash share"]');g.fill('#scr-rn','Cash part');g.click('[data-scr-form=ratio] .go');w();t('rename follows',q()=='Cash part > 20 AND ROCE > 15',q())
    g.click('[data-scr-copyl]');w(100);u=g.evaluate('navigator.clipboard.readText()');t('link','#screener?q=' in u and 'Cash%20part' not in u,u);cnt=n()
    g.click('[data-scr-rdel="Cash part"]');w();t('deleted ratio gives error',"don't know" in g.inner_text('#scr-info'))
    # columns
    put('ROCE > 20');g.select_option('[data-scr-set=scr]','Past years');t('set','Sales FY24' in g.inner_text('.scr-tab thead'));g.click('[data-scr-pick=scr]');g.keyboard.type('piotro');w(60);g.keyboard.press('Enter');w(60);t('add column','Piotroski' in g.inner_text('.scr-tab thead'));t('my columns',g.input_value('[data-scr-set=scr]')=='My columns');k=g.evaluate('scrT.scr.own.length');g.locator('[data-scr-rm]').first.click();t('remove column',g.evaluate('scrT.scr.own.length')==k-1);f=g.evaluate('scrT.scr.own[1]');g.click('[data-scr-mv="scr|1|-1"]');t('move column',g.evaluate('scrT.scr.own[0]')==f)
    g.click('[data-scr-copy=scr]');w(100);c=g.evaluate('navigator.clipboard.readText()').split('\n');t('copy',len(c)==g.evaluate('scrHits.rows.length')+1)
    g.locator('[data-scr-work$="|fs"]').first.click();t('nine tests',g.locator('#scr-work tbody tr').count()==9);g.screenshot(path='/tmp/screener/work.png')
    # saved screens, ready-made, help
    g.click('.scr-query [data-scr-panel=saved]');g.fill('#scr-name','My test');g.keyboard.press('Enter');w(60);t('save','Saved' in g.inner_text('#scr-savemsg'));put('P/E < 5');g.click('[data-scr-load="My test"]');w(60);t('load',q()=='ROCE > 20');g.reload();g.wait_for_selector('#scrout');t('kept after reload',q()=='ROCE > 20');g.click('.scr-nav [data-scr-panel=saved]');g.click('[data-scr-unsave="My test"]');t('unsave',g.locator('[data-scr-load]').count()==0)
    g.click('.scr-nav [data-scr-panel=lib]');tot=0
    for gr in g.locator('[data-scr-g]').all_inner_texts():
        g.click(f'[data-scr-g="{gr}"]')
        for nm in g.locator('[data-scr-lib]').all_inner_texts():
            i=[x.split(' ')[0] for x in g.locator('.scr-lib small').all_inner_texts()][g.locator('[data-scr-lib]').all_inner_texts().index(nm)]
            g.click(f'[data-scr-lib="{nm}"]');w(40);t('screen '+nm,g.locator('.scr-err').count()==0 and n().split(' ')[0]==i and nm in g.inner_text('#scr-info'),(n(),i));tot+=1
    t('at least 25',tot==35);g.screenshot(path='/tmp/screener/lib.png',full_page=True)
    g.click('.scr-nav [data-scr-panel=help]');g.fill('#scr-hq','receivable');w(60);t('help','Receivable days last year' in g.inner_text('#scr-hl'));o=q();g.locator('[data-scr-ins]').first.click();w(60);t('insert',q()!=o and g.locator('.scr-err').count()==0,q());g.screenshot(path='/tmp/screener/help.png')
    put('ROCE > 900');t('empty','No stock passes' in g.inner_text('#scrout'));g.click('[data-scr-clear]');w();t('clear',q()=='' and g.evaluate('scrHits.rows.length==scrHits.pool.length'))
    # shared link in a fresh browser
    h=new();h.goto(u);h.wait_for_selector('#scrout');t('link opens',h.inner_text('.scr-count strong')==cnt and 'shared link' in h.inner_text('#scr-info'),h.inner_text('.scr-count strong')+cnt)
    h.goto(U+'#home');h.wait_for_selector('[data-screen]');h.evaluate("location.hash='screener?q='+encodeURIComponent('P/E < 5')+'&size=Large'");h.wait_for_timeout(500);t('link while open',h.input_value('#scr-q')=='P/E < 5' and h.input_value('#scr-size')=='Large')
    h.goto(U+'#screener?q=%3Cimg%20src%3Dx%20onerror%3Dalert(1)%3E');h.wait_for_timeout(500);t('bad link is text',h.locator('#view img').count()==0 and h.locator('.scr-err').count()==1);h.goto(U+'#screener?q=%E0%A4%A');h.wait_for_timeout(400);t('broken link',h.locator('#scr-q').count()==1)
    # home links and older rules
    h.goto(U+'#home');h.wait_for_selector('[data-screen]');m=h.evaluate("Object.fromEntries(Object.entries(SCREENS).map(([n,[d,r]])=>[n,S.filter(o=>!o.thin&&pass(o,r)).length]))")
    for nm in m:
        h.goto(U+'#home');h.wait_for_selector('[data-screen]');h.click(f'[data-screen="{nm}"]');h.wait_for_selector('#scrout');h.wait_for_timeout(60);t('home '+nm,h.inner_text('.scr-count strong').split(' ')[0].replace(',','')==str(m[nm]),(h.inner_text('.scr-count strong'),m[nm]))
    h=new("localStorage.setItem('desk2.rules','[[\"roe\",\">\",30]]');localStorage.setItem('desk2.scr','{\"sec\":\"Healthcare\",\"size\":\"\"}');localStorage.setItem('desk2.screens','{\"Old one\":[[\"pe\",\"<\",9]]}')");h.goto(U+'#screener');h.wait_for_selector('#scrout');t('old rules',h.input_value('#scr-q')=='ROE >= 30' and h.input_value('#scr-sec')=='Healthcare',h.input_value('#scr-q'));h.click('.scr-nav [data-scr-panel=saved]');h.click('[data-scr-loadold="Old one"]');h.wait_for_timeout(80);t('old saved',h.input_value('#scr-q')=='P/E <= 9')
    # all stocks
    g.goto(U+'#stocks');g.wait_for_selector('#scr-all table');t('all',n()=='2,663 stocks');g.fill('#scr-aq','tata');w(80);t('name',g.evaluate("scrT.all.rows.length")<40 and g.evaluate('document.activeElement.id')=='scr-aq');g.fill('#scr-aq','');g.select_option('#scr-asec','Healthcare');w(200);g.select_option('#scr-aind',index=1);w(200);g.select_option('#scr-asize','Micro');w(200);t('filters',g.evaluate("scrT.all.rows.every(o=>o.sec=='Healthcare'&&o.ind==all.ind&&o.size=='Micro')&&scrT.all.rows.length>0"))
    for x in ['Main','Valuation','Growth','Quality','Debt','Ownership','Returns','Past years']: g.select_option('[data-scr-set=all]',x);w(40);t('set '+x,g.locator('.scr-tab tbody tr').count()>1)
    g.click('[data-scr-toscreen]');g.wait_for_selector('#scrout');t('to screen',g.input_value('#scr-sec')=='Healthcare' and q()=='');g.goto(U+'#stocks');g.wait_for_selector('#scr-all table');g.select_option('#scr-aind','');w(200);g.select_option('#scr-asize','');w(200);g.select_option('#scr-asec','');w(200);g.click('[data-scr-page="all|1"]');t('page',g.evaluate('scrT.all.page')==1);g.click('[data-scr-sort="all|n"]');t('name sort',g.evaluate('scrT.all.sorted[0].n.localeCompare(scrT.all.sorted[9].n)')<0);g.click('.star >> nth=0');t('star',g.evaluate('watch.length')==4)
    # with Claude and downloads stubs
    h=new("window.__s=[];window.claude={use:async k=>k=='downloads'?{save:async f=>{__s.push([f.filename,await f.data.text()])}}:{json:async()=>window.bad?{query:'Foo > 1'}:{query:'Debt = 0 AND Sales growth 3Y > 15'}}}");h.goto(U+'#screener');h.wait_for_selector('#say');h.fill('#say','debt free');h.click('#sayit');h.wait_for_timeout(300);t('words',h.input_value('#scr-q')=='Debt = 0 AND Sales growth 3Y > 15');h.evaluate('bad=1');h.click('#sayit');h.wait_for_timeout(200);t('bad words','did not turn' in h.inner_text('#saymsg') and h.input_value('#scr-q').startswith('Debt'));h.click('[data-scr-csv=scr]');h.wait_for_timeout(200);f=h.evaluate("__s[0]");t('csv',f and f[1].count('\n')>5 and 'Symbol,Company' in f[1])
    # yearly file missing
    h=new();h.route('**/years.json',lambda r:r.abort());h.goto(U+'#screener');h.wait_for_selector('#scrout',timeout=9000);t('soft fail','did not load' in h.inner_text('#view') and h.locator('.scr-tab').count()==1)
    # every panel at every width
    for W_,cs in((1366,'light'),(720,'light'),(390,'dark'),(390,'light')):
        h=new(w=W_,cs=cs);h.goto(U+'#screener');h.wait_for_selector('#scrout')
        for pn in('lib','saved','ratio','help'):
            h.click(f'.scr-nav [data-scr-panel={pn}]');h.wait_for_timeout(80);o=h.evaluate('document.documentElement.scrollWidth');t(f'{pn} {W_}',o<=W_,o);h.screenshot(path=f'/tmp/screener/{pn}_{W_}_{cs}.png')
        h.click('.scr-nav [data-scr-panel=help]');
        for tb in('rules','sectors','stocks'): h.click(f'.scr-count [data-scr-tab={tb}]');h.wait_for_timeout(60);o=h.evaluate('document.documentElement.scrollWidth');t(f'{tb} {W_}',o<=W_,o);h.locator('#scrout').screenshot(path=f'/tmp/screener/{tb}_{W_}_{cs}.png')
        z=h.evaluate("[...document.querySelectorAll('.scr-query button,.scr-query textarea,.rules button,.rules select,.rules input:not([type=checkbox]),#scrout button,#scrout select,.scr-nav button')].filter(e=>e.offsetHeight&&e.offsetHeight<32).map(e=>e.outerHTML.slice(0,80))");t(f'small controls {W_}',not z,z[:4])
        t(f'small text {W_}',(z:=h.evaluate("[...document.querySelectorAll('#view *')].filter(e=>e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType==3&&n.data.trim())&&e.offsetHeight&&parseFloat(getComputedStyle(e).fontSize)<13.5).map(e=>e.outerHTML.slice(0,80))"))==[],z[:3])
    t('no page errors',not er,er[:5])
    tm=g.evaluate("(()=>{scrMemo.clear();scrMids.clear();scrMagic=null;const a=performance.now();SCR_LIB.forEach(l=>{const x=ScrLang.parse(l[4],scrNames);S.forEach(o=>ScrLang.run(x,k=>scrVal(o,k)))});return Math.round(performance.now()-a)})()")
print(ok,'passed',bad,'failed; all 35 screens run in',tm,'ms')
