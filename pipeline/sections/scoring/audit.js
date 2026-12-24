/* node audit.js [calc.js]   Runs every automatic check over every actively traded company and counts how often each fires */
const fs=require('fs'),vm=require('vm');const dir='/home/claude/work/scoring/web/';
const csv=t=>{const text=new Set(['s','n','alt','sec','ind','jump']);const rows=[];let row=[],cell='',q=false;for(let i=0;i<t.length;i++){const c=t[i];if(q){if(c==='"'){if(t[i+1]==='"'){cell+=c;i++}else q=false}else cell+=c}else if(c==='"')q=true;else if(c===','){row.push(cell);cell=''}else if(c==='\n'){row.push(cell.replace(/\r$/,''));rows.push(row);row=[];cell=''}else cell+=c}const k=rows.shift();return rows.map(v=>{const o={};k.forEach((n,j)=>o[n]=text.has(n)?v[j]:v[j]===''?null:+v[j]);return o})};
const f=csv(fs.readFileSync(dir+'data/stocks.csv','utf8')),p=Object.fromEntries(csv(fs.readFileSync(dir+'data/prices.csv','utf8')).map(x=>[x.s,x]));
const S=f.map(x=>({...p[x.s],...x}));const C={};for(let i=0;i<30;i++)Object.assign(C,JSON.parse(fs.readFileSync(dir+`data/c${String(i).padStart(2,'0')}.json`)));
for(let i=0;i<30;i++){const x=JSON.parse(fs.readFileSync(dir+`xdata/scoring/${String(i).padStart(2,'0')}.json`));for(const s in x)if(C[s])C[s].sc=x[s]}
const ctx={S,C,console};vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[2]||dir+'calc.js','utf8')+`
derive(S);const cnt={},lv={},ex={};let n=0,none=0,nb=[];
for(const o of S){if(o.thin||!o.mc)continue;n++;const r=checks(o,C[o.s]||{a:{},b:{},c:{},q:{}});nb.push(r.filter(x=>x[0]==='bad').length+r.filter(x=>x[0]==='watch').length);for(const [l,t] of r){const k=l+' | '+t.replace(/\\d+/g,'N').replace(/FYN/g,'FY');cnt[k]=(cnt[k]||0)+1;(ex[k]||=[]).push(o.s)}}
console.log('stocks',n,'scored',S.filter(o=>score(o)!=null).length,'warnings per stock',nb.reduce((a,b)=>a+b)/n);
for(const [k,v] of Object.entries(cnt).sort((a,b)=>b[1]-a[1]))console.log(String(v).padStart(5),(v/n*100).toFixed(1).padStart(5)+'%',k,ex[k].slice(0,4).join(' '));
`,ctx);
