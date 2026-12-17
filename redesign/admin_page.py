#!/usr/bin/env python3
"""Build ONE card for the existing admin page: what Claude and Grok disagreed on today, what was
rewritten, what was removed, and how the run went.
Output is an HTML fragment in the admin page's own card style. Grok inserts it into admin.html
(replacing yesterday's card with the same id). Nothing about the checks goes in the email or the report.

  python3 redesign/admin_page.py --mode new|fallback --analyze-exit 0 \
      [--analysis redesign/analysis.json] [--claims redesign/claims.json] \
      [--verdicts redesign/verdicts.json] \
      [--before redesign/analysis_before_revise.json] [--verdicts1 redesign/verdicts_round1.json] \
      [--status "REVISE: ..."] [--status "GATE: ..."] [--status "GATE2: ..."] \
      [--out redesign/admin_disagreements.html]

--status can be repeated: paste the REVISE, GATE and GATE2 lines the scripts printed (or a short
note such as "REVISE: not run"). --before and --verdicts1 exist only when revise.py rewrote something.
"""
import argparse, html, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze as A  # noqa: E402


def load(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return default


def rewritten(before_p, after_p, v1_p):
    """(old sentence, Grok's verdict, what the field reads now) for every sentence Claude rewrote."""
    before, after, v1 = load(before_p, None), load(after_p, None), load(v1_p, [])
    if not before or not after or not v1:
        return []
    bad = {v["id"]: v for v in v1 if v.get("ok") is False}
    old_f, new_f = A.text_fields(before), A.text_fields(after)
    if len(old_f) != len(new_f):
        return []
    res, n = [], 0
    for idx, (_w, c, k) in enumerate(old_f):
        for s in A.SENT.split(str(c.get(k, ""))):
            if not s.strip():
                continue
            cid = f"c{n}"
            n += 1
            if cid in bad:
                _w2, c2, k2 = new_f[idx]
                res.append((s, bad[cid], str(c2.get(k2, ""))))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["new", "fallback"], required=True)
    ap.add_argument("--analyze-exit", type=int, default=0)
    ap.add_argument("--analysis", default="redesign/analysis.json")
    ap.add_argument("--claims", default="redesign/claims.json")
    ap.add_argument("--verdicts", default="redesign/verdicts.json")
    ap.add_argument("--before", default="redesign/analysis_before_revise.json")
    ap.add_argument("--verdicts1", default="redesign/verdicts_round1.json")
    ap.add_argument("--status", action="append", default=[])
    ap.add_argument("--out", default="redesign/admin_disagreements.html")
    a = ap.parse_args()
    e = html.escape

    status = "".join(f'<div class="kv"><b>Run status</b><span>{e(s)}</span></div>' for s in a.status)

    if a.mode == "fallback":
        body = (f'<div class="kv"><b>Claude analysis</b><span>Not used today (analysis step exit code {a.analyze_exit}); '
                f'the report used the standard layout.</span></div>') + status
        n = 0
    else:
        claims = {c["id"]: c["sentence"] for c in load(a.claims, [])}
        grok = [(claims[v["id"]], v.get("reason", "")) for v in load(a.verdicts, [])
                if v.get("ok") is False and v.get("id") in claims]
        done = {s for s, _ in grok}
        code = [s for s in load(a.analysis, {}).get("removed_claims", []) if s not in done]
        rew = rewritten(a.before, a.analysis, a.verdicts1)

        rew_items = ""
        for s, v, now in rew:
            fact = ""
            if v.get("correct_fact"):
                fact = f"<br><b>Grok's correction:</b> {e(v['correct_fact'])}"
                url = str(v.get("source_url", ""))
                if url.startswith(("http://", "https://")):
                    fact += f' (<a href="{e(url, quote=True)}">source</a>)'
            rew_items += (f"<li><b>Claude wrote:</b> {e(s)}<br>"
                          f"<b>Grok's objection ({e(str(v.get('kind', 'wrong')))}):</b> {e(v.get('reason', '')) or 'No reason given'}"
                          f"{fact}<br><b>Rewritten, now reads:</b> {e(now)}</li>")
        rem_items = "".join(f"<li><b>Claude wrote:</b> {e(s)}<br><b>Grok's objection:</b> {e(r) or 'No reason given'}</li>" for s, r in grok)
        rem_items += "".join(f"<li><b>Claude wrote:</b> {e(s)}<br><b>Objection:</b> Removed by the automatic number and fact check</li>" for s in code)

        n = len(rew) + len(grok) + len(code)
        body = f'<div class="kv"><b>Claims in dispute</b><span>{n}</span></div>' + status
        if rew_items:
            body += f'<div class="kv"><b>Rewritten ({len(rew)})</b><span>Grok objected, Claude rewrote</span></div><ul>{rew_items}</ul>'
        if rem_items:
            body += f'<div class="kv"><b>Removed ({len(grok) + len(code)})</b><span>Taken out before publishing</span></div><ul>{rem_items}</ul>'
        if not rew_items and not rem_items:
            body += '<div class="kv"><b>Result</b><span>No disagreements today.</span></div>'
    card = ('<details class="card" open id="claude-grok-disagreements"><summary><div class="title">Where Claude and Grok disagreed</div>'
            f'<div class="sub">Rewritten and removed statements, and how the check ran</div></summary><div class="body">{body}</div></details>\n')
    Path(a.out).write_text(card, encoding="utf-8")
    print(f"wrote {a.out} ({n} disputed claims)")


if __name__ == "__main__":
    main()
