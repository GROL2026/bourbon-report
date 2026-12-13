#!/usr/bin/env python3
"""Todays Drops: build the drop-day section for the daily Bourbon Report.

  python3 drops.py fetch  [--day saturday]  drops.json
  python3 drops.py render drops.json analysis.txt  drops_section.html
  python3 drops.py inject index.html drops_section.html  out.html

fetch  : downloads bottlehuntohio.com/delivery-days, reads the store records
         embedded in the page, keeps stores whose drop_day is the given weekday
         (default: today, US Eastern), dedupes, assigns regions, writes stats.
render : writes the <section id="drops"> using only classes already in the
         report template (no new CSS). analysis.txt = the 3-sentence analysis.
inject : adds the nav link and the section just before Ohio sightings.
"""
import sys, re, json, html, datetime, collections, urllib.request
from zoneinfo import ZoneInfo

URL = "https://bottlehuntohio.com/delivery-days"
SRC = "https://www.bottlehuntohio.com/delivery-days"

# Hard region rules from the spec. A city in exactly one list uses that list.
LISTS = {
 "Northeast": "Youngstown, Lyndhurst, Beachwood, Stow, Rocky River, Chardon, Willoughby, South Euclid, Alliance, Ashtabula, Brooklyn, Canfield, Canton, Painesville, Brunswick, Chesterland, Middleburg Heights, Amherst, Louisville, Middlefield, Mentor-on-the-Lake, Richfield, Niles, Rootstown, North Canton, Parma, North Olmsted, Pickerington, North Ridgeville, Geneva, Garfield Heights, Lancaster, Gahanna, Madison, Hudson, Norton, Cuyahoga Falls, Mentor, Berea, Concord, Cleveland Heights, Port Clinton",
 "Central": "Columbus, Delaware, Hilliard, Dublin, Canal Winchester, Whitehall, Galloway, Marysville, Fostoria, Logan, Fremont, Urbana, Reynoldsburg, Newark, Sidney, Gahanna, Zanesville, Cambridge",
 "Southwest": "Blue Ash, Lebanon, London, Washington Court House, Fairfield, Cincinnati, Englewood, Hebron, Monroe, Holland, Pataskala, Pickerington, Piqua, Norwood, Portsmouth, Crestline, Springfield",
 "Northwest & Other": "Minster, Oregon, Swanton, Toledo, Bowling Green, Athens, Belpre, Amelia, Dayton",
}
ORDER = list(LISTS)
CITY = collections.defaultdict(set)
for reg, cities in LISTS.items():
    for c in cities.split(", "):
        CITY[c.lower()].add(reg)
# Cities in no list (or in two lists) fall back to the site's own region.
SITE = {"Northeast Ohio": "Northeast", "Central Ohio": "Central", "West Central Ohio": "Central",
        "Southwest Ohio": "Southwest", "Northwest Ohio": "Northwest & Other",
        "Southeast Ohio": "Northwest & Other"}


def esc(s):
    return html.escape(s, quote=False)


def stores_label(n):
    return f"{n} store" if n == 1 else f"{n} stores"


def norm_time(t):
    m = re.search(r"(\d{1,2}):?(\d{2})?\s*([ap]m)", t or "", re.I)
    return f"~{int(m.group(1))}:{m.group(2) or '00'} {m.group(3).upper()}" if m else None


