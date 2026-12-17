# Everything to tell Grok

## Before you talk to Grok (you, 5 minutes)
1. Create an API key in the Claude Console and set a monthly spend limit on it. Add it to Grok's secret store as `ANTHROPIC_API_KEY`. Do not paste it into chat or the repo.
2. Put these 5 files in the repo's `redesign/` folder (next to the existing `report-template.html` and `GROK_INSTRUCTIONS.md`):
   `analyze.py`, `analyst_prompt.txt`, `report-template-v2.html`, `ANALYST_HANDOFF.md`, `TELL_GROK.md`
   If Grok can't see files you add yourself, attach them in the chat with it.

---

## MESSAGE 1: set up (give this to Grok once)

> Grok, we are adding a Claude analysis step to the Bourbon Report. Your research, sources, email and accuracy rules do not change. Please do this setup now, and do NOT email or publish anything yet.
>
> 1. Read `redesign/ANALYST_HANDOFF.md` completely. Sections 3 and 4 matter most.
> 2. Confirm in your reply: (a) you can run `python3`, (b) you can reach `https://api.anthropic.com` (any HTTP response, even an error, proves it), (c) the secret `ANTHROPIC_API_KEY` is available to your runs. If any is no, say which and stop.
> 3. Do a trial run for today's report. Do your normal research. Write `redesign/facts.json` and `redesign/ledger.json` as described in section 4. Run `python3 redesign/analyze.py redesign/facts.json redesign/ledger.json redesign/analysis.json`.
> 4. Tell me the exit code and any warnings it printed. If it exited 0, build a trial HTML page from `redesign/report-template-v2.html`, pasting Claude's text from `analysis.json` word for word. Save it as `redesign/trial.html`, not as the live report.
> 5. Run the checklist in `GROK_INSTRUCTIONS.md` section 7, using the v2 section ids from `ANALYST_HANDOFF.md` section 3. Report anything that failed.
>
> Never write, edit or shorten Claude's analysis text. Never print or save the API key.

---

## MESSAGE 2: go live (give this after the trial looks right to you)

> Grok, the trial worked. From now on, replace the old "Layout (required)" paragraph in the daily task with the text below. Everything else in the daily task stays.
>
> **Analysis and layout (required):** Do all research, sourcing and accuracy checks exactly as before. Then:
> 1. Write `redesign/facts.json` and update `redesign/ledger.json`, following section 4 of `redesign/ANALYST_HANDOFF.md`. Put every fact you would print into `facts.json`, with its real URL and source type. List earlier mentions in `prior_mentions` (last 14 days). Claude can only use what is in `facts.json`, so put in everything you found: every price, date, prize count and every event for each date (releases, signings, engravings, lotteries, drops). Give each fact its own source link. If two sources differ (for example an email with no price and a release page with one), record them as two facts. Time-stamp every count that changes (unsold, remaining, entries) with the time you read it. For each product, record where it is sold (online, Ohio retail, out of state, unknown) and the source.
> 2. Run: `python3 redesign/analyze.py redesign/facts.json redesign/ledger.json redesign/analysis.json`
> 3. If it exits 0, run the second check on `redesign/analysis.json` (the "SECOND CHECK" section at the bottom of `redesign/TELL_GROK.md`), including its revise round.
> 4. If the second check finishes, build the HTML from `redesign/report-template-v2.html`. Copy Claude's text from `analysis.json` word for word into the matching blocks (today in brief, each headline's verdict, bottom line, read and "this changes if", and the price outlook). Apply `ledger_updates` to `ledger.json` and draw the Rumor ledger from it. Email each headline's bottom line and read under its title. Put nothing about the checks in the email or on the report page.
> 5. If `analyze.py` exits with any other code, or the second check cannot be completed, build from the v1 template with your usual "Why it matters" boxes, and say nothing about it on the page. Never publish Claude's text that has not passed the second check. The report must still go out on time.
> 6. Admin page: keep building `admin.html` exactly as you do now. Add one card to it, "Where Claude and Grok disagreed". After the second check, run `python3 redesign/admin_page.py --mode new --analyze-exit 0 --status "<REVISE line>" --status "<GATE line>" --status "<GATE2 line>"` (or `--mode fallback --analyze-exit N` when you used the v1 layout). For each `--status`, paste the line the script printed, or a short note such as `REVISE: not run`. It writes `redesign/admin_disagreements.html`. Insert that card into `admin.html` right before the "Report sections" card, replacing any older card with `id="claude-grok-disagreements"`. Put nothing about the checks in the email or on the report page. Do not commit `claims.json`, `verdicts.json`, `verdicts_round1.json`, `analysis_before_revise.json`, `facts_revised.json` or `redesign/admin_disagreements.html`.
> 7. Your friendly opening line stays yours. Keep it a greeting and a tone-setter: no prices, dates, counts, store names, rumors or other bourbon facts in it, because nobody checks it. It goes above "Today in brief" on the page and at the top of the email, as it does now.
> 8. Never write, edit or shorten Claude's analysis text, and never print or commit the API key. Follow every other rule in `GROK_INSTRUCTIONS.md` (first names only, `@fairclouds.com` addresses only, real URLs only, `unknown` for anything unpublished, `&amp;`, closed tags, no external assets), using the section ids and headline changes in `ANALYST_HANDOFF.md` section 3. Run the checklist before publishing. Publish to the same place and filename as before.

