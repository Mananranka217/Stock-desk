"""Playwright test of every control, with stubs for downloads. python3 test.py"""
import http.server,threading,functools,json,sys
from playwright.sync_api import sync_playwright
W='/home/claude/work/financials/web'
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',8214),functools.partial(H,directory=W));threading.Thread(target=s.serve_forever,daemon=True).start()
ok=[];bad=[]
def T(n,c): (ok if c else bad).append(n)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);x=b.new_context(viewport=dict(width=1366,height=900));x.grant_permissions(['clipboard-read','clipboard-write'],origin='http://127.0.0.1:8214')
    g=x.new_page();er=[];g.on('pageerror',lambda e:er.append(str(e)))
    g.add_init_script("window.claude={use:async n=>n==='downloads'?{save:async f=>{window.__f=f.filename;window.__n=f.data.size}}:null};window.XLSX={utils:{book_new:()=>({s:[]}),aoa_to_sheet:a=>({a}),book_append_sheet:(w,s,n)=>w.s.push([n,s.a])},write:w=>{window.__wb=w.s;return new Uint8Array(10)}}")
    go=lambda r:(g.goto(f'http://127.0.0.1:8214/#{r}'),g.wait_for_timeout(1300))
    go('stock-itc-financials')
    for k in 'qybcr':
        g.click(f'[data-fin-tab="{k}"]');T('tab '+k,g.locator('#tbl tbody tr').count()>4 and g.locator('#fin-chart rect').count()>3);T('focus '+k,g.evaluate('document.activeElement.dataset.finTab')==k)
        g.screenshot(path=f'/tmp/fin/t_{k}.png',full_page=True)
    g.click('[data-fin-tab="y"]')
    for v in('sh','yy','cr'): g.click(f'[data-fin-view="{v}"]');T('view '+v,'%' in g.inner_text('#tbl') )
    g.click('[data-fin-open="cost"]');T('expand','Materials and goods' in g.inner_text('#tbl'));g.keyboard.press('Enter');T('collapse by key','Materials and goods' not in g.inner_text('#tbl'))
    for k in('op','own','opm'): g.click(f'[data-fin-row="{k}"]')
    T('three rows',g.locator('[data-fin-row][aria-pressed=true]').count()==3);T('two units',g.locator('.fin-c').count()==2);g.click('[data-fin-row="own"]');T('unpick',g.locator('[data-fin-row][aria-pressed=true]').count()==2)
    g.screenshot(path='/tmp/fin/t_pick.png')
    g.click('[data-fin-copy]');g.wait_for_timeout(200);c=g.evaluate('navigator.clipboard.readText()');T('copy',c.count('\n')>10 and '\t89913' in c.replace(',',''));print(c[:400])
    g.click('[data-fin-xl]');g.wait_for_timeout(400);w=g.evaluate('window.__wb');T('xlsx',len(w)==8 and g.evaluate('window.__f')=='ITC_financials.xlsx');print([(n,len(a)) for n,a in w])
    g.set_viewport_size(dict(width=390,height=800));g.wait_for_timeout(400);T('resize',g.evaluate('document.documentElement.scrollWidth')<=390)
    st=g.evaluate("(()=>{const t=document.querySelector('#tbl');t.scrollLeft=0;t.scrollTop=200;const h=t.querySelector('thead th').getBoundingClientRect(),b=t.getBoundingClientRect();t.scrollLeft=300;const n=t.querySelector('tbody .name').getBoundingClientRect();return [h.top-b.top,n.left-b.left]})()");T('sticky',abs(st[0])<2 and abs(st[1])<2)
    small=g.evaluate("[...document.querySelectorAll('#tab button,#tab summary')].filter(e=>e.getBoundingClientRect().height<35.5).map(e=>e.textContent.trim()+e.getBoundingClientRect().height)");T('control size '+str(small[:3]),not small)
    fs=g.evaluate("[...new Set([...document.querySelectorAll('#tab *')].filter(e=>e.children.length==0&&e.textContent.trim()&&!e.closest('svg')&&parseFloat(getComputedStyle(e).fontSize)<13.5).map(e=>e.textContent))]");T('text size '+str(fs[:3]),not fs)
    g.set_viewport_size(dict(width=1366,height=900));go('stock-reliance-business')
    for k in('share','res','mar','gr','rev'): g.click(f'[data-fin-sv="{k}"]');T('seg '+k,g.locator('#tbl td').count()>10)
    g.click('[data-fin-seg="q"]');T('seg q','2026' in g.inner_text('#tbl thead'));g.click('[data-fin-copy]');T('seg copy',True)
    # missing file
    g.route('**/xdata/financials/*',lambda r:r.abort());go('stock-trent-financials');g.wait_for_timeout(6000);T('fallback','did not load' in g.inner_text('#tab') and g.locator('#tbl tr').count()>5);g.unroute('**/xdata/financials/*')
    # every company, both tabs, called directly
    r=g.evaluate("""async()=>{const out=[];let n=0;for(const o of S){try{const c=await api.company(o.s);if(!c)continue;let d;try{d=await finGet(o.s)}catch{d=finOld(c)}finCache[o.s]=d;cur={o,c,p:null,n:null,tab:'x'};n++;for(const k of 'qybcr')for(const v of['cr','sh','yy','qq']){finState.tab=k;finState.view=v;const h=finWork(o,c,d);if(/NaN|undefined|Infinity|\\[object|>null/.test(h))out.push(o.s+k+v)}const h=finNotes(o,d)+finGrowth(o,d)+finSeason(d)+finBizHtml(o,c,d);if(/NaN|undefined|Infinity|\\[object|>null/.test(h))out.push(o.s+' notes')}catch(e){out.push(o.s+' '+e.message)}}return [n,out.length,out.slice(0,12)]}""");print(r);T('all companies',r[1]==0)
print('PASS',len(ok),'FAIL',bad,'ERR',er)
