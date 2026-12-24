import threading,functools,http.server,re
from playwright.sync_api import sync_playwright
WEB='/home/claude/work/home/web'
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',8211),functools.partial(H,directory=WEB));threading.Thread(target=s.serve_forever,daemon=True).start()
core=open(WEB+'/core.js').read()
a=core.index('function rank(q)');b=core.index('/* ---------- market pages');patched=core[:a]+"/* The search box lives in home.js, which loads after this file */\nconst rank = q => homeRank(q), finder = (box, label, pick) => homeFinder(box, label, pick);\n\n"+core[b:]
