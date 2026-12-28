#!/usr/bin/env python3
"""Bourbon Report archive: keep a dated copy of every published daily report.

  python3 archive.py snapshot [--date YYYY-MM-DD] [--src index.html] [--any]
  python3 archive.py backfill [--rev-range REV]
  python3 archive.py rebuild
  python3 archive.py check

Run from the repository root. Python 3.9+, standard library only.

snapshot : copies the live index.html to archive/YYYY-MM-DD/index.html, adds a
           small "Past reports" bar at the top, records the day in
           archive/manifest.json, then rebuilds archive/index.html.
           The page's own <title> date must equal --date (default: today, US
           Eastern) unless --any is given. A page that fails the sanity checks
           is never archived.
backfill : walks git history, finds the last "Report YYYY-MM-DD" commit for
           each report date, and snapshots any date that is not archived yet.
rebuild  : regenerates archive/index.html and the page bars from the manifest.
check    : verifies every manifest entry has its page, and exits 1 if not.

The archive never changes index.html or anything Grok writes.
"""
import sys, os, re, json, html, subprocess, datetime
from zoneinfo import ZoneInfo

ARCH = "archive"
MANIFEST = os.path.join(ARCH, "manifest.json")
# Set to True once Wayne decides the archive should show up in search engines.
SEARCH_INDEXING = True
ROBOTS = "<!-- archive-robots --><meta name=\"robots\" content=\"noindex,follow\">"
BAR_START, BAR_END = "<!-- archive-bar -->", "<!-- /archive-bar -->"
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
TITLE_RE = re.compile(r"<title>\s*Bourbon Report\s*[–—·|-]\s*\w+,\s+(\w+)\s+(\d{1,2}),\s+(\d{4})\s*</title>")


# ---------- helpers ----------
def today_et():
    return datetime.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")


def text_of(fragment):
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", fragment, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return " ".join(html.unescape(t).split())


def page_date(h):
    m = TITLE_RE.search(h)
    if not m or m.group(1) not in MONTHS:
        return None
    return "%s-%02d-%02d" % (m.group(3), MONTHS.index(m.group(1)) + 1, int(m.group(2)))


def validate(h, want_date=None):
    """Return a list of problems; empty means the page is fit to archive."""
    bad = []
    d = page_date(h)
    if not d:
        bad.append("no dated <title>")
    elif want_date and d != want_date:
        bad.append("page is dated %s, expected %s" % (d, want_date))
    if len(h) < 40000:
        bad.append("page is only %d characters" % len(h))
    for need in ('id="headlines"', "</html>", "<footer>"):
        if need not in h:
            bad.append("missing " + need)
    return bad


def shorten(s, n=230):
    if len(s) <= n:
        return s
    cut = s[:n]
    k = max(cut.rfind(". "), cut.rfind("; "))
    return (cut[:k + 1] if k > 90 else cut.rsplit(" ", 1)[0] + "…")


def extract(h):
    """Pull a one-paragraph summary, top headlines and search keywords."""
    v4 = "/assets/v4/" in h
    lead = (re.search(r'<div class="hero">.*?</h2>\s*<p>(.*?)</p>', h, re.S) if v4 else None) or \
        re.search(r'<section id="(?:read|brief)".*?<p>(.*?)</p>', h, re.S)
    hs = re.search(r'<section id="headlines".*?</section>', h, re.S)
    titles = []
    if hs:
        for m in re.finditer(r'<div class="title">(.*?)</div>|<h3 class="hl-title">(.*?)</h3>', hs.group(0), re.S):
            t = re.sub(r"^(New|Carried over|Unconfirmed)\s+", "", text_of(m.group(1) or m.group(2)))
            if t:
                titles.append(t)
    summary = text_of(lead.group(1)) if lead else (titles[0] if titles else "")
    words, seen = [], set()
    for pat in (r'<div class="title">(.*?)</div>', r'<div class="name">(.*?)</div>',
                r'<span class="chip">(.*?)</span>', r'<div class="maker">(.*?)</div>',
                r'<h3 class="hl-title">(.*?)</h3>', r'<div class="lot-h"><b>(.*?)</b>', r'<div class="sub">(.*?)</div>'):
        for m in re.finditer(pat, h, re.S):
            t = text_of(m.group(1)).lower()
            if t and t not in seen:
                seen.add(t)
                words.append(t)
    kw = " | ".join(words)[:2400]
    return {"summary": shorten(summary), "top": titles[:3], "kw": kw,
            "layout": "v4" if v4 else "v2" if lead else "v1"}


