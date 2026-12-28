"""Bourbon Report v4 page builder. Called by finish.py; can be run alone:
  python3 build.py draft.html edition.json out.html [--live]
draft.html is the v3 report Grok writes. --live = the real site (no preview strip, visitor counter, root paths)."""
import sys,re,json,html,os
HERE=os.path.dirname(os.path.abspath(__file__))
try: import bs4
except ImportError: sys.path.insert(0,os.path.join(HERE,'vendor'))
from bs4 import BeautifulSoup,NavigableString
LIVE='--live' in sys.argv; _a=[x for x in sys.argv[1:] if not x.startswith('--')]
SRC,ED,OUT=_a[:3]; SITE='https://bourbon.fairclouds.com'; BASE='/assets/v4/' if LIVE else ''
raw=open(SRC,encoding='utf-8').read(); e=json.load(open(ED)); problems=[]
# Editor's changes: exact text swaps on the report HTML, each with a reason. Every one must match exactly once.
for x in e.get('edits',[]):
    c=raw.count(x['find'])
    if c!=1: problems.append(f"edit matches {c} times: {x['find'][:70]}")
    raw=raw.replace(x['find'],x['replace'],1)
s=BeautifulSoup(raw,'html.parser'); geo=json.load(open(os.path.join(HERE,'geo.json'))); C=geo['cities']
C.update({'St. Clairsville':[40.081,-80.9,5000],'Concord':[41.67,-81.23,18000],'Galloway':[39.916,-83.161,1000],'Rootstown':[41.1,-81.242,8000],'West Chester':[39.33,-84.41,60000],'West Carrollton':[39.672,-84.252,13000],'North Lima':[40.947,-80.659,1000],'Bolivar':[40.65,-81.452,1000],'Maineville':[39.315,-84.221,1000],'Lakeside Marblehead':[41.541,-82.733,900]})
E=html.escape; m=s.main
for a in m.select('a[href^="/"]'): a['href']=SITE+a['href']
for _i in ('brief','look','week','releases','headlines','briefly','dram','ledger'):   # a missing section never stops the build
    if not m.find(id=_i):
        _x=BeautifulSoup(f'<section id="{_i}"><h2></h2><p class="note">Nothing new today.</p></section>','html.parser').section
        m.append(_x); problems.append('section missing from the draft: '+_i)
sec=lambda i:m.find(id=i)
from bs4 import Comment
for c in m.find_all(string=lambda t:isinstance(t,Comment)): c.extract()
inner=lambda t:''.join(str(c) for c in t.children) if t else ''
def new(n,cls=None,**k):
    t=s.new_tag(n,**k)
    if cls:t['class']=cls
    return t
def drop_h2(x):
    h=x.find('h2'); h and h.extract(); return x
# ---- brief
b=drop_h2(sec('brief')); lead=b.select_one('.read') or b.select_one('p'); aws=b.select_one('.aws') or ''
for _r in (aws.select(':scope > div') if aws else []):          # tags share one column, however many there are
    _t=_r.select(':scope > .tag')
    if _t:
        _w=s.new_tag('span'); _w['class']='tgs'; _t[0].insert_before(_w); [_w.append(x.extract()) for x in _t]
LEG=[('new','NEW','first time in our reports'),('act','ACT','do it, there is a deadline'),('watch','WATCH','may matter soon'),('skip','SKIP','not useful in Ohio'),('unc','UNCONFIRMED','not official yet')]
legend='<div class="legend">'+''.join(f'<span class="g"><span class="tag {c}">{t}</span>{d}</span>' for c,t,d in LEG)+'<span class="g">No tag = reported before.</span></div>'
# ---- drops
look=drop_h2(sec('look')); drops=look.find(id='drops'); HAVE=bool(drops)
drops=drops.extract() if HAVE else BeautifulSoup('<section></section>','html.parser').section
head=drops.select_one('.sec-head span').get_text() if HAVE else ''; hp=[x.strip() for x in head.split('·')]
day=hp[0]; total=int(re.search(r'\d+',hp[1])[0]) if HAVE else 0; counts={'ne':0,'nw':0,'ce':0,'sw':0};items=[]
KEY={'Northeast':'ne','Central':'ce','Southwest':'sw','Northwest & Other':'nw'}
for d in drops.select('details.card'):
    t=d.select_one('.title').get_text(); c=int(re.search(r'\d+',d.select_one('.sub').get_text())[0]); counts[KEY[t]]=c; d['id']='r-'+KEY[t]
    if not c: d['class']=['card','none']; d.select_one('.body').clear(); d.select_one('.body').append('No stores on the list today.')
    for li in d.select('li'):
        p=li.get_text().split(' — '); q=re.match(r'(.*?)(?: \((.*)\))?$',p[-1]); items.append([p[0],q[1],q[2] or ''])
