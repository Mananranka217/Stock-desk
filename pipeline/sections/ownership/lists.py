"""Lists from NSE's own pages. One connection at a time."""
from lib import *
import datetime as dt,os
D=lambda d:d.strftime('%d-%m-%Y')
def j(p):
    for k in range(3):
        r=get(N+p,120)
        try:
            x=r.json();return x if isinstance(x,list) else x.get('data',[])
        except Exception: time.sleep(3)
    print('FAILED',p,flush=True);return []
def span(a,b,n):
    while a<=b: e=min(a+dt.timedelta(n-1),b);yield a,e;a=e+dt.timedelta(1)
def run(name,path,a,b,n):
    f=f'raw/{name}.json'
    if os.path.exists(f): return
    out=[];empty=[]
    for x,y in span(a,b,n):
        L=j(path+f'&from_date={D(x)}&to_date={D(y)}');out+=L
        if not L: empty.append(D(x))
        time.sleep(.3)
    json.dump(out,open(f,'w'));print(name,len(out),'empty windows',empty,flush=True)
d=dt.date;E=d(2026,12,24)
Q=[('30-SEP-2026',d(2026,10,1),E),('30-JUN-2026',d(2026,7,1),d(2026,9,30)),('31-MAR-2026',d(2026,4,1),d(2026,6,30)),('31-DEC-2025',d(2026,1,1),d(2026,3,31)),('30-SEP-2025',d(2025,10,1),d(2025,12,31)),('30-JUN-2025',d(2025,7,1),d(2025,9,30)),('31-MAR-2025',d(2025,4,1),d(2025,6,30)),('31-DEC-2024',d(2025,1,1),d(2025,3,31)),('30-SEP-2024',d(2024,10,1),d(2024,12,31)),('30-JUN-2024',d(2024,7,1),d(2024,9,30)),('31-MAR-2024',d(2024,4,1),d(2024,6,30)),('31-DEC-2023',d(2024,1,1),d(2024,3,31))]
for q,a,b in Q: run('shp_'+q,'corporate-share-holdings-master?index=equities',a,b,100)
run('sast29','corporate-sast-reg29?index=equities',d(2025,12,25),E,60)
run('sast31','corporate-pledgedata-sast3132?index=equities',d(2025,12,25),E,60)
run('pledge','corporate-pledgedata?index=equities',E,E,1)
run('pit_old','corporates-pit?index=equities',d(2025,12,25),d(2026,5,31),30)
run('pit_new','corporates-pit-gg?index=equities',d(2026,4,1),E,30)
run('rating','credit-rating-sdd-reg30?index=equities',d(2025,12,25),E,15)
run('ann','corporate-announcements?index=equities',d(2025,12,25),d(2026,10,9),5)
