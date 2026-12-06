#!/usr/bin/env python3
"""Build admin.html: the daily housekeeping page (run mode, checks, removed claims, warnings, history).
Nothing about the checks goes in the email or the report; it all goes here.

  python3 redesign/admin_page.py --date 2026-12-07 --mode new|fallback --analyze-exit 0 \
      --log run.log [--analysis redesign/analysis.json] [--claims redesign/claims.json] \
      [--verdicts redesign/verdicts.json] [--history redesign/admin_history.json] [--out admin.html]

--log is the saved stderr of analyze.py (and apply). Never put keys or secrets in it.
The page is public like the rest of the site, so it carries a noindex tag and no secrets.
"""
import argparse, html, json, re
from pathlib import Path

def load(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return default

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--mode", choices=["new", "fallback"], required=True)
    ap.add_argument("--analyze-exit", type=int, default=0)
    ap.add_argument("--log", default="")
    ap.add_argument("--analysis", default="redesign/analysis.json")
    ap.add_argument("--claims", default="redesign/claims.json")
    ap.add_argument("--verdicts", default="redesign/verdicts.json")
    ap.add_argument("--history", default="redesign/admin_history.json")
    ap.add_argument("--out", default="admin.html")
    a = ap.parse_args()

    log = Path(a.log).read_text(encoding="utf-8", errors="replace") if a.log and Path(a.log).exists() else ""
    log = re.sub(r"sk-[A-Za-z0-9_\-]{10,}", "[key removed]", log)           # never publish a key
    lines = [l for l in log.splitlines() if l.strip()]
    claims = {c["id"]: c for c in load(a.claims, [])} if a.mode == "new" else {}
    verdicts = load(a.verdicts, []) if a.mode == "new" else []
    removed = [{"sentence": claims[v["id"]]["sentence"], "reason": v.get("reason", ""), "by": "Grok check"}
               for v in verdicts if v.get("ok") is False and v.get("id") in claims]
    gate = sum(int(m) for m in re.findall(r"GATE: removed (\d+)", log))
    if a.mode == "new":
        an = load(a.analysis, {})
        code_removed = max(0, len(an.get("removed_claims", [])) - len(removed))
        gate = gate or code_removed
    entry = {
        "date": a.date, "mode": a.mode, "exit": a.analyze_exit,
        "claims": len(claims), "grok_removed": len(removed), "code_removed": gate,
        "rounds": len(re.findall(r"fact-check round \d+ found", log)),
        "rejected": len(re.findall(r"revision \d+ rejected", log)),
        "warnings": len([l for l in lines if l.startswith("WARN")]),
        "removed": removed, "log": lines[:60],
    }
    hist = [h for h in load(a.history, []) if h.get("date") != a.date] + [entry]
    hist = sorted(hist, key=lambda h: h["date"])[-30:]
    Path(a.history).write_text(json.dumps(hist, indent=1, ensure_ascii=False), encoding="utf-8")

    e = html.escape
    def row(h):
        mode = "Claude analysis" if h["mode"] == "new" else "Fallback layout"
        cls = "ok" if h["mode"] == "new" else "bad"
        return (f"<tr><td>{e(h['date'])}</td><td class='{cls}'>{mode}</td><td>{h['claims']}</td>"
                f"<td>{h['code_removed']}</td><td>{h['grok_removed']}</td><td>{h['rounds']}</td>"
                f"<td>{h['rejected']}</td><td>{h['warnings']}</td></tr>")
    rem = "".join(f"<li>{e(r['sentence'])}<br><small>{e(r['by'])}: {e(r['reason'])}</small></li>" for r in removed) \
          or "<li>None</li>"
    status = ("Today's report used Claude's analysis." if a.mode == "new" else
              f"Today's report used the fallback layout (analyze.py exit {a.analyze_exit}). See the log below.")
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Bourbon Report admin</title>
<style>body{{font:15px/1.5 system-ui,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;color:#222}}
h1{{font-size:22px}}h2{{font-size:17px;margin-top:28px}}table{{border-collapse:collapse;width:100%}}
td,th{{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left;font-size:14px}}.ok{{color:#1a7f37}}.bad{{color:#b42318;font-weight:600}}
pre{{background:#f6f6f6;padding:12px;overflow:auto;font-size:12px;white-space:pre-wrap}}small{{color:#666}}</style></head><body>
<h1>Bourbon Report admin</h1><p><b>{e(a.date)}:</b> {e(status)}</p>
<h2>Today's checks</h2>
<p>Claims checked: {entry['claims']} · removed by code gate: {entry['code_removed']} · removed by Grok check: {entry['grok_removed']}
 · fix rounds: {entry['rounds']} · rejected revisions: {entry['rejected']} · warnings: {entry['warnings']}</p>
<h2>Removed claims</h2><ul>{rem}</ul>
<h2>Last 30 runs</h2><table><tr><th>Date</th><th>Mode</th><th>Claims</th><th>Code removed</th><th>Grok removed</th><th>Fix rounds</th><th>Rejected</th><th>Warnings</th></tr>
{''.join(row(h) for h in reversed(hist))}</table>
<h2>Run log</h2><pre>{e(chr(10).join(entry['log'])) or 'No log.'}</pre>
</body></html>"""
    Path(a.out).write_text(page, encoding="utf-8")
    print(f"wrote {a.out} ({a.mode}, {len(hist)} runs in history)")

if __name__ == "__main__":
    main()
