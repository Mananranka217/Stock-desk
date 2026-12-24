"""python3 tests/check.py WEB_DIR PORT OUT_DIR route [route...]   e.g. home stock-tcs-financials
Serves WEB_DIR, opens each route at 1366, 720 and 390 px (390 in dark), saves screenshots, prints errors, bad words and sideways overflow."""
import sys,os,threading,functools,http.server
from playwright.sync_api import sync_playwright
d,port,out,*R=sys.argv[1:];port=int(port);os.makedirs(out,exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(H,directory=d));threading.Thread(target=s.serve_forever,daemon=True).start()
er=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for w,h,cs in((1366,768,'light'),(720,900,'light'),(390,850,'dark')):
        g=b.new_page(viewport=dict(width=w,height=h),color_scheme=cs);g.on('pageerror',lambda e:er.append(f'{g.url[-40:]} {e}'))
        for r in R:
            g.goto(f'http://127.0.0.1:{port}/#{r}');g.wait_for_timeout(1100);t=g.inner_text('body')
            for x in('NaN','undefined','[object','Infinity%','null'):
                if x in t: er.append(f'{r} {w}px contains {x}: …{t[max(0,t.index(x)-40):t.index(x)+20]!r}')
            sw=g.evaluate('document.documentElement.scrollWidth')
            if sw>w: er.append(f'{r} is {sw}px wide on a {w}px screen')
            g.screenshot(path=f'{out}/{r}_{w}.png',full_page=True)
print('ERRORS',er or 'none')
