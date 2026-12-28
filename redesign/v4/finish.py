#!/usr/bin/env python3
"""Bourbon Report v4: Claude's final edit, then the web page, the PDF and the email.

  python3 redesign/v4/finish.py redesign/draft.html          (run from the repo root)

Reads the draft Grok wrote and creates, in redesign/v4/out/ :
  index.html        the web page            -> publish as index.html
  report.pdf        the PDF                 -> publish in reports/ (or make it from print.html)
  print.html        what the PDF is made from
  email.html        the email body          -> replace {{UNSUBSCRIBE_URL}} for each reader
  email.txt         plain-text email body   -> same placeholder
  admin_edit_card.html  card for admin.html
  check_these.txt   every change Claude made, numbered, for Grok to check
  result.json       what happened

Veto: python3 redesign/v4/finish.py redesign/draft.html --reject 3,7,hero
  rebuilds everything without those changes. Uses the saved reply, so it is quick and free.

Exit codes: 0 = everything built, with Claude's edit
            2 = everything built in the new format, but Claude's edit was not available. Still publish.
            1 = nothing usable. Do NOT publish the draft or the old layout.
Needs ANTHROPIC_API_KEY. Python 3.9+. No other installs (BeautifulSoup is in vendor/).
"""
import sys, os, re, json, html, time, glob, shutil, subprocess, datetime, urllib.request, urllib.error, traceback
from pathlib import Path
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
try:
    import bs4
except ImportError:
    sys.path.insert(0, str(HERE / "vendor"))
from bs4 import BeautifulSoup, NavigableString, Comment
SITE = "https://bourbon.fairclouds.com"
E = lambda t: html.escape(str(t), quote=True)
norm = lambda t: re.sub(r"\s+", " ", str(t)).strip()
LOG = []
def say(level, msg):
    LOG.append((level, msg)); print(f"[{datetime.datetime.now():%H:%M:%S}] {level:5} {msg}", flush=True)

# ------------------------------------------------------------------ Claude
ATTEMPTS = [  # first that the account accepts wins; the last one is the setup analyze.py already uses
    {"model": "claude-opus-5-6", "max_tokens": 32000, "output_config": {"effort": "high"}},
    {"model": "claude-opus-5-6", "max_tokens": 32000},
    {"model": "claude-sonnet-5-5", "max_tokens": 16000, "thinking": {"type": "between_tools"}}]

def call_claude(system, user):
    fake = os.environ.get("BR_FAKE_REPLY")          # tests only
    if fake:
        return Path(fake).read_text(encoding="utf-8")
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    last = None
    while ATTEMPTS:
        cfg = ATTEMPTS[0]
        for n in range(3):
            body = json.dumps({**cfg, "system": system, "messages": [{"role": "user", "content": user}]}).encode()
            req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
                "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=420) as r:
                    d = json.load(r)
                if d.get("stop_reason") == "max_tokens":
                    raise ValueError("reply was cut off")
                say("OK", f"Claude replied ({cfg['model']}, {d.get('usage', {}).get('output_tokens', '?')} tokens)")
                return "".join(b.get("text", "") for b in d["content"] if b.get("type") == "text")
            except urllib.error.HTTPError as x:
                last = f"{cfg['model']}: HTTP {x.code} {x.read().decode('utf-8', 'replace')[:200]}"
                say("WARN", last)
                if x.code in (400, 401, 403, 404):
                    break
            except Exception as x:
                last = f"{cfg['model']}: {x}"; say("WARN", last)
            time.sleep(5 * (n + 1))
        ATTEMPTS.pop(0)
    raise RuntimeError(last)

# ------------------------------------------------------------------ guards: nothing new may be added
SMALL = set("a an and are as at be but by can for from has have if in is it its may more no not now of on one only or our "
            "over see so some still than that the their them then there these they this to today two three four five up was were what when where who will with yet you your "
            "still check nothing none both each other also any all about after before until watch look read here next new every how why which while out open closed "
            "sunday monday tuesday wednesday thursday friday saturday quiet busy just never".split())
MONTHS = {"jan": "january", "feb": "february", "mar": "march", "apr": "april", "jun": "june", "jul": "july", "aug": "august",
          "sep": "september", "oct": "october", "nov": "november", "dec": "december"}
def words_of(src): return set(re.findall(r"[a-z0-9]+(?:['’][a-z]+)?", src.lower())) | set(re.findall(r"[a-z0-9]+", src.lower()))
def new_facts(text, src):
    """Numbers and names in text that the draft does not contain, matched as whole words."""
    bad, have = [], words_of(src)
    for n in re.findall(r"\d[\d,.:]*\d|\d", text):
        if not re.search(r"(?<![\d.,:])" + re.escape(n) + r"(?![\d]|[.,:]\d)", src): bad.append(n)
    for m in re.finditer(r"[A-Z][A-Za-z]*(?:['’][A-Za-z]+)?", text):
        w = m[0]; k = re.sub(r"['’]s$", "", w).lower()
        if k in SMALL or k in have or MONTHS.get(k, "~") in have: continue
        opens = re.search(r"(^|[.!?:]\s+)$", text[:m.start()]) and re.match(r"\s+[a-z]", text[m.end():])
        if not opens: bad.append(w)                                  # an ordinary word opening a sentence is fine
    # a run of names must appear together in the draft, so two real names cannot be joined into a new one
    flat = " ".join(re.findall(r"[a-z0-9]+", src.lower()))
    for run in re.findall(r"[A-Z][A-Za-z'’]+(?: [A-Z][A-Za-z'’]+)+", text):
        ws = [re.sub(r"['’]s$", "", w).lower() for w in run.split()]
        for x, y in zip(ws, ws[1:]):
            if x in SMALL or y in SMALL or x in MONTHS or y in MONTHS: continue
            if f"{x} {y}" not in flat and f"{x} s {y}" not in flat and f"{x}s {y}" not in flat and run not in bad: bad.append(run)
    return bad
def banned(text):
    if re.search(r"Harris|https?://|www\.|[\w.+-]+@[\w-]+\.", text): return "last name, web or email address"
    if re.search(r"[<>{}]", text): return "markup"
    if re.search("[\U0001F300-\U0001FAFF\u2600-\u27BF]", text): return "emoji"

