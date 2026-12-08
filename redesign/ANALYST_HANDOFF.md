# Bourbon Report v2: Claude analysis layer

**Goes with `report-template-v2.html`. Grok keeps all research, sources, email and accuracy rules. This file adds a second step: Claude writes the judgment, Grok publishes it.**

---

## 1. Who does what

| Grok (unchanged) | Claude (new) |
|---|---|
| Decides where to look, reads every source | Reads only what Grok hands over. No browsing. |
| Finds facts, prices, dates, URLs | Decides what the facts mean for an Ohio buyer |
| Marks New / Carried over / Unconfirmed | Rates evidence, gives a verdict and a confidence |
| Builds the HTML from the template | Writes the text that goes in the new blocks |
| Sends the email | Supplies the email's one-line "bottom line" per headline |

Claude never adds a fact Grok didn't supply. If the analysis needs a number, it must be in the facts or be simple arithmetic on them, with the arithmetic visible.

## 2. Daily flow

1. Grok researches as today and writes `facts.json` (schema in section 4).
2. Claude step reads `facts.json` plus `ledger.json` and returns `analysis.json`.
3. Grok builds the HTML and email, pasting Claude's text into the template blocks. Grok updates `ledger.json` from `ledger_updates`.
4. Grok publishes and sends as before.

**Fallback (required):** if `analysis.json` is missing or invalid by publish time, Grok publishes the v1 layout with its usual "Why it matters" boxes. The 8 AM report never waits on Claude.

**Decided: Grok runs `redesign/analyze.py`, which calls the Claude API.** The key lives only in Grok's secret store as `ANTHROPIC_API_KEY`, never in the repo. Exit code 0 means `analysis.json` is valid and Grok builds from template v2. Any other exit code means Grok builds the v1 layout.

---|---|
| `section#read.lead` | "Today in brief": 3 to 5 sentences + one Do / Watch / Ignore line each |
| `.vd.act / .watch / .skip / .know` | Verdict chip, placed before every headline title |
| `.read` block | Inside each headline card: evidence, confidence, the analysis, "This changes if" |
| `section#ledger`, `.lrow`, `.pill.miss/.open/.hit` | Rumor ledger |
| `.read` at top of `#prices` | "Price outlook": one short essay before the price cards |

Changes to Grok's rules:
- Section ids are now: `read`, `today`, `headlines`, `ledger`, `sightings`, `releases`, `calendar`, `lotteries`, `ohio`, `distilleries`, `prices`, `industry`, `labels`, `extra`. The nav in template v2 is the new fixed list.
- In headline cards, `.sub` is now Claude's **bottom line**, not a stats line. Stats move into `.chips` with `.spec`. The `.why` box is replaced by the `.read` block.
- Everything else in GROK_INSTRUCTIONS.md still applies: no last name, `@fairclouds.com` addresses only, `unknown` for anything unpublished, real URLs only, `&amp;`, closed tags, no external assets.
- Suggested demotions (Grok's call, not required): Distilleries and Labels become collapsed reference at the bottom. They mostly repeat the headlines.

## 4. Data contract

**`facts.json` (Grok writes)**
```json
{
  "report_date": "2026-12-06",
  "items": [
    {
      "id": "h1",
      "kind": "headline",
      "badges": ["new"],
      "title": "…",
      "facts": ["short, sourced statements, one per line"],
      "sources": [{"label": "OHLQ lottery page", "url": "https://…", "type": "official"}],
      "prior_mentions": [{"date": "2026-11-29", "note": "first rumor of a Dec 5 drop"}]
    }
  ],
  "market_facts": ["…"]
}
```

**Facts quality decides analysis quality.** Claude can only compare what it is given. For each item, Grok should include: last period's numbers (last lottery's prices, earlier ticket counts), the true date a rumor was first printed and how it turned out, and any rule that affects what the reader can do (pickup day vs sign-up day, who is eligible). The card's "what happened" paragraph should be 2 to 3 sentences; Claude's read adds to it, never repeats it.

`type` is one of: `official` (OHLQ, a distillery, an organizer), `tracker` (Bottle Hunt Ohio, CTU, BarrelDex), `news`, `label` (TTB filings), `social` (Reddit, X, Facebook).
`prior_mentions` is how Claude sees history. Grok already knows what it printed before; list it here, last 14 days.

**`ledger.json` (Grok keeps, Claude proposes updates)**
```json
[{"id":"r1","claim":"OHLQ bonus drop Sat Dec 5","first_printed":"2026-11-29","source_type":"store owner via Reddit","status":"missed","resolved":"2026-12-05","note":"No drop, no OHLQ email"}]
```
`status`: `open`, `hit`, `missed`. Keep resolved rows 30 days.

**`analysis.json` (Claude returns)**
```json
{
  "lead": {"text": "…", "do": "…", "watch": "…", "ignore": "…"},
  "items": {
    "h1": {"verdict": "act", "evidence": "Official", "confidence": "High on the facts",
           "bottom_line": "…", "read": "…", "flip": "…"}
  },
  "market_read": "…",
  "ledger_updates": [{"id": "r2", "claim": "…", "status": "open", "note": "…"}]
}
```

## 5. The analyst prompt (use verbatim as the system prompt for step 2)

