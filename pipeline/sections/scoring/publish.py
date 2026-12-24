"""The one command:  python3 publish.py
Runs the unit tests, rebuilds the whole backtest from the caches, and writes the small files the app reads into web/xdata/scoring/.
About two minutes on one processor. Needs no internet."""
import json,os,subprocess,sys,collections,datetime as dt,re,statistics as st,shutil
os.chdir(os.path.dirname(os.path.abspath(__file__)))
if subprocess.run([sys.executable,'test_pit.py']).returncode: sys.exit('Unit tests failed, nothing written')
if not os.path.exists('../raw/panel.npz'): import panel;panel.build()
import run,plan,pit,load
OUT='../web/xdata/scoring/';NSE=load.NSE
res,note,X=run.main(True);S,A=run.main.S,run.main.A;V='V0 old score';every=lambda z,h:True;r1=lambda v,n=1:None if v is None else round(float(v),n)
def fifths(z,h=12):
    F=z['F'][V];w=z['fw'][h];s=sorted((x for x in F if x in w),key=lambda x:(-F[x],x));k=len(s)//5;m=st.median(w[x] for x in s)
    return dict(start=z['day'],end=z['ends'][h],n=len(s),q=[r1(st.median(w[x] for x in s[i*k:(i+1)*k])) for i in range(5)],med=r1(m),beat=round(100*sum(w[x]>m for x in s[:k])/k),part=int(z['day']<'2023-06'))
years=[fifths(z) for z in run.main(True,months=(7,),gap=12)[0] if 12 in z['fw']]
def line(f,keep,h=3,only=None):
    t=run.table(res,f,h,keep,only);return t and dict(n=t['n'],ic=r1(t['ic'],3),gross=r1(t['gross'],2),net=r1(t['net'],2),beat=r1(t['beat']),range=[r1(x,2) for x in t['range']],pos=t['pos'])
NAME={'V0 old score':'The score as it is','V1 old, 12-1 month momentum':'Price trend measured over 12 months, skipping the last month','V2 old, latest profit change':'Growth measured only by the latest change in profit','V3 four equal parts':'Four equal parts: profit backed by cash, value, momentum, low risk','V4 four parts, inside sector':'The same four parts, ranked inside each sector','V5 value and momentum':'Only value and momentum',
 'acc':'Profit backed by cash','ag':'Slow growth in assets','gp':'Operating profit against assets','mom':'Price momentum','sue':'Latest change in profit','vol':'Calm share price','iss':'No new shares issued','val':'Cheap for its sector','lev':'Little debt'}
tries=[]
for f in list(run.FORM)+run.SIG:
    p=run.pair(res,f,V,3,run.HOLD) if f!=V else None
    tries.append(dict(name=NAME[f],kind='formula' if f in run.FORM else 'signal',dev=line(f,run.DEV),hold=line(f,run.HOLD),gain=p and [r1(p[1],3)]+[r1(x,3) for x in p[2]]))
bt=dict(built=X['days'][-1],years=years,tries=tries,quarters=[[z['day'],t['n'],r1(g,2)] for z in res if 3 in z['fw'] and (t:=dict(n=sum(x in z['fw'][3] for x in z['F'][V]))) and (g:=run.table([z],V,3,every)['gross']) is not None],
 all={h:line(V,every,h) for h in(3,6,12)},hold={h:line(V,run.HOLD,h) for h in(3,6,12)},big=line(V,every,3,lambda z,x:x in z['big']),small=line(V,every,3,lambda z,x:x not in z['big']),lenders=line(V,every,3,lambda z,x:x in z['fin']),
 left=dict(starts=len(res),share=r1(100*sum(len(z['gone']) for z in res)/sum(len(z['gone'])+z['n'] for z in res)),mid=r1(st.mean(st.median(v) for z in res if 12 in z['fw'] and (v:=[g[2][12] for g in z['gone'] if 12 in g[2]]))),others=r1(st.mean(st.median(z['fw'][12].values()) for z in res if 12 in z['fw'] and z['gone']))),cost=run.COST,days=[z['day'] for z in res if z['day']>='2023-06'])
# one small record per company
D=collections.defaultdict(dict)
for i,d in enumerate(bt['days']):
    z=next(z for z in res if z['day']==d)
    for s,v in z['F'][V].items(): D[s].setdefault('h',[]).append([i,round(v)]+[None if z['parts'][s][p] is None else round(z['parts'][s][p]) for p in('quality','growth','value','safety','trend')])