WD = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
DATE = re.compile(r"(?:\b(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,? )?\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{1,2})\b(?!\d)")
def as_date(m, near):
    """The date a match means, in the year that puts it closest to `near`."""
    mon = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"].index(m[2].lower()) + 1; best = None
    for y in (near.year - 1, near.year, near.year + 1):
        try: x = datetime.date(y, mon, int(m[3]))
        except ValueError: continue
        if best is None or abs((x - near).days) < abs((best - near).days): best = x
    return best
def wrong_weekday(text, near):
    for m in DATE.finditer(text):
        x = as_date(m, near)
        if x is None or (m[1] and WD[x.weekday()] != m[1].lower() + "day"): return m[0]
def new_dates(text, src):
    """Month-and-day dates in text that the draft never mentions."""
    have = {(m[2].lower(), int(m[3])) for m in DATE.finditer(src)} | {(datetime.date.fromisoformat(x).strftime("%b").lower(), int(x[8:])) for x in re.findall(r"\b20\d\d-\d\d-\d\d\b", src)}
    have |= {(m[1].lower(), int(m[2])) for m in re.finditer(r"\b(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC) (\d{1,2})\b", src)}
    return [m[0] for m in DATE.finditer(text) if (m[2].lower(), int(m[3])) not in have]
# Sentences in a rumor note that only say we found nothing.
EMPTY = re.compile(r"\b(?:today['’]s|our|today) facts\b|\bno new facts\b|\bno facts (?:on|about)\b|\bnot addressed in\b", re.I)
MAX_EDITS, MAX_TAGS = 250, 40
TAGS = {"new": "NEW", "act": "ACT", "watch": "WATCH", "skip": "SKIP", "unc": "UNCONFIRMED"}

class Draft:
    def __init__(s, path):
        s.soup = BeautifulSoup(Path(path).read_text(encoding="utf-8"), "html.parser")
        s.main = s.soup.main
        if not s.main: raise SystemExit("the draft has no <main>")
        for c in s.main.find_all(string=lambda t: isinstance(t, Comment)): c.extract()
        d = re.search(r"\w+day, \w+ \d{1,2}, \d{4}", s.soup.title.get_text() if s.soup.title else "") or re.search(r"\w+day, \w+ \d{1,2}, \d{4}", s.main.get_text(" "))
        if not d: raise SystemExit("the draft has no date")
        s.date = d[0]; s.day = datetime.datetime.strptime(s.date, "%A, %B %d, %Y").date()
        s.cleaned = 0
        for lot in s.main.select(".lot"):
            links = {a["href"].rstrip("/") for a in lot.select("a[href]")}
            for n in list(lot.find_all(string=True)):
                if n.parent.name == "a": continue
                t = re.sub(r"\s*Source: (https?://\S+)", lambda m: "" if m[1].rstrip("/.,") in links else m[0], str(n))
                if t != str(n): n.replace_with(NavigableString(t)); s.cleaned += 1
        s.ledger_notes = s.fix_ledger()
        s.nodes = [n for n in s.main.find_all(string=True) if n.strip() and n.parent.name not in ("style", "script")]
        s.text = norm(s.main.get_text(" ")); s.orig = s.text
        s.ids = [x["id"] for x in s.main.select("[id]")]
        s.edits, s.dropped = [], []
        s.blocks = [norm(b.get_text(" ")) for b in s.main.select(".rel,.lot,.hl,.stop,.lrow,.aws > div,.read p,.days li,details.fold li,#briefly li")]
        s.df = {}
        for b in s.blocks:
            for w in words_of(b): s.df[w] = s.df.get(w, 0) + 1
    def borrowed(s, text, about):
        """Numbers in text that the draft never ties to the thing it is about (a price from another bottle)."""
        names = [re.sub(r"['’]s$", "", w).lower() for w in re.findall(r"[A-Z][A-Za-z'’]{2,}", about)]
        names = sorted({w for w in names if w not in SMALL and w not in MONTHS and s.df.get(w)}, key=lambda w: s.df[w])
        names = [w for w in names if s.df[w] <= 10][:3]
        if not names: return []
        near = " ".join(b for b in s.blocks if words_of(b) & set(names))
        return [n for n in re.findall(r"\$?\d[\d,.:]*\d|\d", text) if n.strip("$") not in ("18", "20") and not re.search(r"(?<![\d.,:])" + re.escape(n.strip("$")) + r"(?![\d]|[.,:]\d)", near)]
    def fix_ledger(s):
        """Every open rumor with nothing new says "No news today." first. Grok marks real news by putting today's date in the note."""
        n, today = 0, re.compile(rf"\b{s.day:%b}[a-z]*\.? {s.day.day}\b(?!\d)|{s.day}")
        for row in s.main.select("#ledger .lrow"):
            if not row.select_one(".tag.open") or row.select_one(".tag.new"): continue
            p = row.select_one("p.s") or row.find("p")
            if p is None: continue
            t = norm(p.get_text()); parts = t.split(" · ")
            f = re.search(r"First printed (\d{4}-\d{2}-\d{2})", t)
            if len(parts) < 2 or not f or f[1] == str(s.day): continue
            note = parts[-1] if len(parts) > 2 else ""
            if today.search(note) or note.lower().startswith("no news today"): continue
            keep = [q for q in re.split(r"(?<=[.;])\s+", note) if q and not EMPTY.search(q)]
            rest = " ".join(keep).strip(" ;"); rest = rest[:1].upper() + rest[1:]
            if rest and rest[-1] not in ".!?": rest += "."
            new = " · ".join(parts[:-1] if len(parts) > 2 else parts) + " · " + norm("No news today. " + rest)
            if p.find("a"):                                             # keep links: only add the words in front of the note
                last = [x for x in p.find_all(string=True) if " · " in str(x)][-1]; a, b = str(last).rsplit(" · ", 1); last.replace_with(NavigableString(a + " · No news today. " + b))
            else: p.string = new
            n += 1
        return n
    def listing(s):
        out, here = [], None
        for i, n in enumerate(s.nodes):
            if n.parent.get("class") and "tag" in n.parent["class"]: 
                out.append(f"   [tag {norm(n)}]" + (f" (tag{i})" if n.find_parent("li") or n.find_parent(class_=["rel", "lot"]) else "")); continue
            p = n.find_parent(attrs={"id": True})
            if p is not None and p.get("id") != here:
                here = p["id"]; out.append(f"--- #{here}")
            a = n.find_parent("div", class_="aws")
            if a: 
                rows = a.find_all("div", recursive=False); k = next((q for q, x in enumerate(rows) if x is n.parent or any(y is x for y in n.parents)), None)
                if k is not None: out.append(f"   (brief{k})")
            out.append(f"{i}: {norm(n)}")
        return "\n".join(out)
    def edit(s, x):
        f, r, why = str(x.get("find", "")), str(x.get("replace", "")), norm(x.get("why", ""))
        def no(reason): s.dropped.append({"find": f, "replace": r, "reason": reason})
        try: n = s.nodes[int(x["line"])]
        except Exception: return no("no such line")
        cur = str(n)
        if cur.count(f) != 1 or not f.strip():
            f2 = re.sub(r"\\?\s+", r"\\s+", re.escape(norm(f)))
            m = re.findall(f2, cur) if f.strip() else []
            if len(m) != 1: return no("text not found exactly once in that line")
            f = m[0]
        if n.find_parent(id="dram") is not None or n.find_parent(id="drops") is not None: return no("ready-made section, not edited")
        box0 = n.find_parent(class_="lrow"); chk = r
        if box0 is not None:                                             # a rumor row may turn "Saturday" into its date: near the day it was first printed
            fp = re.search(r"First printed (\d{4}-\d{2}-\d{2})", box0.get_text(" "))
            if fp:
                base = datetime.date.fromisoformat(fp[1])
                chk = DATE.sub(lambda m: ";" if (x := as_date(m, base)) and abs((x - base).days) <= 10 else m[0], r)
        b = banned(r) or (new_facts(chk, s.orig) and "adds something not in the draft: " + ", ".join(new_facts(chk, s.orig)))
        if not b and new_dates(chk, s.orig): b = "date is not in the draft: " + ", ".join(new_dates(chk, s.orig))
        if not b and wrong_weekday(r, s.day): b = "weekday and date do not match: " + wrong_weekday(r, s.day)
        if b: return no(b)
        box = n.find_parent(class_=["rel", "lot", "hl", "stop", "lrow"]) or n.find_parent("li") or n.parent
        extra = [k for k in re.findall(r"\$?\d[\d,.:]*\d|\d", chk) if k not in f and k not in norm(box.get_text(" "))]
        if extra and s.borrowed(" ".join(extra), box.get_text(" ")): return no("number belongs to something else in the draft: " + ", ".join(extra))
        if len(r) > len(f) + 200: return no("replacement much longer than the original")
        t = cur.replace(f, r, 1); t = re.sub(r"[ \t]{2,}", " ", t)
        k = NavigableString(t); n.replace_with(k); s.nodes[int(x["line"])] = k
        s.edits.append({"was": norm(f), "now": norm(r) or "(removed)", "why": why})
    def retag(s, x):
        w, want, why = str(x.get("where", "")).lstrip("#"), [t for t in x.get("set", []) if t in TAGS], norm(x.get("why", ""))
        if re.fullmatch(r"tag\d+", w):                      # one tag on a list item, release or raffle; an empty set removes it
            i = int(w[3:]); n = s.nodes[i] if i < len(s.nodes) else None; t = n.parent if n is not None else None
            if t is None or "tag" not in (t.get("class") or []) or not (t.find_parent("li") or t.find_parent(class_=["rel", "lot"])):
                return s.dropped.append({"find": w, "replace": " ".join(want), "reason": "no tag there to change"})
            was, box = norm(t.get_text()), t.find_parent(["li", "article"]) or t.parent.parent
            if want: t["class"] = ["tag", want[0]]; n.replace_with(TAGS[want[0]])
            else: t.extract()
            s.edits.append({"was": f"{was}: {norm(box.get_text(' '))[:90]}", "now": TAGS[want[0]] if want else "(tag removed)", "why": why}); return
        if not want: return
        if re.fullmatch(r"h\d+", w):
            a = s.main.find(id=w); box = a.find("div") if a else None
        elif re.fullmatch(r"brief\d+", w):
            rows = s.main.select(".aws > div"); i = int(w[5:]); box = rows[i] if i < len(rows) else None; want = [t for t in want if t != "unc"][:1] + (["unc"] if "unc" in want else [])
        else: box = None
        old = box.select(":scope > .tag") if box else []
        if not old: return s.dropped.append({"find": w, "replace": " ".join(want), "reason": "no tag there to change"})
        was = " ".join(norm(t.get_text()) for t in old); now = " ".join(TAGS[t] for t in want)
        if was == now: return
        for t in want:
            k = s.soup.new_tag("span"); k["class"] = ["tag", t]; k.string = TAGS[t]; old[0].insert_before(k)
        for t in old: t.extract()
        ti = s.main.find(id=w).select_one(".hl-title").get_text() if w[0] == "h" else box.get_text(" ")
        s.edits.append({"was": f"{was}: {norm(ti)[:90]}", "now": now, "why": why})

