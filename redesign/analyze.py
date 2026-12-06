#!/usr/bin/env python3
"""Step 2 of the Bourbon Report: ask Claude for the analysis.

Usage:  python3 analyze.py facts.json ledger.json analysis.json
Needs:  environment variable ANTHROPIC_API_KEY (never put the key in the repo).
Python 3.8+, standard library only.

Exit codes: 0 = analysis.json written and valid.
            1 = no usable analysis. Grok must publish the v1 layout instead.
Warnings (numbers not found in the facts) are printed but do not fail the run.
"""
import json, os, re, sys, time, urllib.request, urllib.error
from pathlib import Path

MODEL = "claude-sonnet-5-5"
URL = "https://api.anthropic.com/v1/messages"
HERE = Path(__file__).resolve().parent
VERDICTS = {"act", "watch", "know", "skip"}
LIMITS = {"bottom_line": 25, "read": 100, "flip": 32}   # words; prompt asks for less
LEAD_MAX = 100
MARKET_MAX = 110


def words(s):
    return len(str(s).split())


def call_claude(system, user, tries=3):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    body = json.dumps({
        "model": MODEL, "max_tokens": 8000, "temperature": 0.3,
        "system": system,
        "messages": [{"role": "user", "content": user}],
    }).encode()
    last = None
    for n in range(tries):
        req = urllib.request.Request(URL, data=body, headers={
            "x-api-key": key, "anthropic-version": "2023-06-01",
            "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.load(r)
            return "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
        except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as e:
            last = e
            time.sleep(4 * (n + 1))
    raise RuntimeError(f"Claude call failed: {last}")


def extract_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b < 0:
        raise ValueError("no JSON object in reply")
    return json.loads(text[a:b + 1])


def validate(out, facts):
    """Return (errors, warnings). Any error means the analysis is not used."""
    errs, warns = [], []
    ids = [i["id"] for i in facts["items"] if i.get("kind") == "headline"]
    for k in ("lead", "items"):
        if k not in out:
            errs.append(f"missing '{k}'")
    if errs:
        return errs, warns
    lead = out["lead"]
    for k in ("text", "do", "watch", "ignore"):
        if not str(lead.get(k, "")).strip():
            errs.append(f"lead.{k} empty")
    if words(lead.get("text", "")) > LEAD_MAX:
        errs.append("lead.text too long")
    if out.get("market_read") and words(out["market_read"]) > MARKET_MAX:
        errs.append("market_read too long")
    for i in ids:
        it = out["items"].get(i)
        if not it:
            errs.append(f"no analysis for {i}")
            continue
        if it.get("verdict") not in VERDICTS:
            errs.append(f"{i}: bad verdict {it.get('verdict')!r}")
        for f in ("evidence", "confidence", "bottom_line", "read", "flip"):
            if not str(it.get(f, "")).strip():
                errs.append(f"{i}: empty {f}")
        for f, mx in LIMITS.items():
            if words(it.get(f, "")) > mx:
                errs.append(f"{i}: {f} over {mx} words")
    # banned content
    blob = json.dumps(out)
    if re.search(r"Harris", blob):
        errs.append("contains a last name")
    for em in re.findall(r"[\w.+-]+@[\w.-]+", blob):
        if not em.lower().endswith("@fairclouds.com"):
            errs.append(f"non-fairclouds email {em}")
    # numbers should appear in the facts (arithmetic results will warn, not fail)
    ftext = json.dumps(facts)
    for i, it in out["items"].items():
        for n in set(re.findall(r"\$?\d[\d,]*\.?\d*", it.get("read", "") + " " + it.get("bottom_line", ""))):
            core = n.strip("$,.")
            if len(core) >= 3 and core not in ftext.replace(",", ""):
                warns.append(f"{i}: number {n} not in facts (derived or invented? check)")
    return errs, warns


def main(argv):
    if len(argv) != 4:
        print(__doc__)
        return 1
    facts_p, ledger_p, out_p = map(Path, argv[1:])
    try:
        facts = json.loads(facts_p.read_text(encoding="utf-8"))
        ledger = json.loads(ledger_p.read_text(encoding="utf-8")) if ledger_p.exists() else []
        system = (HERE / "analyst_prompt.txt").read_text(encoding="utf-8")
        user = ("facts.json:\n" + json.dumps(facts, ensure_ascii=False) +
                "\n\nledger.json:\n" + json.dumps(ledger, ensure_ascii=False) +
                "\n\nReturn analysis.json now.")
        out = None
        for attempt in (1, 2):                      # one retry if the reply is malformed or invalid
            raw = call_claude(system, user)
            try:
                out = extract_json(raw)
                errs, warns = validate(out, facts)
            except ValueError as e:
                errs, warns = [str(e)], []
            if not errs:
                break
            print(f"attempt {attempt} rejected: {errs}", file=sys.stderr)
            user += "\n\nYour last reply was rejected for: " + "; ".join(errs) + ". Fix and return the full JSON again."
            out = None
        if out is None:
            return 1
        for w in warns:
            print("WARN", w, file=sys.stderr)
        out_p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"wrote {out_p} ({len(out['items'])} items, {len(warns)} warnings)")
        return 0
    except Exception as e:                           # any failure = fall back to v1
        print("analysis unavailable:", e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
