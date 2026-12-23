#!/usr/bin/env python3
"""Build the GoatCounter visitor-stats card for the existing admin page.

Reads GOATCOUNTER_API_TOKEN from the environment (never printed or written).
Writes an HTML fragment in the admin page's own card style, then exits 0
even if the API fails.

  python3 redesign/goatcounter_card.py
  python3 redesign/goatcounter_card.py --out redesign/admin_goatcounter.html
  python3 redesign/goatcounter_card.py --insert /workspace/bourbon-site/admin.html
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

API_BASE = "https://bourbonfairclouds.goatcounter.com"
ET = ZoneInfo("America/New_York")
SIZE_LABELS = {
    "phone": "Phone",
    "tablet": "Tablet",
    "desktop": "Desktop",
    "desktophd": "Desktop HD",
    "unknown": "Unknown",
}
# Seconds between API calls (limit is 4 requests/second).
PAUSE = 0.3


def rfc3339_z(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def fmt_when(dt: datetime) -> str:
    # e.g. Mon Dec 7, 2026, 9:16 AM ET
    s = dt.strftime("%a %b %-d, %Y, %-I:%M %p ET")
    return s


def fmt_day(d: datetime) -> str:
    return d.strftime("%a %b %-d")


def visitors_label(n: int) -> str:
    return f"{n} visitor" if n == 1 else f"{n} visitors"


class ApiError(Exception):
    def __init__(self, status, detail=""):
        self.status = status
        self.detail = detail
        super().__init__(str(status))


def log_fail(path, params, err):
    """One line to stderr (never onto the page, never the token) saying which call failed and why."""
    q = ""
    if params:
        q = "?start=%s&end=%s" % (params.get("start", ""), params.get("end", ""))
    print("GOATCOUNTER FAIL %s%s -> HTTP %s %s" % (path, q, err.status, err.detail), file=sys.stderr)


def api_get(token: str, path: str, params: dict | None = None):
    url = API_BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "bourbon-report-admin/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8", "replace")
            return resp.status, json.loads(body)
    except urllib.error.HTTPError as e:
        # Keep only GoatCounter's short error text for the log line; headers are never kept.
        try:
            detail = e.read().decode("utf-8", "replace").strip().replace("\n", " ")[:200]
        except Exception:
            detail = ""
        raise ApiError(e.code, detail) from None
    except Exception:
        raise ApiError("network error") from None


def period_bounds(now: datetime):
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1) - timedelta(seconds=1)
    return {
        "today": (today_start, today_end),
        "d7": (today_start - timedelta(days=6), today_end),
        "d30": (today_start - timedelta(days=29), today_end),
    }


def range_params(start: datetime, end: datetime, extra: dict | None = None) -> dict:
    p = {"start": rfc3339_z(start), "end": rfc3339_z(end)}
    if extra:
        p.update(extra)
    return p


def fetch_all(token: str, now: datetime):
    """Return (data, failed_status). failed_status is set only if totals cannot be loaded."""
    bounds = period_bounds(now)
    data = {"totals": {}, "daily": [], "hits": [], "sections": {}, "regions": [], "failures": {}}

    def call(path, params):
        time.sleep(PAUSE)
        return api_get(token, path, params)

    # Totals for today / 7 / 30. Each is tried on its own so one bad call cannot hide the others.
    first_status = None
    for key in ("today", "d7", "d30"):
        start, end = bounds[key]
        params = range_params(start, end)
        try:
            try:
                status, body = call("/api/v0/stats/total", params)
            except ApiError as err:
                # GoatCounter seems to answer 404 to the key's first request of the day, then works. Ask once more.
                if key != "today" or err.status != 404:
                    raise
                log_fail("/api/v0/stats/total (trying once more)", params, err)
                time.sleep(1)
                status, body = call("/api/v0/stats/total", params)
        except ApiError as err:
            log_fail("/api/v0/stats/total", params, err)
            data["failures"]["total-" + key] = err.status
            first_status = first_status or err.status
            continue
        data["totals"][key] = int(body.get("total") or 0)
        if key == "d7":
            days = []
            for row in body.get("stats") or []:
                day = row.get("day") or ""
                days.append((day, int(row.get("daily") or 0)))
            data["daily"] = days
    if not data["totals"]:
        return None, first_status

    start7, end7 = bounds["d7"]

    def optional(name, path, params, picker):
        try:
            status, body = call(path, params)
            data["sections"][name] = picker(body)
        except ApiError as e:
            log_fail(path, params, e)
            data["failures"][name] = e.status

    optional(
        "hits",
        "/api/v0/stats/hits",
        range_params(start7, end7, {"limit": "10"}),
        lambda b: b.get("hits") or [],
    )
    for page in ("toprefs", "browsers", "systems", "sizes", "locations", "languages", "campaigns"):
        optional(
            page,
            f"/api/v0/stats/{page}",
            range_params(start7, end7, {"limit": "10"}),
            lambda b: b.get("stats") or [],
        )

    # Region breakdown for top countries (up to 5), ~10 rows overall.
    countries = data["sections"].get("locations") or []
    regions = []
    for country in countries[:5]:
        cid = country.get("id")
        cname = country.get("name") or cid or ""
        if not cid:
            continue
        try:
            time.sleep(PAUSE)
            status, body = api_get(
                token,
                f"/api/v0/stats/locations/{urllib.parse.quote(str(cid))}",
                range_params(start7, end7, {"limit": "10"}),
            )
            for row in body.get("stats") or []:
                if int(row.get("count") or 0) <= 0:
                    continue
                regions.append(
                    {
                        "name": row.get("name") or "",
                        "country": cname,
                        "count": int(row.get("count") or 0),
                    }
                )
        except ApiError as e:
            data["failures"]["locations-regions"] = e.status
            break
    data["regions"] = regions[:10]
    return data, None


def e(text) -> str:
    return html.escape(str(text), quote=True)


def kv(label: str, value: str) -> str:
    return f'<div class="kv"><b>{e(label)}</b><span>{e(value)}</span></div>'


def section(title: str, items: list[str] | None, empty="None", failed=None) -> str:
    parts = [f"<p><b>{e(title)}</b></p>"]
    if failed is not None:
        parts.append(f"<p>Unavailable (HTTP {e(failed)})</p>")
        return "".join(parts)
    if not items:
        parts.append(f"<p>{e(empty)}</p>")
        return "".join(parts)
    parts.append("<ul>" + "".join(items) + "</ul>")
    return "".join(parts)


def li_count(label: str, count: int, extra: str | None = None) -> str:
    text = f"<b>{e(label)}</b> — {e(visitors_label(count))}"
    if extra:
        text += f" · {e(extra)}"
    return f"<li>{text}</li>"


def referrer_label(row: dict) -> str:
    name = (row.get("name") or "").strip()
    if name:
        return name
    scheme = row.get("ref_scheme") or ""
    if scheme == "o":
        return "Direct / unknown"
    if scheme == "g":
        return "Generated"
    if scheme == "c":
        return "Campaign"
    return "(none)"


def size_label(row: dict) -> str:
    name = (row.get("name") or "").strip()
    if name:
        return name
    rid = (row.get("id") or "").strip()
    return SIZE_LABELS.get(rid, rid or "(unknown)")


def nonzero(rows):
    out = []
    for row in rows or []:
        n = int(row.get("count") or 0)
        if n > 0:
            out.append(row)
    return out


def render_success(data: dict, fetched_at: datetime) -> str:
    totals = data["totals"]
    body = []
    tf = data.get("failures") or {}
    for key, label in (("today", "Today"), ("d7", "Last 7 days"), ("d30", "Last 30 days")):
        if key in totals:
            body.append(kv(label, visitors_label(totals[key])))
        else:
            body.append(kv(label, "Unavailable (HTTP %s)" % tf.get("total-" + key, "?")))
    body.append(kv("Pageviews", "Not reported separately by the GoatCounter API (counts are unique visitors)."))

    daily_items = []
    # Prefer a consecutive last-7 list; API may include an extra partial day at the edges.
    by_day = {day: count for day, count in data.get("daily") or []}
    today = fetched_at.replace(hour=0, minute=0, second=0, microsecond=0)
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        key = d.strftime("%Y-%m-%d")
        daily_items.append(li_count(fmt_day(d), int(by_day.get(key, 0))))
    body.append(section("Daily visitors (last 7 days)", daily_items))

    fails = data.get("failures") or {}

    hits = data.get("sections", {}).get("hits")
    if "hits" in fails:
        body.append(section("Top pages (last 7 days)", None, failed=fails["hits"]))
    else:
        items = []
        for row in (hits or [])[:10]:
            path = row.get("path") or "(no path)"
            title = (row.get("title") or "").strip()
            items.append(li_count(path, int(row.get("count") or 0), title or None))
        body.append(section("Top pages (last 7 days)", items, empty="No pages in the last 7 days"))

    if "toprefs" in fails:
        body.append(section("Top referrers (last 7 days)", None, failed=fails["toprefs"]))
    else:
        items = [li_count(referrer_label(r), int(r.get("count") or 0)) for r in nonzero(data.get("sections", {}).get("toprefs"))[:10]]
        body.append(section("Top referrers (last 7 days)", items, empty="No referrers in the last 7 days"))

    if "browsers" in fails:
        body.append(section("Browsers (last 7 days)", None, failed=fails["browsers"]))
    else:
        items = [li_count(r.get("name") or r.get("id") or "(unknown)", int(r.get("count") or 0)) for r in nonzero(data.get("sections", {}).get("browsers"))[:10]]
        body.append(section("Browsers (last 7 days)", items, empty="None"))

    if "systems" in fails:
        body.append(section("Operating systems (last 7 days)", None, failed=fails["systems"]))
    else:
        items = [li_count(r.get("name") or r.get("id") or "(unknown)", int(r.get("count") or 0)) for r in nonzero(data.get("sections", {}).get("systems"))[:10]]
        body.append(section("Operating systems (last 7 days)", items, empty="None"))

    if "sizes" in fails:
        body.append(section("Screen sizes (last 7 days)", None, failed=fails["sizes"]))
    else:
        items = [li_count(size_label(r), int(r.get("count") or 0)) for r in nonzero(data.get("sections", {}).get("sizes"))[:10]]
        body.append(section("Screen sizes (last 7 days)", items, empty="None"))

    loc_bits = []
    if "locations" in fails:
        body.append(section("Locations (last 7 days)", None, failed=fails["locations"]))
    else:
        items = [li_count(r.get("name") or r.get("id") or "(unknown)", int(r.get("count") or 0)) for r in nonzero(data.get("sections", {}).get("locations"))[:10]]
        for r in data.get("regions") or []:
            label = r.get("name") or "(unknown)"
            country = r.get("country") or ""
            extra = country if country and country != label else None
            items.append(li_count(label, int(r.get("count") or 0), extra))
        # Keep combined list to ~10 countries + regions already capped.
        items = items[:15]
        note = None
        if "locations-regions" in fails:
            loc_bits.append(section("Locations (last 7 days)", items, empty="None"))
            loc_bits.append(f"<p>Region details unavailable (HTTP {e(fails['locations-regions'])})</p>")
            body.append("".join(loc_bits))
        else:
            body.append(section("Locations (last 7 days)", items, empty="None"))

    if "languages" in fails:
        body.append(section("Languages (last 7 days)", None, failed=fails["languages"]))
    else:
        items = [li_count(r.get("name") or r.get("id") or "(unknown)", int(r.get("count") or 0)) for r in nonzero(data.get("sections", {}).get("languages"))[:10]]
        body.append(section("Languages (last 7 days)", items, empty="None"))

    if "campaigns" in fails:
        body.append(section("Campaigns (last 7 days)", None, failed=fails["campaigns"]))
    else:
        rows = nonzero(data.get("sections", {}).get("campaigns"))
        items = [li_count(r.get("name") or r.get("id") or "(unknown)", int(r.get("count") or 0)) for r in rows[:10]]
        body.append(section("Campaigns (last 7 days)", items, empty="None in the last 7 days"))

    body.append('<p class="note">Counts the public report, subscribe and unsubscribe pages; admin visits aren\'t counted</p>')
    body.append(f'<p class="note">Fetched {e(fmt_when(fetched_at))}</p>')

    inner = "".join(body)
    return (
        '<details class="card" open id="site-visitors">'
        '<summary><div class="title">Website visitors (GoatCounter)</div>'
        f'<div class="sub">Public site traffic, fetched {e(fmt_when(fetched_at))}</div></summary>'
        f'<div class="body">{inner}</div></details>\n'
    )


def render_failure(status, fetched_at: datetime) -> str:
    return (
        '<details class="card" open id="site-visitors">'
        '<summary><div class="title">Website visitors (GoatCounter)</div>'
        f'<div class="sub">Fetched {e(fmt_when(fetched_at))}</div></summary>'
        '<div class="body">'
        f"<p>Visitor stats unavailable today (HTTP {e(status)})</p>"
        '<p class="note">Counts the public report, subscribe and unsubscribe pages; admin visits aren\'t counted</p>'
        "</div></details>\n"
    )


def insert_into_admin(admin_path: Path, card_html: str, keep_old_on_failure: bool = False) -> bool:
    text = admin_path.read_text(encoding="utf-8")
    if keep_old_on_failure and re.search(r'<details class="card"[^>]*\bid="site-visitors', text):
        print("API failed: kept the existing visitors card in", admin_path)
        return False
    text = re.sub(
        r'<details class="card"[^>]*\bid="site-visitors[^"]*"[^>]*>.*?</details>\s*',
        "",
        text,
        flags=re.DOTALL,
    )
    marker = '<details class="card" open><summary><div class="title">Report sections</div>'
    if marker not in text:
        raise SystemExit("Report sections card not found in admin.html")
    fragment = card_html.strip() + "\n"
    text = text.replace(marker, fragment + marker, 1)
    admin_path.write_text(text, encoding="utf-8")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="redesign/admin_goatcounter.html")
    ap.add_argument(
        "--insert",
        default="",
        help="Optional path to admin.html; replace any site-visitors* card and insert before Report sections",
    )
    args = ap.parse_args()
    fetched_at = datetime.now(ET)
    token = os.environ.get("GOATCOUNTER_API_TOKEN") or ""
    failed_run = False
    if not token:
        failed_run = True
        card = render_failure("missing", fetched_at)
    else:
        try:
            data, failed = fetch_all(token, fetched_at)
            if failed is not None:
                failed_run = True
                card = render_failure(failed, fetched_at)
            else:
                card = render_success(data, fetched_at)
        except ApiError as err:
            failed_run = True
            card = render_failure(err.status, fetched_at)
        except Exception:
            failed_run = True
            card = render_failure("error", fetched_at)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(card, encoding="utf-8")
    print(f"wrote {out}")
    if args.insert:
        if insert_into_admin(Path(args.insert), card, keep_old_on_failure=failed_run):
            print(f"inserted into {args.insert}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