# ------------------------------------------------------------------ front-page items without Claude
def short(t, n):
    w = norm(t).split()
    return norm(t) if len(w) <= n else " ".join(w[:n]).rstrip(",;:") + "…"
MON = r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
def auto_items(d):
    m, g = d.main, {}
    h = m.select_one(".hl")
    if h:
        c = [k for t in h.select(".tag") for k in t["class"]]
        g["hero"] = {"tag": next((k for k in ("act", "watch", "skip") if k in c), "new"), "unconfirmed": "unc" in c,
                     "title": norm(h.select_one(".hl-title").get_text()), "text": norm((h.select_one(".hl-sum") or h.select_one(".hl-title")).get_text()),
                     "status": norm(h.select_one(".read-h span").get_text()) if h.select_one(".read-h span") else "", "href": "#" + h.get("id", "headlines")}
    else:
        g["hero"] = {"tag": "watch", "unconfirmed": False, "title": "Today's Ohio bourbon report", "text": short((m.select_one("#brief .read") or m).get_text(" "), 40), "status": "", "href": "#brief"}
    hi = []; dr = m.select_one("#drops .sec-head span")
    if dr:
        n = re.search(r"\d+ stores?", dr.get_text()); hi.append({"icon": "store", "big": n[0] if n else "Drops", "text": "on today's community-reported drop list", "href": "#look"})
    best = (0, "")
    for li in m.select("#week .days li"):
        n = re.search(r"drop day: (\d+)", li.get_text(" "))
        if n and int(n[1]) > best[0]: best = (int(n[1]), norm(li.select_one(".when").get_text(" ")).title())
    if best[0]: hi.append({"icon": "eye", "big": f"{best[0]} stores", "text": f"are listed for {best[1]}, the biggest drop day this week", "href": "#week"})
    soon = []
    for li in m.select("#week details.fold li"):
        b = li.find("b"); q = b and re.search(MON + r"\w* (\d{1,2})", b.get_text())
        if q:
            t = norm("".join(x.get_text() if hasattr(x, "get_text") else str(x) for x in li.contents if x is not b and getattr(x, "name", "") != "a"))
            a = li.select_one('a[href^="#"]'); p = re.split(r"(?<=[a-z0-9)])\. ", t, maxsplit=1)
            soon.append([f"{q[1]} {q[2]}", short(p[0].rstrip("."), 12), short(p[1], 14) if len(p) > 1 else "", a["href"] if a else "#week"])
    soon = [x for x in soon if not re.search(r"local residents only|cannot enter|not a participating|not eligible", x[1] + x[2], re.I)]
    g["soon"] = soon[:4]
    if soon: hi.append({"icon": "clock", "big": soon[0][0], "text": short(soon[0][1], 14), "href": soon[0][3]})
    while len(hi) < 3: hi.append({"icon": "clock", "big": ["This week", "Rumors", "Headlines"][len(hi)], "text": "See what is on the calendar" if not len(hi) else "See today's list", "href": ["#week", "#ledger", "#headlines"][len(hi)]})
    g["highlights"] = hi[:3]
    st = m.select_one("#look .stop")
    if st and st.select_one(".chip") and st.select_one(".stop-h b"):
        g["bottle"] = {"name": norm(st.select_one(".chip").get_text()), "sub": "Latest community sighting", "facts": [["Reported at", norm(st.select_one(".stop-h b").get_text()).replace(" · ", ", ")], ["When", norm(st.select_one("time").get_text()) if st.select_one("time") else "Not stated"]],
                       "text": "Reported by a shopper, not official OHLQ inventory.", "link": ["See the sightings", "#sightings"]}
    for li in m.select("#briefly li"):
        c = li.select_one(".cat")
        if c and "Industry" in c.get_text():
            t = norm(" ".join(x for x in li.find_all(string=True) if x.parent.name not in ("a",) and not (x.parent.get("class") and {"tag", "cat"} & set(x.parent["class"])))); p = re.split(r"(?<=[a-z0-9)%])\. ", t, maxsplit=1)
            g["feature"] = {"title": "In the industry", "text": short(p[0].rstrip(".") + ".", 34), "link": ["Read it in Briefly", "#briefly"]}; break
    g["question"] = "What bottle are you hoping to find in Ohio next?"
    return g