cards=''.join(str(d) for d in drops.select('details.card')); dn=[str(p) for p in drops.select('p.note')]
FIX={'Saint Clairsville':'St. Clairsville','Mt Vernon':'Mount Vernon','Mt. Vernon':'Mount Vernon','Saint Clairsville':'St. Clairsville','St Clairsville':'St. Clairsville','Washington Court House':'Washington Court House'}
def city(c):
    c=FIX.get(c.strip(),c.strip())
    if c in C:return c
    k={x.lower():x for x in C}; return k.get(c.lower())
sight=[];miss=set()
for st in look.select(':scope > .regions .stop'):
    h=st.select_one('.stop-h b').get_text(); q=re.match(r'(.*?) · ([^(]*)',h) or re.match(r'(.*?) \((.*)\)',h) or re.match(r'(.*), ([^,]+)$',h)
    cc=city(q[2]) if q else None
    if cc: sight.append([q[1],cc,st.select_one('time').get_text().replace(' ET',''),', '.join(x.get_text() for x in st.select('.chip'))])
dl=[]
for a,c,t in items:
    cc=city(c)
    if cc: dl.append([a,cc,t])
    else: miss.add(c)
if miss: print('NOTE: add coordinates for',miss)
print('unplaced cities:',miss,'| drops',len(items),'| sightings placed',len(sight),'of',len(look.select(':scope > .regions .stop')))
pr=geo['proj']; XY=lambda c:((C[c][1]-pr['X0'])*pr['k']*pr['S']+6,(pr['Y1']-C[c][0])*pr['S']+6)
def shade(c):
    f=0 if not max(counts.values()) else c/max(counts.values()); a=(156,122,96);z=(139,66,24); return '#%02x%02x%02x'%tuple(round(a[i]+(z[i]-a[i])*f**.6) for i in range(3))
svg='<svg viewBox="0 0 338 366" role="img" aria-label="Map of Ohio with today\'s drop stores and recent sightings by city">'
for r in('ne','nw','ce','sw','se'): svg+=f'<path class="r" data-r="{"nw" if r=="se" else r}" d="{geo["regions"][r]}" fill="{shade(counts["nw" if r=="se" else r])}"/>'
svg+=f'<path class="cl" d="{geo["lines"]}"/>'
by={}
for a,c,t in dl: by[c]=by.get(c,0)+1
for c in {q[1] for q in sight}: x,y=XY(c); svg+=f'<circle class="sd" cx="{x:.1f}" cy="{y:.1f}" r="6.5"/>'
for c,k in by.items(): x,y=XY(c); svg+=f'<circle class="dd" cx="{x:.1f}" cy="{y:.1f}" r="{(2.6+k**.5 if total>9 else 6):.1f}"/>'
svg+='<g id="you"></g></svg>'
# ---- sightings
def regs(root,first):
    for g in root.select('.regions'):
        for i,r in enumerate(g.select('.region')):
            h=r.select_one('.region-h').extract(); d=new('details','reg'); su=new('summary'); t=new('span'); t.string=h.b.get_text(); u=new('span','sub'); u.string=h.span.get_text(); su.append(t);su.append(u); d.append(su)
            iw=new('div',['in','stops']); [iw.append(x) for x in list(r.children)]; d.append(iw)
            if first and i==0:d['open']=''
            r.replace_with(d)
