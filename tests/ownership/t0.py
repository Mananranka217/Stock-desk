import threading,functools,http.server
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',8215),functools.partial(H,directory='/home/claude/work/ownership/web'));threading.Thread(target=s.serve_forever,daemon=True).start()