def check_items(g, d):
    """Return {part: reason} for front-page parts that break a rule."""
    bad = {}; hrefs = {"#" + i for i in d.ids} | {"#sightings", "#lotteries" if "lotteries" in d.ids else "#week"}
    src = d.orig + " " + d.text
    def walk(v):
        if isinstance(v, str): yield v
        elif isinstance(v, dict):
            for k, y in v.items():
                if k not in ("icon", "tag"): yield from walk(y)
        elif isinstance(v, list):
            for y in v: yield from walk(y)
    for part in ("hero", "highlights", "bottle", "soon", "feature", "question"):
        v = g.get(part)
        if v is None:
            if part not in ("bottle", "feature"): bad[part] = "missing"
            continue
        try:
            for t in walk(v):
                if t.startswith("#"):
                    if t not in hrefs: bad[part] = "link to a place that is not on the page: " + t
                    continue
                n = banned(t) or (part != "question" and new_facts(t, src) and "not in the draft: " + ", ".join(new_facts(t, src)))
                n = n or (new_dates(t, src) and "date is not in the draft: " + ", ".join(new_dates(t, src))) or (wrong_weekday(t, d.day) and "weekday and date do not match: " + wrong_weekday(t, d.day))
                if n: bad[part] = n
            for item in ([v] if isinstance(v, dict) else v if isinstance(v, list) else []):
                about = item["name"] if part == "bottle" else " ".join(t for t in walk(item) if not t.startswith("#"))
                w = d.borrowed(" ".join(t for t in walk(item) if not t.startswith("#")), about)
                if w and part != "bottle" or part == "bottle" and [x for x in w if "$" in x]: bad[part] = "number not tied to this item in the draft: " + ", ".join(w)
            if part == "hero":
                assert v["tag"] in ("act", "watch", "skip", "new") and v["title"] and v["text"] and v["href"]; v.setdefault("status", ""); assert len(v["title"].split()) <= 16
            if part == "highlights": assert len(v) == 3 and all(x["icon"] in ("store", "clock", "eye") and x["big"] and x["text"] and x["href"] for x in v)
            if part == "bottle": assert v["name"] and v["facts"] and all(len(x) == 2 for x in v["facts"]) and len(v["link"]) == 2; v.setdefault("sub", ""); v.setdefault("text", "")
            if part == "soon":
                assert 1 <= len(v) <= 6 and all(len(x) == 4 and re.fullmatch(MON + r" \d{1,2}", x[0]) for x in v)
            if part == "feature": assert v["title"] and v["text"] and len(v["link"]) == 2
        except Exception as x:
            bad[part] = f"wrong shape ({type(x).__name__})"
    return bad