top=[g for g in look.select(':scope > .regions')]
for g in top: w=new('div'); g.wrap(w); regs(w,True); w.unwrap()
for f in look.select('details.fold'): regs(f,False)
for h in look.find_all('h3',recursive=False): h['class']='h'; h['id']='sightings'
sightings=inner(look)
# ---- week
wk=drop_h2(sec('week')); mx=max([int(x) for x in re.findall(r'drop day: (\d+)',wk.get_text())] or [1])
for li in wk.select('.days .what'):
    q=re.search(r'drop day: (\d+)',li.get_text())
    if q: v=int(q[1]); li.append(BeautifulSoup(f'<div class="bar" aria-hidden="true"><i style="width:{max(1,v/mx*62):.0f}%"></i><em>{v} store{"s"*(v!=1)}</em></div>','html.parser'))
lots=wk.find(id='lotteries')
if lots:
    ls=lots.select('.lot'); box=new('div','lots')
    if ls: ls[0].insert_before(box)
    for l in ls:
        d=new('details','lot'); 
        if l.get('id'): d['id']=l['id']
        su=new('summary'); f=l.find('p'); sp=new('span'); [sp.append(x) for x in list(f.contents)]; f.extract(); su.append(sp); d.append(su); i=new('div','in'); [i.append(x) for x in list(l.contents)]; d.append(i); l.extract(); box.append(d)
    if ls: lots.summary.string=f'Lotteries & raffles: all {len(ls)}, with rules and dates'
    lots.extract()
later=[f.extract() for f in wk.select('details.fold')]
for h in wk.select('h3'):h['class']='h'
lh=''.join(f'<div class="later"><h3 class="h">{E(f.summary.get_text())}</h3>{inner(f.select_one(".in"))}</div>' for f in later)
# ---- releases
rl=drop_h2(sec('releases')); g=rl.select_one('.grid'); rest=[r for r in rl.select('.rel') if r.select_one('.oh-no')]
more=''
if g and rl.select('.oh-yes') and rest:
    more=f'<details class="fold more"><summary>{len(rest)} more: coming soon, out of state, or Ohio status unknown</summary><div class="in"><div class="grid">{"".join(str(r) for r in rest)}</div></div></details>'
    for r in rest:r.extract()
# ---- headlines
hl=drop_h2(sec('headlines')); H=''
for i,a in enumerate(hl.select('.hl')):
    a['id']=a.get('id') or f'h{i+1}'
    if a.summary:a.summary.string='What this means'
    r=a.select_one('.read-h b'); 
    H+=str(a)
# ---- briefly
bf=drop_h2(sec('briefly')); G={}
for li in bf.select('li'):
    c=li.select_one('.cat'); k=c.get_text() if c else 'More'; c and c.extract(); G.setdefault(k,[]).append(str(li))
for u in bf.find_all('ul',recursive=False):u.extract()
bg=''.join(f'<details class="grp"{" open" if i==0 else ""}><summary>{E(k)} <small>{len(v)} item{"s"*(len(v)!=1)}</small></summary><ul>{"".join(v)}</ul></details>' for i,(k,v) in enumerate(G.items()))
br=bf.select_one('.read'); br=br and br.extract()
# ---- ledger, dram
lg=drop_h2(sec('ledger')); ty=lg.select_one('.tally'); q={k:int(v) for v,k in re.findall(r'(\d+) (hit|missed|open)',ty.get_text().lower())} if ty else {}
q={k:q.get(k,0) for k in('hit','missed','open')}
if ty: ty.replace_with(BeautifulSoup('<div class="score">'+''.join(f'<div style="flex:{q[k]};background:{c}"><b>{q[k]}</b>{k}</div>' for k,c in(('hit','#33691e'),('missed','#97301c'),('open','#1f5f94')))+'</div><p class="note">'+E(ty.get_text())+'</p>','html.parser'))
dr=sec('dram')
KNOWN={'brief','look','week','releases','headlines','briefly','dram','ledger'}
extra=''
for x in m.find_all('section',recursive=False):
    if x.get('id') in KNOWN: continue
    for t in x.select('style'): t.extract()
    for t in x.find_all(style=True): del t['style']
    sh=x.select_one('.sec-head'); hh=x.find('h2'); ti=hh.get_text() if hh else 'Also today'; su=sh.span.get_text() if sh and sh.span else ''
    (sh or hh) and (sh or hh).extract()
    extra+=f'<section id="{x.get("id","extra")}" class="sec feat"><div class="w"><h2 class="h">{E(ti)}</h2>'+(f'<p class="note">{E(su)}</p>' if su else '')+inner(x)+'</div></section>'