---

## If something goes wrong
- Grok can't run Python or reach the API: tell me exactly what it said. The fix is a GitHub Action that runs `analyze.py` after Grok commits `facts.json`.
- Exit code 1 every day: send me Grok's printed error lines. Common causes are a missing key, a spend limit hit, or a `facts.json` missing an item id.
- Warnings like "number 4,521 not in facts": normal when Claude does arithmetic (for example "5 times"). Worth a look only if the number isn't derivable.

---

## SECOND CHECK (Grok verifies Claude) — add to the daily run after analyze.py exits 0

1. `python3 redesign/analyze.py claims redesign/analysis.json redesign/claims.json`
2. Check EVERY sentence in claims.json against facts.json AND the source pages. Write verdicts.json:
   `[{"id":"c0","ok":true},
     {"id":"c7","ok":false,"kind":"wrong","reason":"one short line","correct_fact":"the right fact","source_url":"link that shows it"},
     {"id":"c9","ok":false,"kind":"incomplete","reason":"what is left out","correct_fact":"the missing fact","source_url":"link"},
     {"id":"c12","ok":false,"kind":"cannot_verify","reason":"what you checked"}]`
   - `ok:true` only when you can point to the fact that supports the sentence. Opinions labelled "my view" or "likely" are ok if the facts they rest on are right.
   - `kind` is `wrong` (a fact contradicts it), `incomplete` (true but leaves something out, for example "the only event" when there is another) or `cannot_verify` (you could not confirm it; say what you checked).
   - For `wrong` and `incomplete`, give `correct_fact` and `source_url`. An objection with no link is treated as cannot_verify.
   - Do not object to a sentence just because it is not in facts.json. If you know it from a source page, give the fact and link.
   - Do not rewrite the sentence. Claude rewrites it.
3. Copy `redesign/verdicts.json` to `redesign/verdicts_round1.json` (the admin card needs it), then run `python3 redesign/revise.py redesign/facts.json redesign/analysis.json redesign/verdicts.json`. Keep the line it prints.
   - Exit 0: Claude rewrote the objected sentences. Go to step 4.
   - Exit 1: nothing was changed. Go to step 5 with the same verdicts.json.
4. Run steps 1 and 2 once more on the revised `analysis.json` (new claims.json, new verdicts.json). Do not run revise again and do not overwrite `verdicts_round1.json`.
5. `python3 redesign/analyze.py apply redesign/analysis.json redesign/verdicts.json` (deletes any sentence still marked false; prints a GATE2 line). Keep that line, and keep the GATE line `analyze.py` printed in the first run.
6. Build the HTML from the updated analysis.json. Put nothing about the checks in the email or on the page. Pass the REVISE, GATE and GATE2 lines to `admin_page.py` with `--status` (Message 2, step 6) so they appear on the admin card only.
