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
VERDICTS = {"act", "watch", "skip"}          # v3: "know" removed
LIMITS = {"bottom_line": 25, "read": 100, "flip": 32}   # words; prompt asks for less
LEAD_MAX = 100
MARKET_MAX = 70                                # v3: market_read is optional, one Briefly line
HEADLINE_MAX = 4                               # v3: at most 4 headlines


def words(s):
    return len(str(s).split())


def call_claude(system, user, tries=3):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    body = json.dumps({
        "model": MODEL, "max_tokens": 12000,
        "thinking": {"type": "between_tools"},
        "system": system,
        "messages": [{"role": "user", "content": user}],
    }).encode()
    last = None
    for n in range(tries):
        req = urllib.request.Request(URL, data=body, headers={
            "x-api-key": key, "anthropic-version": "2023-06-01",
            "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                data = json.load(r)
            if data.get("stop_reason") == "max_tokens":
                raise RuntimeError("reply cut off at max_tokens")
            return "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:500]
            last = f"HTTP {e.code}: {detail}"
            if e.code in (400, 401, 403, 404):      # our fault, retrying will not help
                break
            time.sleep(4 * (n + 1))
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


SCHEMA = """Return exactly this JSON shape (item ids come from facts.json; include every item whose kind is headline):
{
  "lead": {"text": "...", "act": "...", "watch": "...", "skip": "..."},
  "items": {"<item id>": {"verdict": "act|watch|skip", "evidence": "...", "confidence": "...",
                          "bottom_line": "...", "read": "...", "flip": "..."}},
  "market_read": "... (optional; may be an empty string)",
  "ledger_updates": [{"id": "...", "claim": "...", "status": "open|hit|missed", "note": "..."}]
}"""

CHECK_PROMPT = """You are a strict fact-checker. You get facts.json and an analysis.json written from it.
List every statement in the analysis that the facts do not support. Check especially:
counts (count the items in the facts yourself), prices and dates, direction of price changes,
and descriptive words such as free, limited, rare, sold out, no markup that no fact states.
A clearly labelled inference (my view, plausible, can mean) is allowed; a stated fact is not.
List ONLY statements that are NOT supported. Never list a statement that is supported, and never
list a statement just to say it is fine. Give each a severity:
"high" = a stated fact is wrong or unsupported (a count, price, date, name, direction of change,
or a descriptive claim no fact states); "low" = only advice, tone, or a clearly labelled inference.
Return only JSON: {"problems": [{"where": "item id or lead or market_read or ledger_updates",
"quote": "...", "issue": "...", "severity": "high|low"}]}
Return {"problems": []} if everything is supported."""


def _shingles(text, n=4):
    w = re.findall(r"[a-z0-9$.,%']+", str(text).lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def restating(facts, out, limit=0.25):
    """Items whose 'read' mostly repeats the facts the card already shows."""
    probs = []
    by_id = {i["id"]: i for i in facts["items"]}
    for iid, it in out["items"].items():
        r = _shingles(it.get("read", ""))
        f = _shingles(" ".join(by_id.get(iid, {}).get("facts", [])))
        share = len(r & f) / max(1, len(r))
        if share > limit:
            probs.append({"where": iid, "quote": it["read"][:80],
                          "issue": f"{int(share*100)}% of this read repeats the item's facts. "
                                   "Cut the restating. Open with the inference, a comparison with another item's facts, or a calculation."})
    return probs


def fact_check(facts, out):
    raw = call_claude(CHECK_PROMPT, "facts.json:\n" + json.dumps(facts, ensure_ascii=False) +
                      "\n\nanalysis.json:\n" + json.dumps(out, ensure_ascii=False))
    probs = extract_json(raw).get("problems", [])
    return [q for q in probs if str(q.get("severity", "high")).lower() == "high"
            and not re.search(r"\b(supported|no problem|no issue)\b", str(q.get("issue", ""))[:60], re.I)]


# ---- deterministic checks and the final gate (code, not Claude) -----------------
SENT = re.compile(r'(?<=[.!?])\s+(?=[A-Z$0-9"“(@])')
NUM = re.compile(r"\$?\d[\d,]*\.?\d*%?")

def _nums(text):
    vals = set()
    for n in NUM.findall(text):
        c = n.strip("$%.,").replace(",", "")
        try:
            vals.add(float(c))
        except ValueError:
            pass
    return vals

def allowed_numbers(facts):
    """Numbers in the facts, plus differences, sums, products and percent changes of numbers that sit
    together in the SAME fact group (one headline, one market block). Unrelated numbers never combine."""
    groups = []
    for v in facts.values():
        if isinstance(v, list):
            groups += [json.dumps(el, ensure_ascii=False) for el in v]
        elif isinstance(v, dict):
            groups.append(json.dumps(v, ensure_ascii=False))
    ok = set(x for x in _nums(json.dumps(facts, ensure_ascii=False)))
    for g in groups:
        base = sorted(x for x in _nums(g) if 0 < x < 1e7)[:80]
        for a in base:
            for b in base:
                ok.add(round(abs(a - b), 2)); ok.add(round(a + b, 2)); ok.add(round(a * b, 2))
                if a:
                    pc = (b - a) / a * 100
                    ok.add(round(abs(pc), 0)); ok.add(round(abs(pc), 1))
    return ok

def _in(v, ok):
    return any(abs(v - o) <= 0.005 for o in ok)

def text_fields(out):
    """(where, container, key) for every piece of Claude text that can be trimmed or checked."""
    f = []
    f += [("lead", out["lead"], k) for k in ("text", "act", "watch", "skip")]
    for i, it in out["items"].items():
        f += [(i, it, k) for k in ("bottom_line", "evidence", "confidence", "read", "flip")]
    if out.get("market_read"):
        f += [("market_read", out, "market_read")]
    for u in out.get("ledger_updates", []):
        f += [("ledger_updates", u, "note")]
    return f

LOOSE = re.compile(r"within (a|one|\d+) cents?|a few cents|nearly (identical|the same)|virtually (identical|the same)|"
                   r"costs? only your time|free to enter|no cost to enter", re.I)

def number_problems(facts, out):
    ok = allowed_numbers(facts)
    probs = []
    for where, c, k in text_fields(out):
        for sent in SENT.split(str(c.get(k, ""))):
            if LOOSE.search(sent):
                probs.append({"where": where, "quote": sent, "severity": "high",
                              "issue": "loose comparison or unstated cost; name exact gaps from the facts instead"})
            for n in NUM.findall(sent):
                core = n.strip("$%.,").replace(",", "")
                try:
                    v = float(core)
                except ValueError:
                    continue
                if (n.startswith("$") or n.endswith("%") or "." in core or v >= 100) \
                        and not (2020 <= v <= 2030) and not _in(v, ok):
                    probs.append({"where": where, "quote": sent, "severity": "high",
                                  "issue": f"{n} is not in the facts and is not a difference, sum, product or percent change of them"})
                    break
    return probs

def _tok(t):
    return set(re.findall(r"[a-z0-9$.%]+", t.lower()))

FALLBACK = {"read": "No further analysis today.", "bottom_line": "See the details below.", "evidence": "Not stated.",
            "confidence": "Unknown", "flip": "Not stated.", "act": "See the headlines below.",
            "watch": "See the headlines below.", "skip": "See the headlines below.", "text": "See the headlines below."}

VERDICT_FB = {"act": "Worth acting on; see below.", "watch": "Worth watching; see below.",
              "skip": "Safe to skip; see below."}

def fallback(c, k, where):
    if where in ("market_read", "ledger_updates"):
        return ""
    if k == "bottom_line":
        return VERDICT_FB.get(c.get("verdict"), FALLBACK[k])
    return FALLBACK.get(k, "")

def drop_flagged(out, problems):
    """Final gate: delete the sentence each remaining problem points at. Never ship a flagged claim."""
    removed = []
    for q in problems:
        qt = _tok(str(q.get("quote", "")))
        if not qt:
            continue
        best = None
        for where, c, k in text_fields(out):
            if where != q.get("where"):
                continue
            for sent in SENT.split(str(c.get(k, ""))):
                r = len(qt & _tok(sent)) / len(qt)
                if r >= 0.5 and (best is None or r > best[0]):
                    best = (r, c, k, sent)
        if best:
            _, c, k, sent = best
            c[k] = " ".join(x for x in SENT.split(str(c[k])) if x != sent).strip()
            if not c[k]:
                c[k] = fallback(c, k, where)
            removed.append(sent)
    return removed


def trim_overlong(out):
    """Instead of rejecting a whole reply for a few extra words, drop trailing whole sentences
    from the long-form fields until they fit. A field whose FIRST sentence is already over the
    limit is left alone, so validate() still rejects it."""
    def cut(text, mx):
        if words(text) <= mx:
            return text
        sents = SENT.split(str(text).strip())
        while len(sents) > 1 and words(" ".join(sents)) > mx:
            sents.pop()
        return " ".join(sents)
    for it in out.get("items", {}).values():
        if isinstance(it, dict) and "read" in it:
            it["read"] = cut(it["read"], LIMITS["read"])
    lead = out.get("lead")
    if isinstance(lead, dict) and "text" in lead:
        lead["text"] = cut(lead["text"], LEAD_MAX)
    if out.get("market_read"):
        out["market_read"] = cut(out["market_read"], MARKET_MAX)
    return out


def validate(out, facts):
    """Return (errors, warnings). Any error means the analysis is not used."""
    errs, warns = [], []
    ids = [i["id"] for i in facts["items"] if i.get("kind") == "headline"]
    if len(ids) > HEADLINE_MAX:
        warns.append(f"facts.json has {len(ids)} headlines; v3 shows at most {HEADLINE_MAX}")
    for k in ("lead", "items"):
        if k not in out:
            errs.append(f"missing '{k}'")
    if errs:
        return errs, warns
    lead = out["lead"]
    for k in ("text", "act", "watch", "skip"):
        if not str(lead.get(k, "")).strip():
            errs.append(f"lead.{k} empty")
    if words(lead.get("text", "")) > LEAD_MAX:
        errs.append(f"lead.text too long ({words(lead.get('text',''))} words, max {LEAD_MAX})")
    if out.get("market_read") and words(out["market_read"]) > MARKET_MAX:
        errs.append(f"market_read too long ({words(out['market_read'])} words, max {MARKET_MAX})")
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
                errs.append(f"{i}: {f} is {words(it.get(f, ''))} words, max {mx}")
    # banned content
    blob = json.dumps(out)
    if re.search(r"Harris", blob):
        errs.append("contains a last name")
    for em in re.findall(r"[\w.+-]+@[\w.-]+", blob):
        if not em.lower().endswith("@fairclouds.com"):
            errs.append(f"non-fairclouds email {em}")
    return errs, warns


def _claims(out):
    """Every sentence of Claude text, with a stable id c0, c1, ... in field order."""
    res, n = [], 0
    for where, c, k in text_fields(out):
        for sent in SENT.split(str(c.get(k, ""))):
            if sent.strip():
                res.append({"id": f"c{n}", "where": where, "sentence": sent}); n += 1
    return res

def cmd_claims(analysis_p, claims_p):
    out = json.loads(Path(analysis_p).read_text(encoding="utf-8"))
    Path(claims_p).write_text(json.dumps(_claims(out), indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {claims_p} ({len(_claims(out))} claims)")
    return 0

def cmd_apply(analysis_p, verdicts_p):
    """Delete every sentence the second model marked ok:false. Unlisted ids stay."""
    out = json.loads(Path(analysis_p).read_text(encoding="utf-8"))
    bad = {v["id"]: v.get("reason", "") for v in json.loads(Path(verdicts_p).read_text(encoding="utf-8")) if v.get("ok") is False}
    n, removed = 0, []
    for where, c, k in text_fields(out):
        keep = []
        for sent in SENT.split(str(c.get(k, ""))):
            if not sent.strip():
                continue
            cid = f"c{n}"; n += 1
            if cid in bad:
                removed.append({"sentence": sent, "reason": bad[cid]})
            else:
                keep.append(sent)
        c[k] = " ".join(keep).strip() or fallback(c, k, where)
    out.setdefault("removed_claims", [])
    out["removed_claims"] += [r["sentence"] for r in removed]
    Path(analysis_p).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"GATE2: removed {len(removed)} claim(s) marked wrong by the second checker")
    for r in removed:
        print("  -", r["sentence"][:100], "|", r["reason"][:100])
    return 0

def main(argv):
    if len(argv) == 4 and argv[1] == "claims":
        return cmd_claims(argv[2], argv[3])
    if len(argv) == 4 and argv[1] == "apply":
        return cmd_apply(argv[2], argv[3])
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
                "\n\n" + SCHEMA + "\n\nReturn analysis.json now.")
        out = None
        for attempt in (1, 2):                      # one retry if the reply is malformed or invalid
            raw = call_claude(system, user)
            try:
                out = trim_overlong(extract_json(raw))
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
        # fact-check pass: one revision if the checker finds unsupported statements
        try:
            problems = fact_check(facts, out) + restating(facts, out) + number_problems(facts, out)
            for rnd in (1, 2):                       # up to two fix rounds while the checker still finds problems
                if not problems:
                    break
                print(f"fact-check round {rnd} found:", json.dumps(problems), file=sys.stderr)
                fix = (user + "\n\nYour draft:\n" + json.dumps(out, ensure_ascii=False) +
                       "\n\nA fact-checker found these unsupported statements: " + json.dumps(problems) +
                       "\nFix each one (remove the claim or state only what the facts say). Keep every word limit." +
                       " Return the full corrected JSON.")
                accepted = False
                for rev in (1, 2):                   # each revision gets one retry, with the reason it failed
                    fixed = trim_overlong(extract_json(call_claude(system, fix)))
                    e2, w2 = validate(fixed, facts)
                    if not e2:
                        out, warns, accepted = fixed, w2, True
                        break
                    print(f"revision {rev} rejected: {e2}", file=sys.stderr)
                    fix += "\n\nYour last revision was rejected for: " + "; ".join(e2) + ". Fix and return the full JSON again."
                if not accepted:
                    warns.append("revision rejected twice, kept previous draft")
                    break
                problems = fact_check(facts, out) + number_problems(facts, out)
            if problems:                             # gate: whatever is still flagged is deleted, not shipped
                removed = drop_flagged(out, problems)
                out["removed_claims"] = removed
                for q in problems:
                    warns.append(("REMOVED " if q["quote"] in " ".join(removed) or any(r in q["quote"] or q["quote"] in r for r in removed) else "UNRESOLVED (not removable) ") + json.dumps(q))
                print(f"GATE: removed {len(removed)} claim(s); {len(problems)} problem(s) were still open", file=sys.stderr)
        except Exception as e:                       # a failed check never blocks the report
            warns.append(f"fact-check skipped: {e}")
        for k in ("act", "watch", "skip"):           # the page already prints these labels
            out["lead"][k] = re.sub(r"^\s*(act|do|watch|skip|ignore)\s*:\s*", "", str(out["lead"].get(k, "")), flags=re.I)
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
