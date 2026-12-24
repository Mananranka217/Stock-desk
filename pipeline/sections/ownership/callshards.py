"""PDF transcripts -> one small file per company: page-numbered text, trimmed and gzipped (base64 inside JSON).
The text is only ever sent to Claude as reference data. It is never shown on the page."""
import glob,json,re,subprocess,collections,base64,gzip,os,datetime as dt
OUT='web/xdata/ownership/call/'
CUE=re.compile(r'\b(moderator|operator)\b\s*[:\-–]|ladies and gentlemen|question[- ]and[- ]answer|good (morning|afternoon|evening)',re.I)
MON='January February March April May June July August September October November December'.split()
def norm(l): return re.sub(r'\d+','#',re.sub(r'\s+',' ',l)).strip().lower()
def trim(pages):
    cnt=collections.Counter(n for p in pages for n in {norm(l) for l in p.split('\n')} if n)
    rep={n for n,c in cnt.items() if len(pages)>5 and c>=max(4,.4*len(pages))}
    start=next((i for i,p in enumerate(pages) if CUE.search(p) and len(p)>700),0);out=[]
    for i,p in enumerate(pages):
        if i<start: continue
        L=[re.sub(r'\s+',' ',l).strip() for l in p.split('\n')]
        L=[l for l in L if l and norm(l) not in rep and not re.fullmatch(r'(page\s*)?\d+(\s*(of|/|\|)\s*\d+)?\s*(\|?\s*page)?',l,re.I) and not re.match(r'digitally signed|date: ?\d{4}\.\d\d|regd\.? office|registered office|corporate office|cin ?[:\-]|www\.|e-?mail|tel ?[:\.]',l,re.I)]
        t=' '.join(L)
        # call-queue housekeeping
        t=re.sub(r'(The|Our|We have (the|our)|We\'ll take the|We will take the) (next|first|last) question (is|comes|from)[^.?]{0,40}(from )?(the )?line of ([^.]{3,80})\.( Please go ahead\.| Please proceed\.)?',r'[Question from \7]',t)
        t=re.sub(r'(To ask a question|Participants? (who|are)|Anyone who wishes|If you wish to|You may press|please press \*|Please note that this conference)[^.]*\.','',t,flags=re.I)
        t=re.sub(r'\b(Please go ahead|Thank you( very much| so much)?|Thanks( a lot)?)[.,!]\s*','',t)
        t=re.sub(r'\s+',' ',t).strip()
        if len(t)>40: out.append([i+1,t])
    return out
def when(txt,filed):
    """Date of the call, only when the text states one within 60 days before filing."""
    f=dt.date.fromisoformat(filed);best=[]
    for m in re.finditer(r'\b('+'|'.join(MON)+r')\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d\d)|\b(\d{1,2})(?:st|nd|rd|th)?\s+('+'|'.join(MON)+r'),?\s+(20\d\d)',txt,re.I):
        try: d=dt.date(int(m[3] or m[6]),MON.index((m[1] or m[5]).title())+1,int(m[2] or m[4]))
        except ValueError: continue
        if 0<=(f-d).days<=45:
            near=re.search(r'held|conference call|earnings call|concall|call dated|analyst|transcript',txt[max(0,m.start()-140):m.end()+80],re.I);best.append((0 if near else 1,-d.toordinal() if False else m.start(),d))
    c=[d for _,_,d in sorted(best)]
    # a call cannot be on the last day of the quarter the results are for, nor (normally) on the filing day itself
    c=[d for d in c if (d.month,d.day) not in((3,31),(6,30),(9,30),(12,31))];e=[d for d in c if d<f]
    return (e or c or [None])[0]
def read(f):
    t=subprocess.run(['pdftotext','-enc','UTF-8',f,'-'],capture_output=True,timeout=120).stdout.decode('utf8','ignore');P=t.split('\f')
    return P[:-1] if P and not P[-1].strip() else P
def one(P,s,filed,url):
    raw=sum(map(len,P));low=' '.join(P)
    if raw<6000: return None,'no readable text (scan, or only a link to a recording)'
    qa=len(re.findall(r'\?',low));sp=len(CUE.findall(low))
    if len(P)<5 or qa<6 or not sp: return None,'not a full call transcript'
    if re.search(r'annual general meeting',low[:6000],re.I) and re.search(r'shareholders?|members',low[:9000]) and re.search(r'speaker shareholder|e-voting',low,re.I): return None,'shareholder meeting, not a results call'
    T=trim(P);n=sum(len(t) for _,t in T)
    if n<5000: return None,'no readable text'
    if n>95000:   # very long calls: keep the opening remarks and as much Q&A as fits, dropping whole pages from the middle
        k=0;a=[];b=[]
        for x in T:
            if k+len(x[1])>45000: break
            a.append(x);k+=len(x[1])
        for x in reversed(T[len(a):]):
            if k+len(x[1])>95000: break
            b.append(x);k+=len(x[1])
        T=a+b[::-1]
    d=when(' '.join(P[:3])[:9000],filed)
    kind='results' if re.search(r'\bQ[1-4]\b|quarter|half[- ]year|financial results|earnings',' '.join(P[:3])[:5000],re.I) else 'meeting'
    return dict(d=str(d) if d else None,f=filed,u=url,n=len(P),k=kind,t=T),None