# ------------------------------------------------------------------ email
def email(d, g, pdf_name):
    m = d.main; C = {"act": "#33691e", "watch": "#1f5f94", "skip": "#6a5f57", "new": "#87600a", "unc": "#a33a17"}
    SER, SAN = "Georgia,'Times New Roman',serif", "Arial,Helvetica,sans-serif"
    ab = lambda h: SITE + ("/" if h.startswith("#") else "") + h if h.startswith(("#", "/")) else h
    tag = lambda k: f'<span style="display:inline-block;background:{C[k]};color:#ffffff;font:bold 12px {SAN};padding:4px 7px;border-radius:3px">{TAGS[k]}</span> '
    P = f'margin:0 0 12px;font:16px/1.55 {SAN};color:#211A16'
    def rich(el):                                  # keep links and bold, drop everything else
        o = ""
        for x in el.children:
            if isinstance(x, NavigableString): o += html.escape(str(x), quote=False)
            elif x.name == "a": o += f'<a href="{E(ab(x.get("href", "")))}" style="color:#8a431b">{html.escape(x.get_text(), quote=False)}</a>'
            elif x.name in ("b", "strong"): o += f"<b>{rich(x)}</b>"
            else: o += rich(x)
        return o
    H = lambda t: f'<h2 style="margin:0 0 14px;padding:0 0 8px;border-bottom:2px solid #A65A2A;font:normal 27px/1.2 {SER};color:#211A16">{E(t)}</h2>'
    btn = lambda t, u: f'<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr><td bgcolor="#d98a35" style="border-radius:5px"><a href="{E(u)}" style="display:inline-block;padding:13px 22px;font:bold 16px {SAN};color:#211A16;text-decoration:none">{E(t)}</a></td></tr></table>'
    row = lambda x, bg="#fffaf1", pad="26px 24px": f'<tr><td bgcolor="{bg}" style="background:{bg};padding:{pad}">{x}</td></tr>'
    link = lambda t, u: f'<p style="margin:12px 0 0;font:bold 15px {SAN}"><a href="{E(u)}" style="color:#8a431b">{E(t)}</a></p>'
    out, txt = [], [f"BOURBON REPORT\n{d.date}\n"]
    gr = m.select_one(".greet"); gb = gr.find("b") if gr else None
    gt = norm(gr.get_text().replace(gb.get_text(), "") if gb else gr.get_text()) if gr else ""
    out.append(row(f'<a href="{SITE}/"><img src="{SITE}/assets/v4/logo-email.png" width="320" alt="Bourbon Report. Your Daily Pour of Bourbon News." style="display:block;margin:0 auto;width:320px;max-width:100%;height:auto;border:0"></a><p style="margin:12px 0 0;text-align:center;font:17px {SER};color:#F7F0E5">{E(d.date)}</p>', "#211A16", "20px 24px 16px"))
    if gt: out.append(row(f'<p style="margin:0;font:italic 17px/1.5 {SER};color:#38251B">{E(gt)}<br><span style="font-style:normal">Cheers, Kerri &amp; Wayne</span></p>', "#efe1cb", "18px 24px")); txt.append(gt + "\nCheers, Kerri & Wayne\n")
    h = g["hero"]; u = SITE + "/" + h["href"]
    out.append(f'<tr><td bgcolor="#120b07"><a href="{E(u)}"><img src="{SITE}/assets/v4/hero-email.jpg" width="600" alt="" style="display:block;width:100%;height:auto;border:0"></a></td></tr>')
    out.append(row(f'<p style="margin:0 0 10px;font:17px {SER};color:#f0b06a">Today\'s top pour</p><h1 style="margin:0 0 12px;font:normal 31px/1.12 {SER};color:#F7F0E5">{E(h["title"])}</h1><p style="margin:0 0 14px;font:16px/1.55 {SAN};color:#F7F0E5">{E(h["text"])}</p><p style="margin:0 0 18px;font:bold 14px {SAN};color:#F7F0E5">{tag(h["tag"])}{tag("unc") if h.get("unconfirmed") else ""}{E(h["status"])}</p>{btn("Read more", u)}', "#120b07"))
    out.append(row('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">' + "".join(f'<tr><td style="padding:9px 14px 9px 0;font:23px/1.1 {SER};color:#f3bf82;white-space:nowrap;vertical-align:top">{E(x["big"])}</td><td style="padding:10px 0;font:15px/1.4 {SAN};color:#F7F0E5">{E(x["text"])}</td></tr>' for x in g["highlights"]) + "</table>", "#38251B", "12px 24px"))
    txt += [f"TODAY'S TOP POUR\n{h['title']}\n{h['text']}\n{u}\n"] + [f"* {x['big']}: {x['text']}" for x in g["highlights"]] + [""]
    b = m.find(id="brief"); lead = b.select_one(".read p") if b else None; rows = b.select(".aws > div") if b else []
    x = H("Today in brief") + (f'<p style="{P}">{rich(lead)}</p>' if lead else "")
    for r in rows:
        ks = [c for t in r.select(":scope > .tag") for c in t["class"] if c in C] or ["watch"]; s2 = r.find_all("span", recursive=False)[-1]
        x += f'<p style="{P};border-top:1px solid #dccdb8;padding-top:12px">{"".join(tag(k) for k in ks)}<br><span style="display:block;padding-top:7px">{rich(s2)}</span></p>'; 
    out.append(row(x)); txt += ["TODAY IN BRIEF", norm(lead.get_text(" ")) if lead else ""] + [f"[{' '.join(norm(t.get_text()) for t in r.select(':scope > .tag'))}] {norm(r.find_all('span', recursive=False)[-1].get_text(' '))}" for r in rows] + [""]
    dr = m.find(id="drops"); x = H("Where to look today"); t2 = ["WHERE TO LOOK TODAY"]
    if dr and dr.select_one(".read p"):
        x += f'<p style="{P}">{rich(dr.select_one(".read p"))}</p>'; t2.append(norm(dr.select_one(".read p").get_text(" ")))
        cells = "".join(f'<tr><td style="padding:7px 0;border-top:1px solid #dccdb8;font:16px {SAN};color:#211A16">{E(norm(c.select_one(".title").get_text()))}</td><td align="right" style="padding:7px 0;border-top:1px solid #dccdb8;font:bold 16px {SAN};color:#211A16">{E(norm(c.select_one(".sub").get_text()))}</td></tr>' for c in dr.select("details.card"))
        x += f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{cells}</table>'
    st = m.select("#look > .regions .stop") or m.select("#look .stop")
    if st:
        x += f'<h3 style="margin:20px 0 8px;font:normal 21px {SER};color:#211A16">Latest bottle sightings</h3>'
        for s in st[:6]:
            who, bot = norm(s.select_one(".stop-h b").get_text()), ", ".join(norm(c.get_text()) for c in s.select(".chip")); w = norm(s.select_one("time").get_text()) if s.select_one("time") else ""
            x += f'<p style="margin:0 0 10px;font:15px/1.45 {SAN};color:#211A16"><b>{E(who)}</b><br>{E(bot)}<br><span style="color:#64544a">{E(w)}</span></p>'; t2.append(f"- {who}: {bot} ({w})")
        if len(st) > 6: x += f'<p style="margin:0;font:15px {SAN};color:#64544a">And {len(st) - 6} more on the site.</p>'
    x += f'<p style="margin:12px 0;font:14px/1.45 {SAN};color:#64544a">Community-reported. Not a guarantee of what is on the shelf.</p>' + btn("See stores and the map", SITE + "/#look")
    out.append(row(x, "#F7F0E5")); txt += t2 + [SITE + "/#look", ""]
    x = H("Headlines"); txt.append("HEADLINES")
    for a in m.select("#headlines .hl"):
        ks = [k for t in a.select(":scope > div .tag") for k in t["class"] if k in C]; rp = a.select_one(".read p"); fl = a.select_one(".flip")
        x += f'<div style="margin:0 0 24px"><p style="margin:0 0 8px">{"".join(tag(k) for k in ks)}</p><h3 style="margin:0 0 8px;font:normal 21px/1.25 {SER}"><a href="{SITE}/#{a.get("id", "headlines")}" style="color:#211A16;text-decoration:none">{E(norm(a.select_one(".hl-title").get_text()))}</a></h3>'
        if a.select_one(".hl-sum"): x += f'<p style="{P};font-weight:bold">{rich(a.select_one(".hl-sum"))}</p>'
        if rp: x += f'<p style="{P}">{rich(rp)}</p>'
        if fl: x += f'<p style="{P}">{rich(fl)}</p>'
        if a.select_one(".src"): x += f'<p style="margin:0;font:14px/1.6 {SAN};color:#64544a">Source: {' &nbsp;·&nbsp; '.join(rich(BeautifulSoup('<i>' + str(q) + '</i>', 'html.parser').i) for q in a.select('.src a'))}</p>'
        x += "</div>"; txt += [f"[{' '.join(TAGS[k] for k in ks)}] {norm(a.select_one('.hl-title').get_text())}", norm(a.select_one(".hl-sum").get_text(" ")) if a.select_one(".hl-sum") else "", norm(rp.get_text(" ")) if rp else "", ""]
    out.append(row(x))
    x = H("Coming soon") + '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">'
    for q in g["soon"]: x += f'<tr><td width="64" style="padding:10px 14px 10px 0;border-top:1px solid #dccdb8;font:19px {SER};color:#8a431b;white-space:nowrap;vertical-align:top">{E(q[0])}</td><td style="padding:10px 0;border-top:1px solid #dccdb8;font:16px/1.45 {SAN};color:#211A16"><b>{E(q[1])}</b><br><span style="color:#64544a;font-size:15px">{E(q[2])}</span></td></tr>'
    out.append(row(x + "</table>" + link("Full calendar and raffles", SITE + "/#week"), "#efe1cb")); txt += ["COMING SOON"] + [f"{q[0]}: {q[1]}. {q[2]}" for q in g["soon"]] + [""]
    for s in m.find_all("section", recursive=False):          # the Wednesday feature and anything else Grok adds
        if s.get("id") in ("brief", "look", "week", "releases", "headlines", "briefly", "dram", "ledger") : continue
        h2, p = s.find("h2"), s.find("p")
        if h2 and p: out.append(row(H(norm(h2.get_text())) + f'<p style="{P}">{rich(p)}</p>' + link("Read the full story", f"{SITE}/#{s.get('id', '')}"))); txt += [norm(h2.get_text()).upper(), norm(p.get_text(" ")), f"{SITE}/#{s.get('id', '')}", ""]
    dm = m.select_one("#dram .read p")
    if dm: out.append(row(H("The Daily Dram") + f'<p style="{P}">{rich(dm)}</p>' + link("Today's bourbon videos", SITE + "/#dram"))); txt += ["THE DAILY DRAM", norm(dm.get_text(" ")), SITE + "/#dram", ""]
    out.append(row(f'<p style="margin:0 0 8px;font:23px {SER};color:#F7F0E5">The Reader\'s Pour</p><p style="margin:0 0 12px;font:16px/1.5 {SAN};color:#F7F0E5">{E(g["question"])}</p><p style="margin:0;font:15px/1.5 {SAN};color:#F7F0E5">Tell us at <a href="mailto:webmaster@fairclouds.com" style="color:#f3bf82">webmaster@fairclouds.com</a></p>', "#38251B"))
    fl = f"color:#f3bf82"
    out.append(row(f'<p style="margin:0 0 10px;font:14px/1.6 {SAN};color:#dccbb6">These reports are hand-crafted every day by Wayne with the help of Grok Bot.</p><p style="margin:0;font:14px/1.9 {SAN};color:#dccbb6"><a href="{SITE}/" style="{fl}">Full report</a> &nbsp;·&nbsp; <a href="{SITE}/reports/{pdf_name}" style="{fl}">PDF</a> &nbsp;·&nbsp; <a href="{SITE}/archive/" style="{fl}">Past reports</a> &nbsp;·&nbsp; <a href="{SITE}/subscribe/" style="{fl}">Subscribe</a> &nbsp;·&nbsp; <a href="{{{{UNSUBSCRIBE_URL}}}}" style="{fl}">Unsubscribe</a></p>', "#211A16"))
    txt += ["THE READER'S POUR", g["question"], "webmaster@fairclouds.com", "", f"Full report: {SITE}/", f"PDF: {SITE}/reports/{pdf_name}", f"Past reports: {SITE}/archive/", "Unsubscribe: {{UNSUBSCRIBE_URL}}"]
    pre = E(short(h["text"], 22))
    page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light only"><meta name="supported-color-schemes" content="light only"><title>Bourbon Report · {E(d.date)}</title></head>
