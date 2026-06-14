# -*- coding: utf-8 -*-
"""Plantilla HTML del reporte multiidioma (EN/ES/DE). Contiene CSS, el
diccionario i18n y el renderizador JS. Los datos se inyectan via placeholders.
"""

HTML_SHELL = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Risk report</title>
<style>
  :root{--good:#16a34a;--warn:#d97706;--bad:#dc2626;--ink:#1e293b;--bg:#f8fafc;}
  *{box-sizing:border-box;}
  body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:var(--bg);color:var(--ink);line-height:1.5;}
  header{background:#0f172a;color:#fff;padding:26px 20px;position:relative;}
  header h1{margin:0 0 4px;font-size:1.4rem;} header p{margin:0;opacity:.7;font-size:.85rem;}
  .lang{position:absolute;top:18px;right:18px;display:flex;gap:4px;background:#1e293b;border-radius:8px;padding:3px;}
  .lang button{background:transparent;color:#94a3b8;border:none;padding:5px 10px;border-radius:6px;cursor:pointer;font-size:.8rem;font-weight:600;font-family:inherit;}
  .lang button.active{background:#3b82f6;color:#fff;}
  .wrap{max-width:780px;margin:0 auto;padding:20px;}
  .card{background:#fff;border:1px solid #e2e8f0;border-radius:14px;padding:24px;margin-bottom:22px;box-shadow:0 1px 3px #0001;}
  h2{margin:0;font-size:1.25rem;}
  .tk{font-size:.72rem;background:#e2e8f0;padding:2px 8px;border-radius:6px;vertical-align:middle;color:#475569;font-weight:600;}
  .sector{color:#64748b;font-size:.82rem;margin-top:3px;}
  .price{font-size:1.15rem;font-weight:700;margin-top:8px;}
  .sec{font-size:.82rem;text-transform:uppercase;letter-spacing:.04em;color:#64748b;margin:22px 0 8px;border-top:1px solid #f1f5f9;padding-top:14px;}
  .cols{display:grid;grid-template-columns:1fr 1fr;gap:24px;}
  @media(max-width:560px){.cols{grid-template-columns:1fr;}}
  .metric{display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid #f1f5f9;font-size:.9rem;}
  .ml{color:#64748b;} .mv{font-weight:700;font-variant-numeric:tabular-nums;}
  .mv.good,.good{color:var(--good);} .mv.warn,.warn{color:var(--warn);}
  .mv.bad,.bad{color:var(--bad);} .mv.na{color:#94a3b8;}
  .signals{display:grid;grid-template-columns:1fr 1fr;gap:14px;}
  @media(max-width:560px){.signals{grid-template-columns:1fr;}}
  .sig{border-radius:10px;padding:12px 14px;font-size:.86rem;}
  .sig h4{margin:0 0 8px;font-size:.9rem;} .sig ul{margin:0;padding-left:18px;} .sig li{margin:5px 0;}
  .sig.fav{background:#f0fdf4;border:1px solid #bbf7d0;} .sig.fav h4{color:var(--good);}
  .sig.con{background:#fef2f2;border:1px solid #fecaca;} .sig.con h4{color:var(--bad);}
  .sig.neu{background:#f8fafc;border:1px solid #e2e8f0;margin-top:14px;} .sig.neu h4{color:#64748b;}
  table{width:100%;border-collapse:collapse;font-size:.84rem;}
  th,td{padding:8px 6px;text-align:right;border-bottom:1px solid #f1f5f9;}
  th{color:#64748b;font-size:.72rem;text-transform:uppercase;} th:first-child,td:first-child{text-align:left;}
  td:nth-child(2){text-align:left;}
  .news-item{padding:10px 0;border-bottom:1px solid #f1f5f9;}
  .news-title{font-weight:600;font-size:.92rem;} .news-title a{color:#1e40af;text-decoration:none;}
  .news-title a:hover{text-decoration:underline;}
  .news-meta{font-size:.74rem;color:#94a3b8;margin-top:2px;} .news-sum{font-size:.82rem;color:#64748b;margin-top:4px;}
  .muted{color:#94a3b8;font-size:.82rem;}
  .rel-sum{background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:10px 12px;font-size:.88rem;color:#1e3a8a;margin:0 0 10px;}
  .disc{font-size:.75rem;color:#94a3b8;margin-top:18px;padding:14px;background:#fff7ed;border:1px solid #fed7aa;border-radius:10px;}
</style></head>
<body>
<header>
  <div class="lang">
    <button data-lang="en" class="active" onclick="setLang('en')">EN</button>
    <button data-lang="es" onclick="setLang('es')">ES</button>
    <button data-lang="de" onclick="setLang('de')">DE</button>
  </div>
  <h1 id="hTitle"></h1>
  <p id="hSub"></p>
</header>
<div class="wrap"><div id="app"></div>
  <div class="disc" id="disclaimer"></div>
</div>

<script>
const REPORTS = __REPORTS__;
const META = __META__;

const LOCALE = {en:'en-US', es:'de-DE', de:'de-DE'};
let LANG = 'en';
function L(){ return I18N[LANG]; }
function num(x,dec){ dec=(dec==null?2:dec); return (x==null||isNaN(x))?L().na:Number(x).toLocaleString(LOCALE[LANG],{minimumFractionDigits:dec,maximumFractionDigits:dec}); }
function pct(x,dec){ dec=(dec==null?2:dec); return (x==null||isNaN(x))?L().na:num(x,dec)+'%'; }
function signed(x,dec){ if(x==null||isNaN(x))return L().na; const s=x>0?'+':''; return s+num(x,dec); }
function money(x,cur){ if(x==null||isNaN(x))return L().na; cur=cur||''; const a=Math.abs(x);
  if(a>=1e9)return num(x/1e9,1)+'B '+cur; if(a>=1e6)return num(x/1e6,1)+'M '+cur;
  if(a>=1e3)return num(x/1e3,0)+'K '+cur; return num(x,0)+' '+cur; }
function esc(s){ if(s==null)return ''; return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }

function timeAgo(iso){ if(!iso)return ''; try{ const d=new Date(iso); const sec=(Date.now()-d)/1000;
  const day=Math.floor(sec/86400); const f=L().time;
  if(day<=0){const h=Math.floor(sec/3600); return h<1?f.today:f.hours(h);}
  if(day===1)return f.yesterday; if(day<30)return f.days(day);
  return d.toLocaleDateString(LOCALE[LANG]); }catch(e){return '';} }

// ---- bandas de color ----
function band(v,g,w,hib){ if(v==null)return'na'; if(hib)return v>=g?'good':(v>=w?'warn':'bad'); return v<=g?'good':(v<=w?'warn':'bad'); }
function ddBand(v){ if(v==null)return'na'; return v>=-20?'good':(v>=-40?'warn':'bad'); }

// ---- graficos SVG ----
function svgLine(vals){ const W=560,H=130; if(!vals||vals.length<2)return '<p class=muted>'+L().na+'</p>';
  const lo=Math.min(...vals),hi=Math.max(...vals),rng=(hi-lo)||1,n=vals.length;
  const pts=vals.map((v,i)=>[i/(n-1)*(W-10)+5, H-5-(v-lo)/rng*(H-20)]);
  const line=pts.map(p=>p[0].toFixed(1)+','+p[1].toFixed(1)).join(' ');
  const area='5,'+(H-5)+' '+line+' '+(W-5)+','+(H-5);
  let base=''; if(lo<=100&&100<=hi){const by=H-5-(100-lo)/rng*(H-20); base='<line x1=5 y1='+by.toFixed(1)+' x2='+(W-5)+' y2='+by.toFixed(1)+' stroke=#9994 stroke-dasharray="4 4"/>';}
  return '<svg viewBox="0 0 '+W+' '+H+'" width=100% style="max-width:'+W+'px"><polygon points="'+area+'" fill=#2563eb22/>'+base+'<polyline points="'+line+'" fill=none stroke=#2563eb stroke-width=2/></svg>'; }
function svgDD(vals){ const W=560,H=100; if(!vals||vals.length<2)return '';
  const lo=Math.min(...vals),rng=(-lo)||1,n=vals.length;
  const pts=vals.map((v,i)=>[i/(n-1)*(W-10)+5, 5+(-v)/rng*(H-15)]);
  const line=pts.map(p=>p[0].toFixed(1)+','+p[1].toFixed(1)).join(' ');
  const area='5,5 '+line+' '+(W-5)+',5';
  return '<svg viewBox="0 0 '+W+' '+H+'" width=100% style="max-width:'+W+'px"><polygon points="'+area+'" fill=#dc262633/><polyline points="'+line+'" fill=none stroke=#dc2626 stroke-width=1.5/></svg>'; }

function recText(rec){ if(!rec||rec==='none')return '—'; const map=L().rec; return map[rec]||rec.toUpperCase().replace('_',' '); }
function recClass(rec){ if(rec==='buy'||rec==='strong_buy')return 'good'; if(rec==='sell'||rec==='underperform'||rec==='strong_sell')return 'bad'; return 'warn'; }

// ---- bloques ----
function signalsBlock(sigs){
  const tpl=L().sig;
  const fav=sigs.filter(s=>s.side==='favor'), con=sigs.filter(s=>s.side==='contra'), neu=sigs.filter(s=>s.side==='neutral');
  function lst(arr,cls,title){ if(!arr.length)return '';
    const li=arr.map(s=>'<li>'+esc(tpl[s.code]?tpl[s.code](s.params):s.code)+'</li>').join('');
    return '<div class="sig '+cls+'"><h4>'+title+' '+arr.length+'</h4><ul>'+li+'</ul></div>'; }
  let html='<div class="signals">'+lst(fav,'fav',L().sideFavor)+lst(con,'con',L().sideContra)+'</div>';
  if(neu.length){ const li=neu.map(s=>'<li>'+esc(tpl[s.code]?tpl[s.code](s.params):s.code)+'</li>').join('');
    html+='<div class="sig neu"><h4>'+L().sideContext+'</h4><ul>'+li+'</ul></div>'; }
  return html;
}

function metricsBlock(m,cur){
  const rows=[
    [L().mVol, pct(m.vol,2), band(m.vol,20,35)],
    [L().mBeta, num(m.beta,2), band(m.beta,0.8,1.3)],
    [L().mDD, pct(m.dd,2), ddBand(m.dd)],
    [L().mVar, pct(m.var,2), band(m.var,2,3.5)],
    [L().mSharpe, num(m.sharpe,2), band(m.sharpe,1,0.5,true)],
    [L().mLiq, money(m.turnover,cur), band(m.turnover,10e6,1e6,true)],
  ];
  return rows.map(r=>'<div class="metric"><span class="ml">'+r[0]+'</span><span class="mv '+r[2]+'">'+r[1]+'</span></div>').join('');
}

function valuationBlock(v,cur){
  const rows=[
    [L().vPeT, num(v.pe_t,1)],
    [L().vPeF, num(v.pe_f,1)],
    [L().vPb, num(v.pb,1)],
    [L().vDiv, v.div!=null?pct(v.div,2):L().na],
    [L().vMcap, money(v.mcap,cur)],
  ];
  return rows.map(r=>'<div class="metric"><span class="ml">'+r[0]+'</span><span class="mv">'+r[1]+'</span></div>').join('');
}

function consensusBlock(c,cur){
  if(!c.n||!c.rec||c.rec==='none')return '<p class=muted>'+L().noCoverage+'</p>';
  let html='<div class="metric"><span class="ml">'+L().recLabel(c.n)+'</span><span class="mv '+recClass(c.rec)+'">'+recText(c.rec)+'</span></div>';
  if(c.upside!=null){ const uc=c.upside>0?'good':'bad';
    html+='<div class="metric"><span class="ml">'+L().targetLabel+'</span><span class="mv">'+num(c.target,2)+' '+esc(cur)+' <span class="'+uc+'">('+signed(c.upside,0)+'%)</span></span></div>'; }
  return html;
}

function relativeBlock(rel){
  const rows=rel.rows||[];
  if(!rows.length)return '<p class=muted>'+L().relNone+'</p>';
  const mlabel=L().relMetric, rword=L().relReading;
  let body='';
  rows.forEach(r=>{
    const cls=r.reading==='good'?'good':(r.reading==='bad'?'bad':'warn');
    let diffTxt,diffVal;
    if(r.diff_pct!=null){diffTxt=signed(r.diff_pct,0)+'%';diffVal=r.diff_pct;}
    else if(r.diff_abs!=null){diffTxt=signed(r.diff_abs,2);diffVal=r.diff_abs;}
    else{diffTxt=L().na;diffVal=null;}
    let dc; if(diffVal==null)dc='na'; else if(r.direction==='low_good')dc=diffVal<0?'good':(diffVal>0?'bad':'warn'); else dc=diffVal>0?'good':(diffVal<0?'bad':'warn');
    const own=(r.suf==='%')?pct(r.own,r.dec):num(r.own,r.dec);
    const med=(r.suf==='%')?pct(r.median,r.dec):num(r.median,r.dec);
    body+='<tr><td>'+mlabel[r.key]+'</td><td><b>'+own+'</b></td><td>'+med+'</td><td class="'+dc+'">'+diffTxt+'</td><td class="'+cls+'">'+rword[r.key][r.reading]+'</td></tr>';
  });
  let summ=''; if(rel.summary){ const s=L().relSum[rel.summary.code](rel.summary.d); summ='<p class="rel-sum">'+esc(s)+'</p>'; }
  const head='<tr><th>'+L().relColMetric+'</th><th>'+L().relColValue+'</th><th>'+L().relColMedian+'</th><th>'+L().relColDiff+'</th><th>'+L().relColReading+'</th></tr>';
  return summ+'<table>'+head+body+'</table><p class="muted" style="margin-top:8px">'+L().relNote(rows[0].n)+'</p>';
}

function comparablesBlock(comps,src){
  if(!comps||!comps.length)return '<p class=muted>'+L().compNone+'</p>';
  const h=L().compHead;
  const head='<tr><th>'+h.ticker+'</th><th>'+h.name+'</th><th>'+h.pe+'</th><th>'+h.vol+'</th><th>'+h.beta+'</th><th>'+h.sharpe+'</th><th>'+h.cons+'</th></tr>';
  const body=comps.map(c=>'<tr><td><b>'+esc(c.ticker)+'</b></td><td>'+esc(c.name)+'</td><td>'+num(c.pe,1)+'</td><td>'+pct(c.vol,0)+'</td><td>'+num(c.beta,2)+'</td><td>'+num(c.sharpe,2)+'</td><td>'+recText(c.rec)+'</td></tr>').join('');
  const note=L().compSrc[src]||'';
  return '<table>'+head+body+'</table><p class="muted" style="margin-top:8px">'+note+'</p>';
}

function newsBlock(news){
  if(!news||!news.length)return '<p class=muted>'+L().newsNone+'</p>';
  let html='';
  news.forEach(n=>{ if(!n.title)return;
    const link=n.url?'<a href="'+esc(n.url)+'" target=_blank>'+esc(n.title)+'</a>':esc(n.title);
    const meta=[esc(n.source),timeAgo(n.date)].filter(Boolean).join(' &middot; ');
    const sum=esc((n.summary||'').slice(0,160));
    html+='<div class="news-item"><div class="news-title">'+link+'</div><div class="news-meta">'+meta+'</div>'+(sum?'<div class="news-sum">'+sum+'...</div>':'')+'</div>';
  });
  return html;
}

function card(r){
  if(r.error)return '<div class="card"><h2>'+esc(r.ticker)+'</h2><p class="bad">'+esc(r.error)+'</p></div>';
  const cur=r.currency||'';
  const retCls=(r.period_return||0)>=0?'good':'bad';
  const sector=[esc(r.sector),esc(r.industry)].filter(Boolean).join(' &middot; ');
  return '<div class="card">'
    +'<div class="card-head"><h2>'+esc(r.name)+' <span class="tk">'+esc(r.ticker)+'</span></h2>'
    +'<div class="sector">'+sector+'</div>'
    +'<div class="price">'+num(r.price,2)+' '+esc(cur)+' <span class="'+retCls+'">('+pct(r.period_return,2)+' '+L().periodWord+')</span></div></div>'
    +'<h3 class="sec">'+L().secSignals+'</h3>'+signalsBlock(r.signals)
    +'<div class="cols"><div><h3 class="sec">'+L().secRisk+'</h3><div class="metrics">'+metricsBlock(r.metrics,cur)+'</div></div>'
    +'<div><h3 class="sec">'+L().secValuation+'</h3><div class="metrics">'+valuationBlock(r.valuation,cur)+'</div></div></div>'
    +'<h3 class="sec">'+L().secConsensus+'</h3><div class="metrics">'+consensusBlock(r.consensus,cur)+'</div>'
    +'<h3 class="sec">'+L().secChart+'</h3>'+svgLine(r.series.norm)+svgDD(r.series.drawdown)
    +'<h3 class="sec">'+L().secRelative+'</h3>'+relativeBlock(r.relative)
    +'<h3 class="sec">'+L().secComparables+'</h3>'+comparablesBlock(r.comparables,r.comp_src)
    +'<h3 class="sec">'+L().secNews+'</h3>'+newsBlock(r.news)
    +'</div>';
}

function render(){
  document.documentElement.lang=LANG;
  document.getElementById('hTitle').textContent=L().headerTitle;
  document.getElementById('hSub').textContent=L().headerSub(META.tickers,META.period,META.date);
  document.getElementById('app').innerHTML=REPORTS.map(card).join('\n');
  document.getElementById('disclaimer').innerHTML=L().disc;
}
function setLang(l){ LANG=l; document.querySelectorAll('.lang button').forEach(b=>b.classList.toggle('active',b.dataset.lang===l)); render(); }

__I18N__

render();
</script>
</body></html>"""