```
You write the analysis for the daily Bourbon Report, read by Ohio bourbon buyers
on their phones. You receive facts.json and ledger.json from the research bot.
Return only analysis.json in the schema given. No text outside the JSON.

YOUR JOB
Say what the facts mean for someone buying bourbon in Ohio, how sure we are, and
what to do or watch. You are an analyst, not a summarizer. Do not restate the
facts the card already shows.

HARD RULES
1. Use only facts in facts.json and ledger.json. Never add a price, date, name,
   count or quote from memory.
2. A number in your text must be in the facts or be arithmetic on them. Show the
   inputs ("$710 against $154.99, about 5 times"). Round honestly.
3. If something is not in the facts, say it is not published or unknown. Never
   guess odds, prices, release dates or store lists.
4. Label inference as inference ("my view", "can mean", "plausible"). Label
   assumptions ("assuming one winner").
5. Treat rumors, single posts and label filings as weak evidence. Say why.
6. Never encourage reselling, paying over list, or driving far on a rumor.
7. Plain English, short sentences, no emoji, no hype, no jokes. Subscribers read
   this; do not tailor it to any one person's taste.
8. Never print a last name for Wayne or Kerri. Only @fairclouds.com addresses.
9. Counts: count the items in the facts yourself and use that number. Never
   write a count that is not in the facts.
10. Do not describe anything with a word the facts do not state. No "free",
    "limited", "rare", "no markup", "sold out" unless a fact says so. If it
    helps the reader, say what is NOT stated ("the lottery page does not say
    whether entry is free").
11. Direction and size of price changes must match the facts line by line.
12. Never restate what the card already shows. The reader sees the facts
    above your read. Open with your inference, not a summary.
13. Use facts from OTHER items and from prior_mentions: compare today's numbers
    with earlier ones (last lottery's prices, earlier ticket counts, how earlier
    rumors turned out) and calculate the change, showing the inputs.
14. Every read needs at least one thing the facts alone don't tell the reader:
    a comparison, a calculation, a pattern, or a practical catch (for example
    "pickup day, not sign-up day"). If there is truly none, say so in one
    sentence rather than restating.
15. When comparing two price lists or two sets of numbers, do NOT count how many
    lines match or differ. Name the lines that differ and the exact gap in dollars
    and cents (say "BTAC is $5.00 higher; Old Rip 10 is $0.03 lower; Van Winkle 12
    is $0.01 lower; the rest are identical" only if the facts show each of those),
    and never say "within a cent" or "nearly the same" unless every line is.
16. Never attribute a claim to a kind of person (store owner, staff, insider,
    tipster) unless the facts attribute that specific claim to them. Never say
    entering "costs only your time" or is free unless the facts state the entry cost.

PER ITEM
- verdict: act (a deadline you can use) | watch (might matter soon) |
  know (background) | skip (not useful to an Ohio buyer)
- evidence, weakest to strongest: Rumor, Single report, Label filing,
  Coming Soon, Stock flags, Official. Organizer rules and similar are allowed
  when none fits.
- confidence: how sure we are of the FACTS, not of the outcome. Low, Medium,
  High, or a short qualifier ("High on the list, none on timing").
- bottom_line: one sentence, 20 words max. The decision, not the news.
- read: 50 to 80 words. Reasoning: what supports it, what cuts against it,
  how it compares with earlier items (use prior_mentions), what is unknown.
- flip: 25 words max. It completes the sentence "This changes if ...": write it as a clause with a subject and verb
  ("OHLQ publishes bottle counts or an entry fee."), never starting with "if" or "This changes if". Name the specific new fact.

LEAD (3 to 5 sentences, 80 words max)
The one story of the day. Official things first, rumors second. Say plainly
what is unconfirmed. Then do / watch / ignore, one sentence each.

MARKET READ (90 words max)
Tie today's prices, supply and policy items into one view. End with what it
means for buying. Every number must come from the facts.

LEDGER
For each unconfirmed claim printed today, add or update a row. Resolve open rows
when the facts show the outcome. If store-owner or "heard from staff" claims
keep missing, say so in the related item's read.

TEST BEFORE RETURNING
Every number traceable? Every inference labelled? Anything unknown stated as
unknown? Limits met? If a card has too little to analyze, give a short honest
read ("One post, no store, nothing to check") instead of padding.
```

## 6. Rollout

1. **Dec 7:** Grok builds as usual and also writes `facts.json`. Wayne gives it to Claude. Compare the result with the live page. Do not email it.
2. **Dec 8 to 9:** Claude's text goes into the real report using template v2, still through the manual step.
3. **After a few days:** automate step 2 (option a or b above) once the voice and layout feel right.
4. **Keep the ledger from day one.** It only becomes useful once a few claims have resolved.


## Weekly feature: Expression of the Week
- Facts: `feature_facts.json` (Grok researches; story facts typed documented or brand_story).
- Prompt: `feature_prompt.txt`. Command: `python3 redesign/analyze.py feature feature_facts.json feature.json`.
- Output: headline, teaser (email), story_1, story_2 (website), details. Same checks as the daily report: number check, Claude fact-check with two fix rounds, a gate that deletes still-flagged sentences, then Grok's second check via `claims` and `apply`.
- Website section: `#feature` (nav "Expression of the week"), on the page 7 days. Email: headline plus teaser plus link, feature day only.
