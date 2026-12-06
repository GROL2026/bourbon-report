#!/usr/bin/env python3
"""Build ONE card for the existing admin page: where Claude and Grok disagreed today.
Output is an HTML fragment in the admin page's own card style. Grok inserts it into admin.html
(replacing yesterday's card with the same id). Nothing about the checks goes in the email or the report.

  python3 redesign/admin_page.py --mode new|fallback --analyze-exit 0 \
      [--analysis redesign/analysis.json] [--claims redesign/claims.json] \
      [--verdicts redesign/verdicts.json] [--out redesign/admin_disagreements.html]
"""
import argparse, html, json
from pathlib import Path

def load(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return default

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["new", "fallback"], required=True)
    ap.add_argument("--analyze-exit", type=int, default=0)
    ap.add_argument("--analysis", default="redesign/analysis.json")
    ap.add_argument("--claims", default="redesign/claims.json")
    ap.add_argument("--verdicts", default="redesign/verdicts.json")
    ap.add_argument("--out", default="redesign/admin_disagreements.html")
    a = ap.parse_args()
    e = html.escape

    if a.mode == "fallback":
        body = (f'<div class="kv"><b>Claude analysis</b><span>Not used today (analysis step exit code {a.analyze_exit}); '
                f'the report used the standard layout.</span></div>')
        n = 0
    else:
        claims = {c["id"]: c["sentence"] for c in load(a.claims, [])}
        grok = [(claims[v["id"]], v.get("reason", "")) for v in load(a.verdicts, [])
                if v.get("ok") is False and v.get("id") in claims]
        done = {s for s, _ in grok}
        code = [s for s in load(a.analysis, {}).get("removed_claims", []) if s not in done]
        n = len(grok) + len(code)
        items = "".join(f"<li><b>Claude wrote:</b> {e(s)}<br><b>Grok's objection:</b> {e(r) or 'No reason given'}</li>" for s, r in grok)
        items += "".join(f"<li><b>Claude wrote:</b> {e(s)}<br><b>Objection:</b> Removed by the automatic number and fact check</li>" for s in code)
        body = (f'<div class="kv"><b>Claims in dispute</b><span>{n}</span></div>' +
                (f"<ul>{items}</ul>" if items else '<div class="kv"><b>Result</b><span>No disagreements today.</span></div>'))
    card = ('<details class="card" open id="claude-grok-disagreements"><summary><div class="title">Where Claude and Grok disagreed</div>'
            f'<div class="sub">Claude\'s statements that were removed before publishing</div></summary><div class="body">{body}</div></details>\n')
    Path(a.out).write_text(card, encoding="utf-8")
    print(f"wrote {a.out} ({n} disputed claims)")

if __name__ == "__main__":
    main()
