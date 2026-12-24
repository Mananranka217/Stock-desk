import requests,time,json
S=requests.Session();S.headers.update({'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36','Referer':'https://www.nseindia.com/','Accept':'*/*'})
N='https://www.nseindia.com/api/'
def get(u,t=90,n=3):
    """None on failure. Raises on refusal (401/403) so callers stop."""
    import os
    if os.path.exists("/home/claude/work/ownership/raw/REFUSED"): raise SystemExit("NSE refused earlier. Not downloading.")
    for k in range(n):
        try:
            r=S.get(u,timeout=t)
            if r.status_code==200: return r
            if r.status_code==404: return None
            if r.status_code in(401,403): raise SystemExit(f'refused {r.status_code} {u}')
        except requests.RequestException: pass
        time.sleep(2*(k+1))
