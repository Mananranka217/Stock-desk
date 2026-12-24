import threading,functools,http.server
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',8213),functools.partial(H,directory='/home/claude/work/overview/web'));threading.Thread(target=s.serve_forever,daemon=True).start()
U='http://127.0.0.1:8213/#stock-'
def ok(n,c): print('PASS' if c else 'FAIL',n)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);er=[]
    g=b.new_page(viewport=dict(width=1366,height=768));g.on('pageerror',lambda e:er.append(str(e)));g.goto(U+'reliance');g.wait_for_timeout(1800);g.screenshot(path='/tmp/ov/fold.png')
    f=g.evaluate("['#ovw-facts','.ovw-lead','.ovw-ratios','#spark','#ovw-why h2'].map(q=>[q,Math.round(document.querySelector(q).getBoundingClientRect().bottom)])");print('bottom edges at 768 high',f)
    n=len(g.query_selector_all('[data-ovw-dot]'));ok('dots match list',n==len(g.query_selector_all('[data-ovw-li]')) and n>0)
    g.locator('[data-ovw-dot]').first.click();ok('dot marks list item',g.locator('.ovw-moves li.on').count()==1)
    g.locator('[data-ovw-mark]').nth(1).focus();g.keyboard.press('Enter');ok('keyboard on list marks one dot',g.locator('.ovw-dot.on').count()==1 and g.evaluate("document.activeElement.dataset.ovwMark")!=None)
    g.click('[data-ovw-more]');ok('show all',g.locator('[data-ovw-li]').count()>4 and g.locator('[data-ovw-dot]').count()==g.locator('[data-ovw-li]').count());g.screenshot(path='/tmp/ov/all.png')
    g.click('[data-ovw-more]');ok('show fewer',g.locator('[data-ovw-li]').count()==4)
    t=g.inner_text('#ovw-val p');g.click('[data-ovw-val=pb]');ok('valuation toggle',g.inner_text('#ovw-val p')!=t and g.get_attribute('[data-ovw-val=pb]','aria-pressed')=='true')
    ok('valuation line and band',g.locator('#ovw-vc .ovw-band').count()==1 and float(g.get_attribute('.ovw-band','height'))>2)
    g.click('[data-ov="3Y"]');ok('3Y has no dots',g.locator('[data-ovw-dot]').count()==0);g.locator('[data-ovw-mark]').first.click();g.wait_for_timeout(200);ok('mark from 3Y returns to 1Y',g.locator('.ovw-dot.on').count()==1)
    g.click('[data-ov="1M"]');g.click('[data-nif]');ok('Nifty compare draws',g.locator('#spark path').count()>=2);g.click('[data-nif]');g.click('[data-ov="1Y"]')
    g.click('[data-edit]');g.click('[data-rem=dy]');ok('ratio removed',g.locator('[data-rem=dy]').count()==0);g.select_option('#addr','icr');ok('ratio added',g.locator('[data-rem=icr]').count()==1);g.reload();g.wait_for_timeout(1500);ok('ratios remembered','Interest cover' in g.inner_text('.ovw-ratios'));g.click('[data-edit]');g.click('[data-rdef]');g.click('[data-edit]')
    g.click('.ovw-how summary');ok('how to read opens','The list covers' in g.inner_text('.ovw-how'));print(g.inner_text('.ovw-how'))
    sm=g.evaluate("[...document.querySelectorAll('#tab *')].filter(e=>e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType===3&&n.data.trim())&&parseFloat(getComputedStyle(e).fontSize)<13.4&&!e.closest('svg')).map(e=>e.className+e.textContent.slice(0,20)).slice(0,5)");print('text under 13.5px',sm)
    bt=g.evaluate("[...document.querySelectorAll('#tab button,#tab summary')].filter(e=>e.getBoundingClientRect().height<35.5).map(e=>e.textContent.slice(0,20)+e.getBoundingClientRect().height).slice(0,5)");print('controls under 36px',bt)
    z=g.evaluate("""async()=>{const r=[];for(const o of S){const c=await api.company(o.s);if(!ovwFacts(o,c,null).length&&(c.ttm||Object.keys(c.q).length))r.push(o.s)}return r}""");print('no facts though results exist',z[:10],len(z))
    # extra files missing
    h=b.new_page(viewport=dict(width=1366,height=768));h.on('pageerror',lambda e:er.append('missing '+str(e)));h.route('**/xdata/**',lambda r:r.fulfill(status=404,body=''));h.goto(U+'reliance');h.wait_for_timeout(7000);print('MISSING FILES:',h.inner_text('#ovw-why')[:500].replace('\n',' | '));print(h.inner_text('#ovw-val'))
    print('errors',er)
