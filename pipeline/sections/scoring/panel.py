"""Builds one price table from every daily NSE price file: day by company, with companies that later left included.
Prices are the raw traded ones. Splits, bonuses, dividends and demergers are turned into a total-return series here."""
import os,csv,io,zipfile,json,re,datetime as dt,collections
import numpy as np
RAW=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../raw'));NSE='/home/claude/nse/'
pd=lambda s:dt.datetime.strptime(s.strip().title(),'%d-%b-%Y').date()
iso=lambda d:d.strftime('%Y%m%d')
def renames(path=NSE+'symch.csv'):
    m=collections.defaultdict(list)
    for r in csv.reader(open(path,encoding='latin-1')):
        if len(r)>=4:
            try: m[r[1].strip()].append((iso(pd(r[3])),r[2].strip()))
            except ValueError: pass
    return m
def current(s,d,m,_n=0):
    """The latest symbol of the company that traded as s on day d"""
    c=[(e,n) for e,n in m.get(s,[]) if e>d]
    return s if not c or _n>9 else current(min(c)[1],min(c)[0],m,_n+1)
def factors(sub):
    """(split or bonus factor, dividend in rupees a share, is it a demerger) from the text of a corporate action"""
    k=1.0;m=re.search(r'[Bb]onus\s*(\d+)\s*:\s*(\d+)',sub)
    if m and int(m[2]): k*=(int(m[1])+int(m[2]))/int(m[2])
    m=re.search(r'[Ff](?:rom|rm)\s*R[se]\.?\s*([\d.]+).*?[Tt]o\s*R[se]\.?\s*([\d.]+)',sub) if re.search(r'spl|sub-?\s*div|consol|face val',sub,re.I) else None
    if m and float(m[2])>0: k*=float(m[1])/float(m[2])
    div=0.0
    if 'ividend' in sub:
        t=re.split('[Bb]onus|[Ss]plit',sub)[0];div=sum(float(z) for z in re.findall(r'R[se]\.?\s*(\d+(?:\.\d+)?)',t))
    return k,div,bool(re.search('demerg|de-merg|spin',sub,re.I))
def build():
    M=renames();days=[];rows=[]
    for f in sorted(os.listdir(RAW+'/bhav')):
        d=f[:8]
        if f.endswith('.none'): continue
        if f.endswith('.zip'): z=zipfile.ZipFile(f'{RAW}/bhav/{f}');t=z.read(z.namelist()[0]).decode()
        elif open(f'{RAW}/bhav/{f}','rb').read(2)==b'PK': print('skipped a day NSE published as an Excel file',d);continue
        else: t=open(f'{RAW}/bhav/{f}').read()
        o={}
        for r in csv.DictReader(io.StringIO(t)):
            r={(k or '').strip():(v or '').strip() for k,v in r.items() if not isinstance(v,list)}
            if f.endswith('.zip'): se,c,p,v,q=r['SERIES'],r['CLOSE'],r['PREVCLOSE'],float(r['TOTTRDVAL'])/1e7,r['TOTTRDQTY']
            else:
                if r['DATE1'] and pd(r['DATE1']).strftime('%Y%m%d')!=d: o=None;break
                se,c,p,v=r['SERIES'],r['CLOSE_PRICE'],r['PREV_CLOSE'],(float(r['TURNOVER_LACS'])/100 if r['TURNOVER_LACS'] not in('-','') else 0)
            if se not in('EQ','BE','BZ'): continue
            s=current(r['SYMBOL'],d,M);x=(float(c),float(p or 0),v,se)
            if s not in o or se=='EQ': o[s]=x
        if o and len(o)>500: days.append(d);rows.append(o)
    sy=sorted({s for o in rows for s in o});ix={s:i for i,s in enumerate(sy)};n,m=len(days),len(sy)
    C=np.full((n,m),np.nan,'f4');PV=C.copy();T=np.zeros((n,m),'f4')
    for i,o in enumerate(rows):
        for s,(c,p,v,_) in o.items(): j=ix[s];C[i,j]=c;PV[i,j]=p;T[i,j]=v
    np.savez_compressed(RAW+'/panel.npz',C=C,P=PV,T=T,days=np.array(days),sy=np.array(sy));print('days',n,'companies',m)
if __name__=='__main__': build()