now=X['days'][-1];old={}
for s,L in S.items():
    b=max(L,key=lambda r:r['e'])['b'];c={r['e']:r['sh']*pit.split_factor(A.get(s,[]),r['e'],now) for r in L if r['sh'] and r['b']==b and (r['e'][5:7]=='03' or r['e']=='2026-09-30')};v=sorted(c.items())
    # a share count that falls by over half, or jumps more than five times, is a filing error or a capital cut, so the list restarts there
    k=0
    for i in range(1,len(v)):
        if not .5<v[i][1]/v[i-1][1]<5: k=i
    if len(v)-k>1: D[s]['sh']=[[('FY'+e[2:4]) if e[5:7]=='03' else 'Sep '+e[2:4],float(f'{n:.4g}')] for e,n in v[k:]][-6:]
P=plan.P;listed=collections.defaultdict(list)
for q in plan.IQ:
    g={}
    for x in json.load(open((load.RAW+'/' if q=='30-Jun-2025' else NSE)+f'L_{q}.json'))['data']: g[x['symbol']]=min(g.get(x['symbol'],P(x['creation_Date'])),P(x['creation_Date']))
    lim=60 if q[3:6]=='Mar' else 45;e=dt.datetime.strptime(q,'%d-%b-%Y').date()
    for s,t in g.items(): listed[s].append([e.strftime('%b %Y'),(t.date()-e).days,lim])
import csv
OWN=collections.defaultdict(set)                       # companies whose year does not end in March have 60 days for their own last quarter
for x in json.load(open(load.RAW+'/index.json')):
    if x['period']=='Annual' and x['toDate'][-4:]>='2023' and x['toDate'][3:6]!='Mar': OWN[x['symbol']].add(x['toDate'][3:6])
qend=lambda q:dt.datetime.strptime('30 '+q,'%d %b %Y').date()
eq={r['SYMBOL']:dt.datetime.strptime(r[' DATE OF LISTING'].strip().title(),'%d-%b-%Y').date() for r in csv.DictReader(open(NSE+'eq.csv'))}
for s,d in eq.items():
    v=listed.get(s,[]);v=[[q,n,60 if q[:3] in OWN[s] else l] for q,n,l in v]
    late=[x for x in v if x[1]>x[2]+3 and x[0]!='Mar 2025' and qend(x[0])>=d]   # March 2025 was the first quarter in this format, with many late filers. Quarters before listing do not count
    if late: D[s]['late']=late
    if v and v[-1][0]!='Sep 2026': D[s]['miss']=v[-1][0]
    elif not v and d<dt.date(2026,8,1): D[s]['miss']=''
W={'Fraud/Default/Arrest':'Notice filed under fraud, default or arrest','Reasons for Delayed/Non-submission of Financial Results':'Explained why results are late or missing','Defaults on Payment of Interest/Principal':'Default on a loan or interest payment','Resignation of Statutory Auditor':'Statutory auditor resigned','Initiation of Forensic Audit':'Forensic audit started','Final  forensic  audit  report':'Forensic audit report received'}
n=collections.Counter()
for x in sorted(json.load(open(NSE+'ANN.json')),key=lambda x:x['sort_date'],reverse=True):
    if x['symbol'] in eq and x['desc']=='Corporate Insolvency Resolution Process': n[x['symbol']]+=1
    t=W.get(x['desc'])
    if x['desc']=='Corporate Insolvency Resolution Process' and re.search('committee of creditors|resolution professional|\\bCoC\\b',x['attchmntText'] or '',re.I): t='Insolvency process under way'
    if t and x['symbol'] in eq:
        v=D[x['symbol']].setdefault('e',[])
        if t not in [a[1] for a in v] and len(v)<4: v.append([x['sort_date'][:10],t,x['attchmntFile'] if (x['attchmntFile'] or '').startswith('https') else ''])
os.makedirs(OUT,exist_ok=True);H=collections.defaultdict(dict)
for s,r in D.items():
    if s in eq: H[sum(ord(c)*(i+1) for i,c in enumerate(s))%30][s]=r
for h in range(30): json.dump(H[h],open(f'{OUT}{h:02d}.json','w'),separators=(',',':'),ensure_ascii=False)
json.dump(bt,open(OUT+'backtest.json','w'),separators=(',',':'))
print('companies',sum(len(v) for v in H.values()),{k:sum(k in r for v in H.values() for r in v.values()) for k in('h','sh','late','miss','e')},'bytes',sum(os.path.getsize(OUT+f) for f in os.listdir(OUT)))
print(json.dumps({k:v for k,v in bt.items() if k not in('tries','quarters')})[:3500])
