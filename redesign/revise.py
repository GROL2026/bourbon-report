#!/usr/bin/env python3
"""Revision step between Grok's second check and `analyze.py apply`.

Usage:  python3 revise.py facts.json analysis.json verdicts.json
Run it AFTER Grok writes verdicts.json and BEFORE `analyze.py apply`, on the same
analysis.json that claims.json was made from (claim ids must still match).
Needs:  ANTHROPIC_API_KEY. Python 3.8+, standard library only. Imports analyze.py.

What it does: for each sentence Grok marked ok:false, Claude rewrites ONLY the fields that
hold those sentences, using Grok's correct_fact (with its source_url) when one is given.
Fields with no objection are restored word for word. The result must pass the same
validation and number checks as a normal analysis.

Exit codes: 0 = analysis.json updated (or nothing to revise). Grok must now run the second
            check once more on the revised file, then `apply`.
            1 = revision failed. analysis.json is left untouched. Skip to `apply`, which
            deletes the objected sentences as before.
Files written: analysis_before_revise.json and facts_revised.json next to analysis.json.
Do not commit them.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze as A  # noqa: E402

ADDENDUM = """

REVISION ROUND
A second checker (Grok) objected to some sentences in your draft. You get the draft, the facts
and the objections. Rewrite ONLY the fields that contain an objected sentence. Leave every other
field exactly as it is. Objection kinds:
- wrong: the sentence conflicts with a fact. Correct it with the fact Grok supplies (it is in
  facts.grok_corrections with a source), or delete the sentence if no fact settles it.
- incomplete: the sentence is true but leaves something out. Add what is missing, using only
  facts or grok_corrections that carry a source.
- cannot_verify: Grok could not confirm it. State only what the facts support, or delete it.
Use a grok_corrections entry only if it has a source; name that source in the text in plain
words (rule 22), for example "@account on X". Never put a web address in the text.
Every other rule above still applies. Return the full analysis.json again, same schema."""


def main(argv):
    if len(argv) != 4:
        print(__doc__)
        return 1
    facts_p, an_p, ver_p = map(Path, argv[1:])
    try:
        facts = json.loads(facts_p.read_text(encoding="utf-8"))
        out = json.loads(an_p.read_text(encoding="utf-8"))
        verdicts = json.loads(ver_p.read_text(encoding="utf-8"))
        bad = {v["id"]: v for v in verdicts if v.get("ok") is False}
        if not bad:
            print("REVISE: nothing to revise")
            return 0

        old_text, touched, objections, n = [], set(), [], 0
        for idx, (where, c, k) in enumerate(A.text_fields(out)):
            old_text.append(str(c.get(k, "")))
            for sent in A.SENT.split(str(c.get(k, ""))):
                if not sent.strip():
                    continue
                cid = f"c{n}"
                n += 1
                if cid in bad:
                    v = bad[cid]
                    touched.add(idx)
                    objections.append({
                        "id": cid, "where": where, "sentence": sent,
                        "kind": v.get("kind", "wrong"), "reason": v.get("reason", ""),
                        "correct_fact": v.get("correct_fact", ""),
                        "source_url": v.get("source_url", "")})
        if not objections:
            print("REVISE: no objection matched a sentence; run apply")
            return 1

        revised_facts = dict(facts)
        corr = [{"fact": o["correct_fact"], "source": o["source_url"]}
                for o in objections if o["correct_fact"] and o["source_url"]]
        if corr:
            revised_facts["grok_corrections"] = corr

        system = (HERE / "analyst_prompt.txt").read_text(encoding="utf-8") + ADDENDUM
        user = ("facts.json:\n" + json.dumps(revised_facts, ensure_ascii=False) +
                "\n\nYour draft analysis.json:\n" + json.dumps(out, ensure_ascii=False) +
                "\n\nObjections:\n" + json.dumps(objections, ensure_ascii=False) +
                "\n\nReturn the full corrected analysis.json now.")
        new = None
        for attempt in (1, 2):
            new = A.trim_overlong(A.extract_json(A.call_claude(system, user)))
            errs, _ = A.validate(new, revised_facts)
            errs += [f"{p['where']}: {p['issue']}" for p in A.number_problems(revised_facts, new)]
            fields_new = A.text_fields(new)
            if len(fields_new) != len(old_text):
                errs.append("structure changed: items or ledger rows added or removed")
            if not errs:
                break
            print(f"revision attempt {attempt} rejected: {errs}", file=sys.stderr)
            user += "\n\nYour last reply was rejected for: " + "; ".join(errs) + ". Fix and return the full JSON again."
            new = None
        if new is None:
            print("REVISE: failed; analysis.json left untouched", file=sys.stderr)
            return 1

        for idx, (where, c, k) in enumerate(A.text_fields(new)):   # untouched fields come back word for word
            if idx not in touched:
                c[k] = old_text[idx]

        (an_p.parent / "analysis_before_revise.json").write_text(
            json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
        (an_p.parent / "facts_revised.json").write_text(
            json.dumps(revised_facts, indent=2, ensure_ascii=False), encoding="utf-8")
        an_p.write_text(json.dumps(new, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"REVISE: rewrote {len(touched)} field(s) for {len(objections)} objection(s); "
              "now run the second check once more, then apply")
        return 0
    except Exception as e:
        print("REVISE: unavailable:", e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
