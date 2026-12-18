#!/usr/bin/env python3
"""Check the Bourbon Report daily data file (redesign/GROK_DATA.md, schema bourbon-report-data/1).

Usage:  python3 redesign/check_data.py data/today.json
Exit 0 = OK (prints counts). Exit 1 = problems (prints one line each). No packages needed.
"""
import json, re, sys

DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?-0[45]:00$")
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
PEOPLE = re.compile(r"@\w|[\w.+-]+@[\w-]+\.\w|\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}")

REGIONS = {"Northeast", "Central", "Southwest", "Northwest", "Southeast", "Out of state", "Statewide"}
SRC_TYPES = {"photo", "stock_flag", "post", "other"}
EV_TYPES = {"ohlq_release", "lottery", "raffle", "store_event", "distillery_release", "other"}
YNU = {"yes", "no", "unknown"}
STATUS = {"official", "unconfirmed"}
IN_OHIO = {"on_shelves", "coming_soon", "ohio_exclusive", "ohio_distillery", "no", "unknown"}
PRICE_TYPES = {"OHLQ", "MSRP", "Distillery shop", "Retail", None}
PRICE_KINDS = {"ohlq_list", "ohlq_markdown", "msrp", "retail", "secondary_sale", "auction_bid"}
SECTIONS = ["sightings", "events", "new_releases", "label_filings", "prices", "rumors"]
TOP = {"schema", "report_date", "generated_et", "featured_expression", "missing", *SECTIONS}

errs = []


def err(where, msg):
    errs.append(f"{where}: {msg}")


def text(where, row, key, required=True):
    v = row.get(key)
    if v is None:
        if required:
            err(where, f"'{key}' is missing or null")
        return
    if not isinstance(v, str) or not v.strip():
        err(where, f"'{key}' must be non-empty text")
    elif PEOPLE.search(v) and key not in ("source_url", "url"):
        err(where, f"'{key}' looks like it holds a handle, email or phone number: {v!r}")


def pick(where, row, key, allowed):
    if row.get(key) not in allowed:
        err(where, f"'{key}' is {row.get(key)!r}, must be one of {sorted(a for a in allowed if a)}")


def num(where, row, key, lo, hi):
    v = row.get(key)
    if v is None:
        return
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        err(where, f"'{key}' must be a number or null, not {v!r}")
    elif not lo <= v <= hi:
        err(where, f"'{key}' = {v} looks wrong (expected {lo} to {hi})")


def fmt(where, row, key, rx, required=False):
    v = row.get(key)
    if v is None:
        if required:
            err(where, f"'{key}' is missing or null")
        return
    if not isinstance(v, str) or not rx.match(v):
        err(where, f"'{key}' = {v!r} has the wrong format")


def url(where, row, key="source_url"):
    v = row.get(key)
    if not isinstance(v, str) or not v.startswith("https://") or "..." in v:
        err(where, f"'{key}' must be a real https link, not {v!r}")


def keys(where, row, allowed):
    if not isinstance(row, dict):
        err(where, "must be an object")
        return False
    extra = set(row) - allowed
    if extra:
        err(where, f"unknown keys {sorted(extra)}")
    return True