def load_manifest():
    if os.path.exists(MANIFEST):
        return json.load(open(MANIFEST, encoding="utf-8"))
    return []


def save_manifest(m):
    m.sort(key=lambda e: e["date"], reverse=True)
    os.makedirs(ARCH, exist_ok=True)
    json.dump(m, open(MANIFEST, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def pretty(d, short=False):
    dt = datetime.date.fromisoformat(d)
    if short:
        return dt.strftime("%a %b ") + str(dt.day)
    return dt.strftime("%A, %B ") + str(dt.day) + dt.strftime(", %Y")


def pdf_for(d):
    p = "reports/Bourbon-Report-%s.pdf" % d
    return "/" + p if os.path.exists(p) else None


# ---------- per-day page bar ----------
def bar_html(d):
    pdf = pdf_for(d)
    pdf_link = '<a href="%s">PDF</a>' % pdf if pdf else ""
    return f"""{BAR_START}
<div id="arch-bar" style="background:#f5e6d1;color:#1e1a15;font:600 14px/1.4 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;padding:8px 14px;display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;border-bottom:1px solid #e1ddd5;position:relative;z-index:20">
  <span>Archived report &middot; {html.escape(pretty(d))}</span>
  <a href="/archive/" style="color:#9c540a">&larr; All past reports</a>
  <a id="arch-prev" href="#" style="color:#9c540a;display:none">&lsaquo; Previous day</a>
  <a id="arch-next" href="#" style="color:#9c540a;display:none">Next day &rsaquo;</a>
  <a href="/" style="color:#9c540a">Today&rsquo;s report</a>
  {pdf_link}
</div>
<script>
(function(){{
  var d="{d}";
  fetch("/archive/manifest.json").then(function(r){{return r.json();}}).then(function(m){{
    var ds=m.map(function(e){{return e.date;}}).sort(), i=ds.indexOf(d);
    function set(id,x){{var a=document.getElementById(id);if(a&&x){{a.href="/archive/"+x+"/";a.style.display="inline";}}}}
    if(i>0)set("arch-prev",ds[i-1]);
    if(i>=0&&i<ds.length-1)set("arch-next",ds[i+1]);
  }}).catch(function(){{}});
}})();
</script>
{BAR_END}"""


def put_bar(h, d):
    # The template's head comment contains the text "<body>", so locate the real tag after </head>.
    h = re.sub(re.escape(BAR_START) + r".*?" + re.escape(BAR_END) + r"\n?", "", h, flags=re.S)
    h = re.sub(r"<!-- archive-robots -->.*?>\n?", "", h)
    if not SEARCH_INDEXING:
        h = h.replace("</head>", ROBOTS + "\n</head>", 1)
    i = h.index("</head>")
    m = re.compile(r"<body[^>]*>").search(h, i)
    return h[:m.end()] + "\n" + bar_html(d) + h[m.end():]


# ---------- archive index ----------
INDEX_HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bourbon Report – Past reports</title>
<meta name="description" content="Every past issue of the Bourbon Report, searchable by bottle, distillery, store or topic.">
<link rel="icon" href="/assets/v4/icon.png">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Gloock&family=Libre+Franklin:wght@400;600;700&display=swap">
<script data-goatcounter="https://bourbonfairclouds.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
<style>
:root{color-scheme:light dark;--bg:light-dark(#F7F0E5,#1a1411);--card:light-dark(#fffaf1,#271e18);--ink:light-dark(#211A16,#f3e8d8);--soft:light-dark(#64544a,#bda994);--line:light-dark(#dccdb8,#46372c);--link:light-dark(#8a431b,#eda462);--head:Gloock,Georgia,serif}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "Libre Franklin",system-ui,sans-serif}
a{color:var(--link)}.top{background:radial-gradient(ellipse 60% 130% at 50% 40%,#4a2f1f,#211A16 75%);text-align:center;padding:16px}.top img{width:min(70vw,280px);height:auto;display:block;margin:auto}
nav{background:#38251B;text-align:center;padding:4px 12px}nav a{display:inline-block;color:#F7F0E5;font-weight:600;padding:12px 14px;text-decoration:none}nav a:hover{text-decoration:underline}
main{max-width:860px;margin:auto;padding:32px 18px 60px}h1,h2{font-family:var(--head);font-weight:400;line-height:1.12}h1{font-size:clamp(32px,6vw,44px);margin:0 0 10px}h2{font-size:26px;margin:36px 0 12px;padding-bottom:8px;border-bottom:2px solid #A65A2A}
.note,.arch-row .t,.arch-row .p{color:var(--soft);font-size:14px}
.arch-search{width:100%;font:inherit;min-height:50px;padding:0 16px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink)}
.arch-row{display:grid;grid-template-columns:6.5rem minmax(0,1fr);gap:4px 16px;padding:16px 0;border-bottom:1px solid var(--line);color:var(--ink);text-decoration:none}.arch-row:hover .s{text-decoration:underline}
.arch-row .d{font:400 18px/1.25 var(--head);color:var(--link)}.arch-row .t,.arch-row .p{grid-column:2}@media(max-width:520px){.arch-row{grid-template-columns:1fr}.arch-row .t,.arch-row .p{grid-column:1}}
.arch-empty{display:none;color:var(--soft)}footer{margin-top:44px;font-size:14px;color:var(--soft)}
</style>
</head>
"""


def build_index(m):
    if not m:
        return
    head = INDEX_HEAD if SEARCH_INDEXING else INDEX_HEAD.replace("</head>", ROBOTS + "\n</head>", 1)
    months, order = {}, []
    for e in m:
        key = e["date"][:7]
        if key not in months:
            months[key] = []
            order.append(key)
        months[key].append(e)
    blocks = []
    for key in order:
        y, mo = key.split("-")
        rows = []
        for e in months[key]:
            pdf = pdf_for(e["date"])
            top = " · ".join((e.get("top") or [])[1:] if e.get("layout") == "v1" else [])
            rows.append(
                f'<a class="arch-row" href="/archive/{e["date"]}/" data-k="{html.escape((e["summary"] + " " + " ".join(e.get("top") or []) + " " + e.get("kw", "")).lower(), quote=True)}">'
                f'<span class="d">{html.escape(pretty(e["date"], True))}</span>'
                f'<span class="s">{html.escape(e["summary"])}</span>'
                + (f'<span class="t">{html.escape(top)}</span>' if top else "")
                + (f'<span class="p">PDF version also available</span>' if pdf else "")
                + "</a>")
        blocks.append(f'<section class="arch-month-block"><h2 class="arch-month">{MONTHS[int(mo) - 1]} {y}</h2>'
                      f'<div class="arch-list">\n' + "\n".join(rows) + "\n</div></section>")
    page = f"""{head}<body>
<header class="top"><a href="/"><img src="/assets/v4/logo.webp" width="960" height="581" alt="Bourbon Report"></a></header>
<nav aria-label="Archive"><a href="/">Today&rsquo;s report</a><a href="/subscribe/">Subscribe free</a></nav>
<main>
<h1>Past reports</h1>
<p class="note">{len(m)} daily reports since {html.escape(pretty(m[-1]["date"]))}, as they were published. Search by bottle, distillery, store or topic. Prices, stock and dates are as of each report&rsquo;s own day.</p>
<input id="q" class="arch-search" type="search" placeholder="Search past reports (Weller, Blanton&rsquo;s...)" aria-label="Search past reports" autocomplete="off">
<p id="none" class="arch-empty">No past report mentions that.</p>
{chr(10).join(blocks)}
<footer>
  <p>These reports are hand-crafted every day by Wayne with the help of Grok Bot.</p>
  <p>Know someone who&#39;d like this? <a href="/subscribe/">Subscribe</a> · <a href="/unsubscribe/">Unsubscribe</a></p>
</footer>
</main>
<script>
(function(){{
  var q=document.getElementById("q"), none=document.getElementById("none");
  var rows=[].slice.call(document.querySelectorAll(".arch-row")), blocks=[].slice.call(document.querySelectorAll(".arch-month-block"));
  q.addEventListener("input",function(){{
    var t=q.value.toLowerCase().trim().split(/\\s+/).filter(Boolean), shown=0;
    rows.forEach(function(r){{
      var k=r.getAttribute("data-k"), ok=t.every(function(w){{return k.indexOf(w)>-1;}});
      r.style.display=ok?"":"none"; if(ok)shown++;
    }});
    blocks.forEach(function(b){{
      b.style.display=[].some.call(b.querySelectorAll(".arch-row"),function(r){{return r.style.display!=="none";}})?"":"none";
    }});
    none.style.display=shown?"none":"block";
  }});
}})();
</script>
</body>
</html>
"""
    open(os.path.join(ARCH, "index.html"), "w", encoding="utf-8").write(page)


# ---------- commands ----------
def add_page(h, d, m):
    out = os.path.join(ARCH, d)
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(put_bar(h, d))
    e = {"date": d, **extract(h)}
    m[:] = [x for x in m if x["date"] != d] + [e]
    return e


def cmd_snapshot(args):
    src = args[args.index("--src") + 1] if "--src" in args else "index.html"
    want = args[args.index("--date") + 1] if "--date" in args else today_et()
    h = open(src, encoding="utf-8").read()
    bad = validate(h, None if "--any" in args else want)
    if bad:
        sys.exit("NOT archived: " + "; ".join(bad))
    d = page_date(h)
    m = load_manifest()
    e = add_page(h, d, m)
    for old in m:                                    # fill in summaries that earlier versions of this script left blank
        if not old.get("summary"):
            q = os.path.join(ARCH, old["date"], "index.html")
            if os.path.exists(q):
                old.update(extract(open(q, encoding="utf-8").read()))
    save_manifest(m)
    build_index(m)
    print("archived", d, "|", e["layout"], "|", e["summary"][:100])


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout


def cmd_backfill(args):
    rng = args[args.index("--rev-range") + 1] if "--rev-range" in args else "HEAD"
    log = git("log", rng, "--format=%H %s", "--", "index.html").splitlines()
    m, have, got = load_manifest(), set(), []
    have = {e["date"] for e in m}
    latest = {}
    for line in log:  # newest first; keep newest valid page per report date
        sha, _, subj = line.partition(" ")
        if not re.match(r"Report \d{4}-\d{2}-\d{2}", subj):
            continue
        try:
            h = git("show", sha + ":index.html")
        except subprocess.CalledProcessError:
            continue
        d = page_date(h)
        if d and d not in latest and d not in have and not validate(h, d):
            latest[d] = h
    for d in sorted(latest):
        add_page(latest[d], d, m)
        got.append(d)
    if got:
        save_manifest(m)
        build_index(m)
    print("backfilled:", ", ".join(got) if got else "nothing new")


def cmd_rebuild(_):
    m = load_manifest()
    for e in m:
        p = os.path.join(ARCH, e["date"], "index.html")
        h = open(p, encoding="utf-8").read()
        open(p, "w", encoding="utf-8").write(put_bar(h, e["date"]))
    build_index(m)
    print("rebuilt", len(m), "pages")


def cmd_check(_):
    m = load_manifest()
    miss = [e["date"] for e in m if not os.path.exists(os.path.join(ARCH, e["date"], "index.html"))]
    if miss or not os.path.exists(os.path.join(ARCH, "index.html")):
        sys.exit("problems: missing " + ", ".join(miss or ["archive/index.html"]))
    print("ok:", len(m), "reports,", m[0]["date"] if m else "-", "to", m[-1]["date"] if m else "-")


if __name__ == "__main__":
    a = sys.argv[1:]
    cmds = {"snapshot": cmd_snapshot, "backfill": cmd_backfill, "rebuild": cmd_rebuild, "check": cmd_check}
    if a and a[0] in cmds:
        cmds[a[0]](a[1:])
    else:
        print(__doc__)