def fetch(day, out):
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=45).read().decode("utf-8", "replace").replace('\\"', '"')
    dec, stores = json.JSONDecoder(), {}
    for m in re.finditer(r'\{"id":"[0-9a-f-]{36}","agency_number"', raw):
        try:
            o, _ = dec.raw_decode(raw, m.start())
        except ValueError:
            continue
        stores[o["id"]] = o
    day = (day or datetime.datetime.now(ZoneInfo("America/New_York")).strftime("%A")).capitalize()
    seen = {}
    for o in stores.values():
        if (o.get("drop_day") or "").lower() != day.lower():
            continue
        key = (o["name"].lower(), (o.get("city") or "").lower())
        t = norm_time(o.get("drop_time"))
        if key in seen:
            seen[key]["time"] = seen[key]["time"] or t
            continue
        regs = CITY.get((o.get("city") or "").lower(), set())
        reg = next(iter(regs)) if len(regs) == 1 else SITE.get(o.get("region"), "Northwest & Other")
        seen[key] = {"store": o["name"], "city": o.get("city") or "", "time": t, "region": reg}
    items = sorted(seen.values(), key=lambda v: (v["city"].lower(), v["store"].lower()))
    brands = collections.Counter(v["store"] for v in items)
    stats = {
        "day": day, "total_records": len(stores), "unique_stores": len(items),
        "by_region": {r: sum(v["region"] == r for v in items) for r in ORDER},
        "top_brands": brands.most_common(5),
        "timed": [f'{v["store"]} - {v["city"]} ({v["time"]})' for v in items if v["time"]],
    }
    if len(stores) < 300 or not items:  # guard: page layout changed or fetch failed
        sys.exit("fetch looks wrong: %d records, %d %s stores" % (len(stores), len(items), day))
    json.dump({"stats": stats, "items": items}, open(out, "w"), indent=1)
    print(json.dumps(stats, indent=1))


def render(data_path, analysis_path, out):
    d = json.load(open(data_path))
    s, items = d["stats"], d["items"]
    analysis = " ".join(open(analysis_path, encoding="utf-8").read().split())
    cards = []
    for reg in ORDER:
        rows = [v for v in items if v["region"] == reg]
        lis = "\n".join(
            f'        <li>{esc(v["store"])} — {esc(v["city"])}' + (f' ({v["time"]})' if v["time"] else "") + "</li>"
            for v in rows)
        cards.append(f'''    <details class="card">
      <summary><div class="title">{esc(reg)}</div><div class="sub">{stores_label(len(rows))}</div></summary>
      <div class="body"><ul>
{lis}
      </ul></div>
    </details>''')
    stamp = datetime.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
    sec = f'''<!-- drops-date: {stamp} -->
<section id="drops">
  <div class="sec-head"><h2>Todays Drops</h2><span>{s["day"]} · {stores_label(s["unique_stores"])} · community-reported</span></div>
  <div class="read"><p>{esc(analysis)}</p></div>
  <p class="note">This list is derived from community-reported data on Bottle Hunt Ohio’s Delivery Days page: <a href="{SRC}">{SRC}</a>.</p>
  <div class="list two">
{chr(10).join(cards)}
  </div>
  <p class="note">This is community-reported data from Bottle Hunt Ohio and is not a complete or official list. Confirm with individual stores or the OHLQ app for the most current information.</p>
</section>
'''
    open(out, "w", encoding="utf-8").write(sec)


def inject(index, section, out):
    h = open(index, encoding="utf-8").read()
    h = re.sub(r'(<!-- drops-date: [0-9-]+ -->\n)?<section id="drops">.*?</section>\n*', "", h, flags=re.S)  # replace older copy
    h = h.replace('<a href="#drops">Drops</a>\n      ', "")
    h = h.replace('<a href="#sightings">', '<a href="#drops">Drops</a>\n      <a href="#sightings">', 1)
    h = h.replace('<section id="sightings"', open(section, encoding="utf-8").read() + '\n<section id="sightings"', 1)
    assert h.count('id="drops"') == 1 and 'href="#drops"' in h
    open(out, "w", encoding="utf-8").write(h)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["fetch"]:
        day = a[a.index("--day") + 1] if "--day" in a else None
        fetch(day, a[-1])
    elif a[:1] == ["render"]:
        render(a[1], a[2], a[3])
    elif a[:1] == ["inject"]:
        inject(a[1], a[2], a[3])
    else:
        print(__doc__)
