import sys,threading,functools,http.server,json
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',8213),functools.partial(H,directory='/home/claude/work/overview/web'));threading.Thread(target=s.serve_forever,daemon=True).start()
JS='''async()=>{const out={co:0,few:0,none:0,moves:0,res:{},valpe:0,valpb:0,facts:{},bad:[],ch:[],qv:0,kinds:{},wcount:{}};const T=[];
for(const o of S){ const [c,p]=await Promise.all([api.company(o.s),api.prices(o.s)]);const dat=await ovwLoad(o.s);const D=p?.day||[];
 try{const f=ovwFacts(o,c,{p,v:dat.val});out.facts[f.length]=(out.facts[f.length]||0)+1;
 const a=ovwVal(o,p,dat.val,'pe'),b=ovwVal(o,p,dat.val,'pb');out.valpe+=!!a;out.valpb+=!!b;out.qv+=!!(a&&a.quarterly);
 const h=ovwLead(o,c,null)+ovwStrip(o,c)+ovwQuarter(o,c)+ovwOwners(o,c)+ovwValHtml(o,c,p,dat)+ovwFactHtml(o,c,{p,v:dat.val})+(D.length>1?ovwMovesHtml(o,c,D,dat):'');const m=h.match(/.{30}(NaN|undefined|Infinity|null).{20}/);if(m)out.bad.push(o.s+': '+m[0]);
 if(D.length<2)continue;const v=ovwMoves(o,c,D,dat,ovwSec,MK);if(v.few!=null){out.few++;continue}out.co++;if(!v.big.length)out.none++;if(v.chance!=null)out.ch.push(v.chance);
 for(const x of v.big){out.moves++;const t=x.hits[0],k=t?(t.k==='blank'?'untitled only':t.s<3&&t.k!=='ex'?'minor only':['same day or since last close','after','before'][t.w]):x.known?'none found':'not covered';const g=dat.ev?'year list':'thin';out.res[g]??={};out.res[g][k]=(out.res[g][k]||0)+1;if(t&&dat.ev&&t.w===0&&t.s>=3)out.kinds[t.k]=(out.kinds[t.k]||0)+1;}
 }catch(e){out.bad.push(o.s+' '+e.message+e.stack.slice(0,200))}}
 out.ch.sort((a,b)=>a-b);out.ch=[out.ch[out.ch.length>>2],out.ch[out.ch.length>>1],out.ch[(out.ch.length*3)>>2]];out.bad=out.bad.slice(0,12);return out}'''
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);g=b.new_page(viewport=dict(width=1366,height=768));g.goto('http://127.0.0.1:8213/#stock-tcs');g.wait_for_timeout(2000)
    if sys.argv[1]=='all': print(json.dumps(g.evaluate(JS),indent=0,ensure_ascii=False))
    else:
        for q in sys.argv[1:]:
            g.goto('http://127.0.0.1:8213/#stock-'+q);g.wait_for_timeout(900)
            if g.query_selector('[data-ovw-more]'): g.click('[data-ovw-more]')
            print('##',q);[print('  ',x.inner_text().replace('\n',' ')) for x in g.query_selector_all('.ovw-moves li')]