greet=m.select_one('.greet'); gt=greet.get_text().replace(greet.b.get_text(),'').strip()
IC={'store':'<path d="M3 9l2-5h14l2 5M4 11v9h16v-9M3 9a3 3 0 006 0 3 3 0 006 0 3 3 0 006 0M10 20v-5h4v5"/>','clock':'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>','eye':'<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>'}
h=e['hero'];bo=e.get('bottle');fe=e.get('feature'); PG={'strip':e.get('strip') or '<span>Design preview, not the live site</span>'}
NAV=[('brief','Today in brief'),('look','Where to look'),('week','This week'),('releases','New releases'),('headlines','Headlines'),('briefly','Briefly'),('dram','Daily Dram'),('ledger','Rumors')]
sj=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
cs={k:v[:2] for k,v in C.items()}
BOT=f'''<section><h2>Bottle of the day</h2><div class="p"><h3>{E(bo['name'])}</h3><span class="note">{E(bo['sub'])}</span><dl>{''.join(f'<div><dt>{E(a)}</dt><dd>{E(z)}</dd></div>' for a,z in bo['facts'])}</dl><p>{E(bo['text'])}</p><p><a href="{bo['link'][1]}"><b>{E(bo['link'][0])}</b></a></p></div></section>''' if bo else ''
FEA=f'''<section><h2>Featured bourbon news</h2><div class="p"><h3 style="font-size:24px;margin-bottom:10px">{E(fe['title'])}</h3><p>{E(fe['text'])}</p><p><a href="{fe['link'][1]}"><b>{E(fe['link'][0])}</b></a></p></div></section>''' if fe else ''
PHOTO=os.path.exists(os.path.join(HERE,'../../assets/v4/kerri-wayne.jpg'))
page=f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bourbon Report · {E(e['date'])}</title>
<meta name="description" content="Ohio's daily bourbon newsletter: where to look today, this week's dates, new releases and the news that matters.">
<meta property="og:title" content="Bourbon Report · {E(e['date'])}"><meta property="og:description" content="{E(h['title'])}"><meta property="og:image" content="{SITE}/assets/v4/social.jpg"><meta property="og:url" content="{SITE}/">
{'<script data-goatcounter="https://bourbonfairclouds.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>' if LIVE else ''}
<link rel="icon" href="{BASE}icon.png"><link rel="apple-touch-icon" href="{BASE}icon.png"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Gloock&family=La+Belle+Aurore&family=Libre+Franklin:wght@400;600;700;800&display=swap">
<style>{open(os.path.join(HERE,'report.css'),encoding='utf-8').read()}</style></head><body>
{'' if LIVE else f"""<div class="pv"><div class="w">{PG['strip']}</div></div>"""}
<header class="mast"><div class="w"><div class="d"><b>{E(e['date']).replace(', ',',<br> ',1)}</b> <span>bourbon.fairclouds.com</span></div><h1><img src="{BASE}logo.webp" width="960" height="581" alt="Bourbon Report. Your Daily Pour of Bourbon News."></h1><div class="oh"><b>Ohio's daily bourbon newsletter</b><a href="{SITE}/subscribe/">Get it free by email</a></div></div></header>
<nav class="nav" aria-label="Sections"><div class="w">{''.join(f'<a href="#{i}">{t}</a>' for i,t in NAV)}<a class="sub1" href="{SITE}/subscribe/">Subscribe free</a></div></nav>
<div class="hero"><img src="{BASE}hero.jpg" alt="A glass of bourbon and an unlabeled bottle on a barrel head, with barrels racked behind" width="1600" height="853"><div class="w"><div class="t"><div class="k">{E(h['kicker'])}</div><h2>{E(h['title'])}</h2><p>{E(h['text'])}</p><div class="st"><span class="tag {h['tag']}">{h['tag'].upper()}</span>{'<span class="tag unc">UNCONFIRMED</span>' if h.get('unconfirmed',True) else ''}<span>{E(h['status'])}</span></div><a class="btn" href="{h['href']}">Read more</a></div>
<div class="hi">{''.join(f'<a href="{x["href"]}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">{IC[x["icon"]]}</svg><b>{E(x["big"])}</b><span>{E(x["text"])}</span></a>' for x in e['highlights'])}</div></div></div>
<div class="w cols"><main>
<section id="brief"><h2 class="h">Today in brief</h2><div class="lead">{inner(lead)}</div>{aws}{legend}</section>
<section id="look"><h2 class="h">Where to look today</h2><span id="drops"></span>{f"""<div class="drophead"><b>{total}</b><span>{'store' if total==1 else 'stores'} on {day}'s drop list, reported by the community</span></div>""" if HAVE else ''}{inner(drops.select_one('.read'))}
<div class="look"><div class="map">{svg}<div class="key"><span><i></i>Drop store today</span><span><i class="o"></i>Bottle sighting</span><span><i class="y"></i>Your city</span></div></div><div>{cards}</div></div>
<div class="find"><label for="city">What's near you?</label><div class="f"><input id="city" list="cl" placeholder="Type your Ohio city" autocomplete="off"><datalist id="cl"></datalist><button class="btn" id="go" type="button">Find</button></div><div id="res" aria-live="polite"></div><p class="note">Distances are straight-line miles between city centers. Your city is remembered on this device only.</p></div>
{''.join(dn)}</section></main>
<aside class="side" aria-label="More today">
{BOT}
<section><h2>Coming soon</h2><div class="p"><ul class="soon">{''.join(f'<li><span class="dt">{d.split()[0]}<b>{d.split()[1]}</b></span><span><a href="{l}">{E(t)}</a><small>{E(x)}</small></span></li>' for d,t,x,l in e['soon'])}</ul><p style="margin-top:14px"><a href="#week"><b>See the full calendar</b></a></p></div></section>
{dr}
{FEA}
</aside>
<section class="sg" aria-label="Bottle sightings">{sightings}</section></div>
<section id="week" class="band"><div class="w"><h2 class="h">This week</h2><div class="wk{'' if later else ' one'}"><div>{inner(wk)}</div>{lh}</div>{lots or ''}</div></section>
{extra}
<section id="releases" class="sec"><div class="w"><h2 class="h">New releases</h2>{inner(rl)}{more}</div></section>
<section id="headlines" class="sec" style="padding-top:0"><div class="w"><h2 class="h">Headlines</h2><div class="hls">{H}</div></div></section>
<section id="briefly" class="band"><div class="w"><h2 class="h">Briefly</h2><div class="lead">{inner(br)}</div><div class="bf">{bg}</div>{inner(bf)}</div></section>
<section id="ledger" class="sec"><div class="w"><h2 class="h">Rumor ledger</h2>{inner(lg)}</div></section>
<section class="kw"><div class="w"><div><h2>A Note from Kerri &amp; Wayne</h2><div class="me{'' if PHOTO else ' np'}">{f'<img class="ph" src="{BASE}kerri-wayne.jpg" alt="Kerri and Wayne" width="150" height="160">' if PHOTO else ''}<div><p class="greet">{E(gt)}</p><div class="sign">Cheers, Kerri &amp; Wayne</div></div></div></div>
<div><h2>The Reader's Pour</h2><p class="rp">{E(e['question'])}</p><ul><li><a href="mailto:webmaster@fairclouds.com?subject=A%20question%20for%20Kerri%20and%20Wayne">Ask us a question</a></li><li><a href="mailto:webmaster@fairclouds.com?subject=My%20tasting%20notes">Share your tasting notes</a></li><li><a href="mailto:webmaster@fairclouds.com?subject=I%20found%20a%20bottle">Tell us about a bottle you found</a></li></ul><p class="note">All three go to <a href="mailto:webmaster@fairclouds.com">webmaster@fairclouds.com</a>.</p></div></div></section>
<footer><div class="w"><div><p>These reports are hand-crafted every day by Wayne with the help of Grok Bot.</p><p>Your feedback and suggestions are always welcome.</p></div><nav aria-label="Site"><a href="{SITE}/reports/{e['pdf']}">Complete report (PDF)</a><a href="{SITE}/archive/">Past reports</a><a href="{SITE}/subscribe/">Subscribe</a><a href="{SITE}/unsubscribe/">Unsubscribe</a></nav></div></footer>
<script>{{
if(innerWidth<640)document.querySelectorAll('.reg[open],.grp[open]').forEach(d=>d.open=false);
// Phones only: show the first few of each long list, with a button for the rest. Without script, everything shows.
const cut=(box,n,label)=>{{if(!box)return;const k=[...box.children].slice(n);if(k.length<2&&n)return;k.forEach(x=>x.classList.add('xtra'));const b=document.createElement('button');b.type='button';b.className='showm';b.textContent=label(k.length);b.setAttribute('aria-expanded','false');const all=()=>{{const o=box.classList.toggle('all');b.textContent=o?'Show less':label(k.length);b.setAttribute('aria-expanded',o)}};b.onclick=all;box.after(b)}};
const q1=s=>document.querySelector(s);
cut(q1('.legend'),0,()=>'What the tags mean');
cut(q1('.days'),3,k=>'Show the rest of the week ('+k+' days)');
cut(q1('.later ul'),0,k=>'Show '+k+' later dates');
cut(q1('#releases .grid'),3,k=>'Show '+k+' more releases');
cut(q1('.soon'),3,k=>'Show '+k+' more');
{{const z=[...document.querySelectorAll('.look .card.none .title')].map(x=>x.textContent),c=q1('.look .card');if(z.length){{const p=document.createElement('p');p.className='zero note';p.textContent='No stores listed today: '+z.join(', ')+'.';c.parentElement.append(p)}}}}
const C={sj(cs)},D={sj(dl)},S={sj(sight)},P={sj(pr)},$=i=>document.getElementById(i),esc=t=>t.replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
$('cl').innerHTML=Object.keys(C).sort().map(c=>`<option value="${{esc(c)}}">`).join('');
const low={{}};for(const c in C)low[c.toLowerCase()]=c;
const mi=(a,b)=>{{const r=Math.PI/180,x=(b[1]-a[1])*r*Math.cos((a[0]+b[0])/2*r),y=(b[0]-a[0])*r;return Math.hypot(x,y)*3959}};
const find=()=>{{const c=low[$('city').value.trim().toLowerCase()],R=$('res');if(!c){{R.innerHTML=$('city').value?'<p style="margin:14px 0 0">That city is not on our Ohio list. Try the nearest larger town.</p>':'';$('you').innerHTML='';return}}
const L=[...D.map(d=>[mi(C[c],C[d[1]]),d[0],d[1],'Drop list today'+(d[2]?', '+d[2]:'')]),...S.map(d=>[mi(C[c],C[d[1]]),d[0],d[1],'Seen '+d[2]+': '+d[3]])].sort((a,b)=>a[0]-b[0]).filter((l,i)=>i<3||l[0]<=60).slice(0,8);
R.innerHTML='<ol>'+L.map(l=>`<li><b>${{l[0]<1?'In town':Math.round(l[0])+' mi'}}</b><span>${{esc(l[1])}}, ${{esc(l[2])}}<small>${{esc(l[3])}}</small></span></li>`).join('')+'</ol>';cut(R.firstChild,3,k=>'Show '+k+' more nearby');
$('you').innerHTML=`<circle class="you" cx="${{(C[c][1]-P.X0)*P.k*P.S+6}}" cy="${{(P.Y1-C[c][0])*P.S+6}}" r="6"/>`;try{{localStorage.setItem('br-city',c)}}catch(e){{}}}};
$('go').onclick=find;$('city').onchange=find;$('city').onkeydown=e=>{{if(e.key==='Enter')find()}};
let saved='';try{{saved=localStorage.getItem('br-city')||''}}catch(e){{}}$('city').value=saved||'{'' if LIVE else 'Medina'}';find();
document.querySelectorAll('path.r').forEach(p=>p.onclick=()=>{{const d=$('r-'+p.dataset.r);if(!d)return;d.open=true;d.scrollIntoView({{block:'nearest'}})}});
const ct=x=>document.querySelectorAll(x).length,flip=(b,o)=>{{b.classList.toggle('shut',!o);b.querySelector('.tg').setAttribute('aria-expanded',o)}};
const rows=[['.sg','h3',ct('.sg>.regions .stop')+' reports'],['#week','h2',ct('.days li')+' days'+(ct('.lot')?', '+ct('.lot')+' raffles':'')],['#releases','h2',ct('.rel')+' bottles'],['#briefly','h2',ct('.grp li')+' items'],['#ledger','h2','{q['open']} open']];
if(innerWidth<=640)for(const [q,h,n] of rows){{const b=q1(q),t=b&&b.querySelector(h);if(!t)continue;b.classList.add('fs');const u=document.createElement('button');u.type='button';u.className='tg';const x=document.createElement('span'),y=document.createElement('small');x.textContent=t.textContent;y.textContent=n;u.append(x,y);t.textContent='';t.append(u);flip(b,false);u.onclick=()=>flip(b,b.classList.contains('shut'))}}
const reveal=()=>{{const t=location.hash.length>1&&$(location.hash.slice(1));if(!t)return;for(let n=t;n;n=n.parentElement){{if(n.tagName==='DETAILS')n.open=true;if(n.classList.contains('shut'))flip(n,true)}}const d=t.matches('.hl')&&t.querySelector('details');if(d)d.open=true;t.scrollIntoView()}};
addEventListener('hashchange',reveal);document.addEventListener('click',e=>{{const a=e.target.closest('a[href^="#"]');if(a&&a.getAttribute('href')===location.hash)reveal()}});reveal();
const nav=[...document.querySelectorAll('.nav a[href^="#"]')],io=new IntersectionObserver(es=>es.forEach(x=>{{if(x.isIntersecting)nav.forEach(a=>a.classList.toggle('on',a.hash==='#'+x.target.id))}}),{{rootMargin:'-20% 0px -70% 0px'}});nav.forEach(a=>{{const t=$(a.hash.slice(1));t&&io.observe(t)}});
}}</script></body></html>'''
if 'id="lotteries"' not in page: page=page.replace('href="#lotteries"','href="#week"')
open(OUT,'w',encoding='utf-8').write(page)
# ---- content check: every link and every sentence of the original must survive
o=BeautifulSoup(raw,'html.parser').main
for t in o.select('style'): t.extract()
r=BeautifulSoup(page,'html.parser')
norm=lambda t:re.sub(r'\s+',' ',t).strip(); full=norm(r.get_text(' ')); 
lost=[norm(t) for t in o.find_all(string=True) if len(norm(t))>3 and not type(t).__name__=='Comment' and norm(t) not in full]
la={a['href'] if not a['href'].startswith('/') else SITE+a['href'] for a in o.select('a[href]')}-{a['href'] for a in r.select('a[href]')}
ids={x['id'] for x in r.select('[id]')}; dead={a['href'] for a in r.select('a[href^="#"]') if a['href'][1:] not in ids}
OKT=('first time in our','do it, there','may matter soon','not useful in Ohio','not official yet',"Today's Drops",'community-reported','More','Your feedback','Know someone','Lotteries & raffles')
date=norm(e['date']); lost=[t for t in lost if not t.startswith(OKT) and not t.endswith('community-reported') and date not in t and t!=SITE and 'Ohio bourbon report' not in t]
la-={SITE,SITE+'/'}
problems+=[f'TEXT LOST: {t[:120]}' for t in lost]+[f'LINK LOST: {x}' for x in la]+[f'DEAD LINK IN PAGE: {x}' for x in dead]
if date not in raw: problems.append('report is not dated '+date)
# every number the editor wrote must already be in the report
src=norm(o.get_text(' '))
def walk(v):
    if isinstance(v,str): yield v
    elif isinstance(v,dict):
        for k,y in v.items():
            if k not in('href','link','icon','tag'): yield from walk(y)
    elif isinstance(v,list):
        for y in v: yield from walk(y)
for t in [t for k in('hero','highlights','bottle','soon','feature') for t in walk(e.get(k) or '')]:
    for n in re.findall(r'\d[\d,.:]*\d|\d',t):
        if n not in src and not t.startswith('#'): print('CHECK BY HAND, number not in report:',n,'|',t)
print('\n'.join('PROBLEM '+p for p in problems) or 'ok','| size',len(page)); sys.exit(0 if LIVE else bool(problems))