def main(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except Exception as e:  # noqa: BLE001
        print(f"{path}: not valid JSON: {e}")
        return 1
    if not keys("top", d, TOP):
        print("\n".join(errs)); return 1
    for k in TOP - set(d):
        err("top", f"'{k}' is missing")
    if d.get("schema") != "bourbon-report-data/1":
        err("top", "'schema' must be 'bourbon-report-data/1'")
    fmt("top", d, "report_date", DATE, True)
    fmt("top", d, "generated_et", STAMP, True)
    for k in SECTIONS:
        if not isinstance(d.get(k), list):
            err("top", f"'{k}' must be a list (use [] when empty)")
            d[k] = []
    miss = d.get("missing")
    if not isinstance(miss, list) or any(m not in SECTIONS for m in miss):
        err("top", f"'missing' must be a list of section names from {SECTIONS}")

    for i, r in enumerate(d["sightings"]):
        w = f"sightings[{i}]"
        if not keys(w, r, {"store", "city", "region", "seen_at", "bottles", "source_type", "source_url", "carried_over"}):
            continue
        text(w, r, "store"); text(w, r, "city", required=False)
        pick(w, r, "region", REGIONS); pick(w, r, "source_type", SRC_TYPES)
        fmt(w, r, "seen_at", STAMP); url(w, r)
        if not isinstance(r.get("carried_over"), bool):
            err(w, "'carried_over' must be true or false")
        bs = r.get("bottles")
        if not isinstance(bs, list) or not bs:
            err(w, "'bottles' must be a non-empty list")
            continue
        for j, b in enumerate(bs):
            wb = f"{w}.bottles[{j}]"
            if keys(wb, b, {"name", "batch"}):
                text(wb, b, "name"); text(wb, b, "batch", required=False)

    for i, r in enumerate(d["events"]):
        w = f"events[{i}]"
        if not keys(w, r, {"type", "title", "date", "time_et", "deadline", "bottles", "limit", "ohio_eligible", "status", "source_url"}):
            continue
        pick(w, r, "type", EV_TYPES); text(w, r, "title")
        fmt(w, r, "date", DATE); fmt(w, r, "time_et", HHMM); fmt(w, r, "deadline", STAMP)
        if r.get("date") is None and r.get("deadline") is None:
            err(w, "needs a 'date' or a 'deadline'")
        if not isinstance(r.get("bottles"), list) or not all(isinstance(x, str) and x.strip() for x in r.get("bottles") or []):
            err(w, "'bottles' must be a list of names ([] if none named)")
        text(w, r, "limit", required=False)
        pick(w, r, "ohio_eligible", YNU); pick(w, r, "status", STATUS); url(w, r)

    for i, r in enumerate(d["new_releases"]):
        w = f"new_releases[{i}]"
        if not keys(w, r, {"producer", "name", "proof", "age_years", "size_ml", "batch", "style", "price", "price_type", "release_date", "in_ohio", "source_url"}):
            continue
        text(w, r, "producer", required=False); text(w, r, "name"); text(w, r, "style", required=False); text(w, r, "batch", required=False)
        num(w, r, "proof", 80, 160); num(w, r, "age_years", 1, 50); num(w, r, "size_ml", 50, 3000); num(w, r, "price", 1, 50000)
        pick(w, r, "price_type", PRICE_TYPES)
        if (r.get("price") is None) != (r.get("price_type") is None):
            err(w, "'price' and 'price_type' must both be set or both be null")
        fmt(w, r, "release_date", DATE); pick(w, r, "in_ohio", IN_OHIO); url(w, r)

    for i, r in enumerate(d["label_filings"]):
        w = f"label_filings[{i}]"
        if not keys(w, r, {"brand", "name", "approved_date", "ttb_id", "ohio_related", "source_url"}):
            continue
        text(w, r, "brand"); text(w, r, "name", required=False)
        fmt(w, r, "approved_date", DATE); fmt(w, r, "ttb_id", re.compile(r"^\d{14}$"))
        if not isinstance(r.get("ohio_related"), bool):
            err(w, "'ohio_related' must be true or false")
        url(w, r)

    for i, r in enumerate(d["prices"]):
        w = f"prices[{i}]"
        if not keys(w, r, {"bottle", "price", "kind", "date", "source_url"}):
            continue
        text(w, r, "bottle"); num(w, r, "price", 1, 500000)
        if r.get("price") is None:
            err(w, "'price' is required here")
        pick(w, r, "kind", PRICE_KINDS); fmt(w, r, "date", DATE, True); url(w, r)

    for i, r in enumerate(d["rumors"]):
        w = f"rumors[{i}]"
        if not keys(w, r, {"id", "claim", "first_printed", "status"}):
            continue
        text(w, r, "id"); text(w, r, "claim"); fmt(w, r, "first_printed", DATE, True)
        if r.get("status") != "open":
            err(w, "only open rumors belong in the file")

    fe = d.get("featured_expression")
    if fe is not None and keys("featured_expression", fe, {"name", "date", "url"}):
        text("featured_expression", fe, "name"); fmt("featured_expression", fe, "date", DATE, True)
        url("featured_expression", fe, "url")

    if errs:
        print(f"FAILED: {len(errs)} problem(s)")
        print("\n".join(errs[:60]))
        if len(errs) > 60:
            print(f"... and {len(errs) - 60} more")
        return 1
    print("OK: " + ", ".join(f"{len(d[k])} {k}" for k in SECTIONS) + (f"; missing: {', '.join(miss)}" if miss else ""))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python3 redesign/check_data.py data/today.json")
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