<body style="margin:0;padding:0;background:#e6d8c2"><div style="display:none;max-height:0;overflow:hidden">{pre}</div><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#e6d8c2"><tr><td align="center" style="padding:0"><table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px">
{chr(10).join(out)}
</table></td></tr></table></body></html>'''
    return page, "\n".join(txt)

# ------------------------------------------------------------------ PDF
PRINT_CSS = """@page{size:Letter;margin:.5in .55in}html{color-scheme:light!important}body{background:#fff!important;font-size:11pt;line-height:1.45;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.w{max-width:none;padding-inline:0}.mast .w,.hero .w,.kw .w,footer .w{padding-inline:24px}.mast .w{grid-template-columns:1fr auto 1fr!important;padding-block:14px!important}.mast h1 img{width:270px!important}.mast .oh{display:block!important}.mast .d{order:0!important;text-align:left!important}
.hero{break-inside:avoid}.hero .w{min-height:0!important;grid-template-columns:1fr 230px!important;padding-block:24px!important;gap:24px}.hero .t{grid-column:1!important}.hero img,.hero::after,.hero .btn{display:none!important}.hero h2{font-size:27pt}.hi{grid-template-columns:1fr!important}.hi a{padding:10px 12px}.hi b{font-size:17pt}
.cols{display:block!important;padding-block:20px}.side{display:block!important;columns:2;column-gap:20px;margin-top:24px}.side>section{break-inside:avoid;margin-bottom:18px!important}.side #dram{column-span:all;break-inside:auto}.side .card .sub{width:auto}
.nav,.pv,.find,.btn,.key .y,.showm{display:none!important}.key span:last-child{display:none}.look{display:block!important}.map{width:250px;margin:0 auto 14px}.key{justify-content:center}.look>div+div{columns:2;column-gap:14px}.look .card,.map{break-inside:avoid}details>summary::after{display:none!important}.card,.reg,.lot,.fold{background:#fff!important;break-inside:auto}.card>summary,.reg>summary,.lot>summary{min-height:0!important;padding:8px 12px!important;break-after:avoid}
.band{background:#f7efe2!important;padding:20px 18px!important}.sec{padding-block:20px!important}.wk{display:block!important}.lots{display:block!important}.lots .lot{margin-bottom:10px}.lot .in p{margin-bottom:5px;font-size:9.5pt}.hls{display:block!important}.hl{margin-bottom:18px}.hl details>summary{display:none!important}.grid{grid-template-columns:1fr 1fr!important;gap:12px}.rel,.stop,.lrow,.days li{break-inside:avoid}.bf{columns:1}.grp>summary{min-height:0;padding:10px 0 4px}h2,h3{break-after:avoid}h2.h{font-size:22pt}.kw{break-inside:avoid;padding-block:26px!important}.fold#lotteries>summary{background:#38251B!important;padding:10px 14px!important}.legend .tag,.tag{font-size:8.5pt}.note,.legend,.by,.s,.src,.lbl,.sub,.maker,.rel-foot{font-size:9pt}
.more>summary{background:none!important;border:0!important;padding:8px 0!important}footer{break-inside:avoid;padding-block:16px!important}footer p{margin:0 0 4px}"""
def print_page(page):
    s = BeautifulSoup(page, "html.parser")
    for x in s.find_all("script"): x.extract()
    for x in s.select(".nav,.pv,.find"): x.extract()
    for x in s.find_all("details"): x["open"] = ""
    for x in s.select("[src^='/'],[href^='/']"):
        for k in ("src", "href"):
            if str(x.get(k, "")).startswith("/assets/"): x[k] = (HERE.parents[1] / x[k].lstrip("/")).as_uri()
            elif str(x.get(k, "")).startswith("/") and not str(x[k]).startswith("//"): x[k] = SITE + x[k]
    s.html["data-theme"] = "light"; st = s.new_tag("style"); st.string = PRINT_CSS; s.head.append(st)
    return str(s)
def make_pdf(src, dst):
    cands = [os.environ.get("CHROME", "")] + [shutil.which(x) or "" for x in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")] + sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium*/chrome-linux*/*chrome*")) + glob.glob("/opt/pw-browsers/chromium*/chrome-linux*/*chrome*"))
    for c in cands:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            for hl in ("--headless=new", "--headless"):
                try:
                    dst.unlink(missing_ok=True)
                    subprocess.run([c, hl, "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=15000", "--allow-file-access-from-files", f"--print-to-pdf={dst}", src.as_uri()], capture_output=True, timeout=120)
                    if dst.exists() and dst.stat().st_size > 60000 and dst.read_bytes()[:5] == b"%PDF-": return True
                except Exception as x: say("WARN", f"PDF with {c}: {x}")
    return False

# ------------------------------------------------------------------ main
def main():
    args, reject = sys.argv[1:], set()
    if "--reject" in args:
        i = args.index("--reject"); reject = {x.strip().lower().lstrip("#") for x in args[i + 1].split(",") if x.strip()}; args = args[:i] + args[i + 2:]
    if len(args) != 1: print(__doc__); return 1
    saved = (OUT / "claude_reply.json").read_text(encoding="utf-8") if reject and (OUT / "claude_reply.json").exists() else None
    if reject and not saved: say("FAIL", "nothing to reject yet; run without --reject first"); return 1
    shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir()
    d = Draft(args[0]); say("OK", f"draft read: {d.date}, {len(d.nodes)} lines of text" + (f"; removed {d.cleaned} printed web addresses that are already links" if d.cleaned else "") + (f"; set 'No news today' on {d.ledger_notes} rumors" if d.ledger_notes else ""))
    gone = [i for i in ("brief", "look", "week", "releases", "headlines", "briefly", "ledger") if not d.main.find(id=i)]
    if len(gone) > 2: say("FAIL", "this is not a v3 draft; sections missing: " + ", ".join(gone) + ". Build the draft from redesign/report-template-v3.html"); return 1
    try:
        from zoneinfo import ZoneInfo
        now = datetime.datetime.now(ZoneInfo("America/New_York")).date()
        if d.day != now: say("WARN", f"the draft is dated {d.day}, but today is {now}")
    except Exception: pass
    auto = auto_items(d); g, edited, flags = dict(auto), False, []
    try:
        system = (HERE / "editor_prompt.txt").read_text(encoding="utf-8")
        user = f"Today is {d.date}.\nAnchors you may link to: " + " ".join("#" + i for i in d.ids) + " #sightings\n\nDRAFT\n" + d.listing()
        reply = saved or call_claude(system, user); r = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
        ne, nt = r.get("edits") or [], r.get("tags") or []
        jobs = [(d.edit, x) for x in ne[:MAX_EDITS]] + [(d.retag, x) for x in nt[:MAX_TAGS]]
        for x in ne[MAX_EDITS:] + nt[MAX_TAGS:]:
            d.dropped.append({"find": str(x.get("find") or x.get("where")), "replace": str(x.get("replace") or x.get("set")), "reason": "over the limit of edits for one day"})
        if len(ne) > MAX_EDITS or len(nt) > MAX_TAGS: say("WARN", f"Claude proposed {len(ne)} edits and {len(nt)} tag changes; the limits are {MAX_EDITS} and {MAX_TAGS}. The rest are listed as refused")
        for i, (fn, x) in enumerate(jobs, 1):
            if str(i) in reject: d.dropped.append({"find": str(x.get("find") or x.get("where")), "replace": str(x.get("replace") or x.get("set")), "reason": "vetoed by Grok"}); continue
            k = len(d.edits); fn(x)
            if len(d.edits) > k: d.edits[-1]["n"] = i
        d.text = norm(d.main.get_text(" ")); edited = True
        say("OK", f"{len(d.edits)} edits made, {len(d.dropped)} refused by the checks")
        for x in d.dropped: say("NOTE", f"edit refused ({x['reason']}): {x['find'][:80]} -> {x['replace'][:80]}")
        bad = check_items(r, d); bad.update({k: "vetoed by Grok" for k in reject if k in ("hero", "highlights", "bottle", "soon", "feature", "question")})
        if bad and not saved and not os.environ.get("BR_FAKE_REPLY"):
            say("NOTE", f"front-page items sent back to Claude: {bad}")
            try:
                r2t = call_claude(system, user + "\n\nYour last reply:\n" + json.dumps({k: r.get(k) for k in ("hero", "highlights", "bottle", "soon", "feature", "question")}, ensure_ascii=False) + "\n\nThe checks refused these parts: " + json.dumps(bad) + "\nReturn the full JSON again with those parts fixed and with empty edits and tags.")
                r2 = json.loads(r2t[r2t.index("{"):r2t.rindex("}") + 1])
                for k in bad: r[k] = r2.get(k)
                bad = check_items(r, d)
            except Exception as x: say("WARN", f"second try failed: {x}")
        auto = auto_items(d)
        for k in ("hero", "highlights", "bottle", "soon", "feature", "question"):
            if k in bad: g[k] = auto.get(k); say("WARN", f"{k}: used the automatic version ({bad[k]})")
            else: g[k] = r.get(k)
        (OUT / "claude_reply.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        flags = [norm(x) for x in (r.get("flags") or []) if not banned(str(x))][:5]
    except Exception as x:
        say("WARN", f"Claude's edit was not available: {x}")
        if d.edits: edited = True
    g["hero"].setdefault("unconfirmed", auto["hero"]["unconfirmed"]); g["hero"]["kicker"] = "Today's top pour"
    pdf_name = f"Bourbon-Report-{d.day}.pdf"; g.update(date=d.date, pdf=pdf_name)
    (OUT / "edited.html").write_text(str(d.soup), encoding="utf-8"); (OUT / "edition.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")
    p = subprocess.run([sys.executable, str(HERE / "build.py"), str(OUT / "edited.html"), str(OUT / "edition.json"), str(OUT / "index.html"), "--live"], capture_output=True, text=True)
    for ln in p.stdout.splitlines():
        if ln.startswith(("PROBLEM", "NOTE")): say("WARN", ln)
    if p.returncode or not (OUT / "index.html").exists(): say("FAIL", "the page did not build: " + p.stderr[-600:]); return 1
    page = (OUT / "index.html").read_text(encoding="utf-8")
    for need in ('id="headlines"', "data-goatcounter", "<footer>", d.date, "/assets/v4/logo.webp", "</html>"):
        if need not in page: say("FAIL", "the page is missing " + need); return 1
    if len(page) < 40000: say("FAIL", "the page is too small"); return 1
    say("OK", f"web page built ({len(page):,} characters)")
    left = [norm(x.select_one("b").get_text())[:70] for x in d.main.select("#ledger .lrow") if x.select_one(".tag.open") and not x.select_one(".tag.new") and (f := re.search(r"First printed (\S+)", x.get_text(" "))) and f[1] != str(d.day) and "No news today" not in x.get_text(" ")]
    say("OK", f"rumor ledger: {len(left)} open rumors show news today" + (": " + " | ".join(left) if left else ""))
    em, tx = email(d, g, pdf_name); (OUT / "email.html").write_text(em, encoding="utf-8"); (OUT / "email.txt").write_text(tx, encoding="utf-8")
    say("OK" if len(em.encode()) < 100000 else "WARN", f"email built ({len(em.encode()) // 1024} KB; Gmail cuts off over 102 KB)")
    pr = OUT / "print.html"; pr.write_text(print_page(page), encoding="utf-8"); pdf = make_pdf(pr, OUT / "report.pdf")
    say("OK" if pdf else "WARN", "PDF built" if pdf else "PDF not built here. Make it from redesign/v4/out/print.html the way you make PDFs now (Letter, print backgrounds on)")
    li = "".join(f'<li><b>Was:</b> {E(x["was"])}<br><b>Now:</b> {E(x["now"])}<br><b>Why:</b> {E(x["why"])}</li>' for x in d.edits)
    no = "".join(f'<li>{E(x["find"][:160])} &rarr; {E(x["replace"][:160])} <b>({E(x["reason"])})</b></li>' for x in d.dropped)
    warn = "".join(f"<li>{E(t)}</li>" for l, t in LOG if l in ("WARN", "FAIL"))
    card = ('<details class="card" open id="claude-final-edit"><summary><div class="title">What Claude changed</div><div class="sub">Final edit before publishing</div></summary><div class="body">'
            f'<div class="kv"><b>Claude\'s edit</b><span>{"Done" if edited else "Not available today; new format published without it"}</span></div><div class="kv"><b>Changes</b><span>{len(d.edits)}</span></div>'
            + (f"<ul>{li}</ul>" if li else "") + (f'<div class="kv"><b>Questions for Wayne</b><span>{len(flags)}</span></div><ul>' + "".join(f"<li>{E(x)}</li>" for x in flags) + "</ul>" if flags else "")
            + (f'<div class="kv"><b>Edits the checks refused</b><span>{len(d.dropped)}</span></div><ul>{no}</ul>' if no else "") + (f'<div class="kv"><b>Warnings</b><span>See below</span></div><ul>{warn}</ul>' if warn else "") + "</div></details>\n")
    (OUT / "admin_edit_card.html").write_text(card, encoding="utf-8")
    code = 0 if edited else 2
    chk = [f"Claude's changes on {d.date}. Check each one against your facts.", ""] + [f"{x['n']}. WAS: {x['was']}\n   NOW: {x['now']}\n   WHY: {x['why']}" for x in d.edits] + ["", "FRONT PAGE (veto by name: hero, highlights, bottle, soon, feature)"] + [f"{k}: {json.dumps(g.get(k), ensure_ascii=False)}" for k in ("hero", "highlights", "bottle", "soon", "feature")]
    (OUT / "check_these.txt").write_text("\n".join(chk), encoding="utf-8")
    (OUT / "result.json").write_text(json.dumps({"exit": code, "date": str(d.day), "edits": len(d.edits), "refused": len(d.dropped), "pdf": pdf, "log": LOG}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"FINISH: {'edited by Claude' if edited else 'NOT edited, new format only'}, {len(d.edits)} changes, PDF {'made' if pdf else 'NOT made'}, exit {code}")
    return code
if __name__ == "__main__":
    try: sys.exit(main())
    except SystemExit: raise
    except Exception: traceback.print_exc(); print("FINISH: failed, exit 1. Do not publish."); sys.exit(1)
