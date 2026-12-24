from t import *
n=0
def ok(name,v):
    global n;n+=1;print('ok  ' if v else 'FAIL',name,'' if v else v)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    def page(w=1366,h=768,cs='light',watch=None,block=False,hold=None):
        g=b.new_context(viewport=dict(width=w,height=h),color_scheme=cs).new_page();g.on('pageerror',lambda e:print('PAGE ERROR',e))
        g.route('**/core.js*',lambda r:r.fulfill(body=patched,content_type='text/javascript'))
        if block: g.route('**/xdata/home/**',lambda r:r.abort())
        import json
        g.add_init_script(f"if(!localStorage.t){{localStorage.t=1;{'' if watch is None else 'localStorage.setItem(`desk2.watch`,'+repr(json.dumps(watch))+');'}{'' if hold is None else 'localStorage.setItem(`desk2.holdings`,'+repr(json.dumps(hold))+');'}}}")
        g.goto('http://127.0.0.1:8211/');g.wait_for_timeout(1300);return g
    T=lambda g,s:g.inner_text(s)
    g=page();ok('example notice','examples' in T(g,'#home-mine'));g.screenshot(path='/tmp/home/a_default.png')
    # nav search by keyboard
    g.keyboard.press('/');g.keyboard.type('relaince');ok('nav result','RELIANCE' in T(g,'#find-q-l'));g.keyboard.press('Enter');g.wait_for_timeout(500);ok('opens company',g.url.endswith('#stock-reliance'))
    g.keyboard.press('Control+k');g.keyboard.type('tata');g.keyboard.press('ArrowDown');g.keyboard.press('ArrowDown');ok('active option',g.get_attribute('#find-q','aria-activedescendant')=='find-q-2');g.screenshot(path='/tmp/home/a_nav.png');g.keyboard.press('Escape');g.keyboard.press('Escape')
    g.focus('#find-q');ok('recent shown','Recent' in T(g,'#find-q-l') and 'RELIANCE' in T(g,'#find-q-l'));g.click('[data-home-clear]');ok('recent cleared',g.is_hidden('#find-q-l'))
    g.fill('#find-q','');g.type('#find-q','tcs results');g.keyboard.press('Enter');g.wait_for_timeout(400);ok('tab link',g.url.endswith('#stock-tcs-financials'))
    g.type('#find-q','realty');g.keyboard.press('Enter');g.wait_for_timeout(400);ok('sector opens stocks',g.url.endswith('#stocks') and g.input_value('#asec')=='Realty')
    g.type('#find-q','steel');g.keyboard.press('Enter');g.wait_for_timeout(200);ok('industry lists companies','Largest in Steel' in T(g,'#find-q-l') and 'JSWSTEEL' in T(g,'#find-q-l'));g.keyboard.press('Escape');g.keyboard.press('Escape')
    g.type('#find-q','fast growers');g.keyboard.press('Enter');g.wait_for_timeout(500);ok('screen opens',g.url.endswith('#screener') and g.input_value('#preset')=='p:Fast growers')
    g.type('#find-q','watchlist');g.keyboard.press('Enter');g.wait_for_timeout(400);ok('page opens',g.url.endswith('#watchlist'))
    g.type('#wadd-q','steel');ok('pick box has only companies','Sectors' not in T(g,'#wadd-q-l'));g.fill('#wadd-q','hul');g.keyboard.press('Enter');g.wait_for_timeout(300);ok('watchlist add still works','Hindustan Unilever' in T(g,'#t-watch'))
    g.goto('http://127.0.0.1:8211/#home');g.wait_for_timeout(500)
    for s,want in(('[data-home-per="r1y"]','Sectors, 1 year'),('[data-home-size="Large"]','Biggest gainers')): g.click(s);ok(s,want in T(g,'#home-mkt') and g.evaluate('document.activeElement.getAttribute("aria-pressed")')=='true')
    for k in('hi','lo'): g.click(f'[data-home-list="{k}"]');ok('list '+k,'52-week' in T(g,'#home-list'))
    g.click('[data-home-big=""]');ok('all results','Ansal' in T(g,'#home-res'))
    for k,w in(('d','ex-dividend'),('r','results'),('s','split')): g.click(f'[data-home-act="{k}"]');ok('dates '+k,w in T(g,'#home-act'))
    for k in g.evaluate('Object.keys(HOME_TYPES)'): g.click(f'[data-home-feed="{k}"]');ok('filings '+k,g.locator('#home-feed li').count()>0)
    g.click('[data-home-feed=""]');a=g.locator('#home-feed li').count();g.click('[data-home-more]');ok('show more',g.locator('#home-feed li').count()>a);g.check('[data-home-mine]');ok('only mine',set(g.evaluate("[...document.querySelectorAll('#home-feed li .co')].map(a=>a.hash.slice(7).split('-')[0])"))<={'reliance','hdfcbank','tcs','hindunilvr'})
    g.close()
    g=page(watch=[]);ok('empty state','no sign-up' in T(g,'#home-mine'));g.screenshot(path='/tmp/home/a_empty.png');g.click('[data-home-quick="INFY"]' if g.locator('[data-home-quick="INFY"]').count() else '[data-home-quick]');g.type('#homeadd-q','zomato');g.keyboard.press('Enter');g.wait_for_timeout(200)
    g.click('.home-add summary');g.fill('#homelist','HUL, Tata Steel, L&T\nqwertyuiop');g.click('[data-home-paste]');g.wait_for_timeout(200);m=T(g,'#homelistmsg');ok('paste '+m,'HINDUNILVR' in m and 'LT' in m and 'qwertyuiop' in m);g.click('.home-add p .link');g.wait_for_timeout(300);w=g.evaluate("JSON.parse(localStorage['desk2.watch'])");ok('saved '+str(w),len(w)==5 and 'ETERNAL' in w);g.close()
    g=page(block=True);g.wait_for_timeout(3500);ok('no data files','did not load' in T(g,'#home-res') and g.locator('#home-feed li').count()>0);g.close()
    # crossings of the 200-day average against a full recount
    g=page();print('crossings',g.evaluate('''async()=>{const c=S.filter(o=>!o.thin&&o.mc>20000&&o.v200!=null&&Math.abs(o.v200)<=Math.abs(o.chg)+.8).slice(0,12).map(o=>o.s);const r=await homeCross(c);return Object.entries(r).map(([s,x])=>[s,x[0],x[1].toFixed(2),BY[s].px,BY[s].chg,BY[s].v200])}'''))
    g.goto('http://127.0.0.1:8211/#home')
    print(g.evaluate('''()=>{const a=S.filter(o=>!o.thin&&o.mc);return [a.filter(o=>o.chg>0).length,a.filter(o=>o.chg<0).length]}'''));g.close()
    syms=['TCS','NETWORK18','HONASA','BOSCHLTD','GMDCLTD','IOC','RAJESHEXPO','ADANIENT','JUBLINGREA','M&M','SJVN','ENRIN'];h=[dict(s='IOC',q=200,avg=120),dict(s='TCS',q=10,avg=3000)]
    for w,hh,cs in((1366,768,'light'),(1366,768,'dark'),(720,900,'light'),(390,850,'dark')):
        g=page(w,hh,cs,syms,hold=h);g.screenshot(path=f'/tmp/home/f_{w}_{cs}.png',full_page=True);ok(f'width {w}',g.evaluate('document.documentElement.scrollWidth')<=w)
        if w==390: g.click('#homefind-q');g.type('#homefind-q','hdfc');g.screenshot(path='/tmp/home/a_390.png')
        small=g.evaluate("[...document.querySelectorAll('#homeroot button,#homeroot .home-screens a')].filter(e=>e.offsetHeight&&e.offsetHeight<36).map(e=>e.textContent)");ok(f'control height {small}',not small)
        t=g.evaluate("[...new Set([...document.querySelectorAll('#homeroot *')].filter(e=>e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType==3&&n.data.trim())&&!e.closest('svg')&&parseFloat(getComputedStyle(e).fontSize)<13.5).map(e=>e.className+e.textContent.slice(0,20)))]");ok(f'text size {t}',not t);g.close()
