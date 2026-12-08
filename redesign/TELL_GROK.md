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
> 1. Write `redesign/facts.json` and update `redesign/ledger.json`, following section 4 of `redesign/ANALYST_HANDOFF.md`. Put every fact you would print into `facts.json`, with its real URL and source type. List earlier mentions in `prior_mentions` (last 14 days).
> 2. Run: `python3 redesign/analyze.py redesign/facts.json redesign/ledger.json redesign/analysis.json`
> 3. If it exits 0, run the second check on `redesign/analysis.json` (the "SECOND CHECK" section at the bottom of `redesign/TELL_GROK.md`): `python3 redesign/analyze.py claims redesign/analysis.json redesign/claims.json`, check every sentence against `facts.json` and write `redesign/verdicts.json`, then `python3 redesign/analyze.py apply redesign/analysis.json redesign/verdicts.json`.
> 4. If both steps finish, build the HTML from `redesign/report-template-v2.html`. Copy Claude's text from `analysis.json` word for word into the matching blocks (today in brief, each headline's verdict, bottom line, read and "this changes if", and the price outlook). Apply `ledger_updates` to `ledger.json` and draw the Rumor ledger from it. Email each headline's bottom line and read under its title. Put nothing about the checks in the email or on the report page.
> 5. If `analyze.py` exits with any other code, or the second check cannot be completed, build from the v1 template with your usual "Why it matters" boxes, and say nothing about it on the page. Never publish Claude's text that has not passed the second check. The report must still go out on time.
> 6. Admin page: keep building `admin.html` exactly as you do now. Add one card to it, "Where Claude and Grok disagreed". After the second check, run `python3 redesign/admin_page.py --mode new --analyze-exit 0` (or `--mode fallback --analyze-exit N` when you used the v1 layout). It writes `redesign/admin_disagreements.html`. Insert that card into `admin.html` right before the "Report sections" card, replacing any older card with `id="claude-grok-disagreements"`. Put nothing about the checks in the email or on the report page. Do not commit `claims.json`, `verdicts.json` or `redesign/admin_disagreements.html`.
> 7. Your friendly opening line stays yours. Keep it a greeting and a tone-setter: no prices, dates, counts, store names, rumors or other bourbon facts in it, because nobody checks it. It goes above "Today in brief" on the page and at the top of the email, as it does now.
> 8. Never write, edit or shorten Claude's analysis text, and never print or commit the API key. Follow every other rule in `GROK_INSTRUCTIONS.md` (first names only, `@fairclouds.com` addresses only, real URLs only, `unknown` for anything unpublished, `&amp;`, closed tags, no external assets), using the section ids and headline changes in `ANALYST_HANDOFF.md` section 3. Run the checklist before publishing. Publish to the same place and filename as before.

---

## If something goes wrong
- Grok can't run Python or reach the API: tell me exactly what it said. The fix is a GitHub Action that runs `analyze.py` after Grok commits `facts.json`.
- Exit code 1 every day: send me Grok's printed error lines. Common causes are a missing key, a spend limit hit, or a `facts.json` missing an item id.
- Warnings like "number 4,521 not in facts": normal when Claude does arithmetic (for example "5 times"). Worth a look only if the number isn't derivable.

---

## SECOND CHECK (Grok verifies Claude) — add to the daily run after analyze.py exits 0

1. `python3 redesign/analyze.py claims analysis.json claims.json`
2. Check EVERY sentence in claims.json against facts.json (and the source pages if needed). Write verdicts.json:
   `[{"id":"c0","ok":true},{"id":"c7","ok":false,"reason":"one short line"}]`
   Mark ok:false when a sentence states anything the facts do not support: a count, price, date, name, who said it,
   what a list does or does not contain, or what something costs. Mark ok:true only when you can point to the fact.
   Opinions labelled "my view" or "likely" are ok if the facts they rest on are right. When unsure, mark false.
   Do not rewrite sentences.
3. `python3 redesign/analyze.py apply analysis.json verdicts.json` (deletes the false ones; prints a GATE2 line).
4. Build the HTML from the updated analysis.json. Put nothing about the checks in the email or on the page; mention the GATE and GATE2 results only in your own run summary to Wayne.

---

## MESSAGE 3: weekly "Expression of the Week" (give this when ready to start the feature)

> Grok, we are adding a weekly feature: one bourbon expression, with the STORY behind it as the focus. Pull `redesign/` and add this to the daily task. Everything else stays.
>
> **Which expression:** Wayne gives the list for the rest of 2026. Use the next unused one each week, on the feature day (default: Sunday). Keep the list and the date each one ran in `redesign/feature_list.json` (commit it).
>
> **On feature day, before building the report:**
> 1. Research the expression and write `redesign/feature_facts.json`:
>    `{"expression": "...", "producer": "...", "report_date": "YYYY-MM-DD", "facts": [{"id": "f1", "type": "documented|brand_story|review|retail", "text": "one fact, one sentence, with any date or number it rests on", "url": "real source URL"}], "details": {"tasting_notes": "...", "proof": "...", "availability": "...", "price": "... (with the date it was reported)"}, "image": {"url": "...", "credit": "...", "source_page": "..."}}`
> 2. The story is the point. Gather at least 5 story facts from at least 2 different sources: where the name or idea came from, who made the choices, what is unusual about it. Mark each fact `documented` (a dated record, press release or reporting) or `brand_story` (the producer's own telling or a legend). Never present a legend as documented. If you cannot find enough sourced story, say so and pick nothing; do not pad.
> 3. Tasting notes must come from a named reviewer or the producer, and say which. Proof, availability and price come from the producer, OHLQ or a retailer, with the date. Use `unknown` for anything you cannot find.
> 4. Image: use the producer's own press or product image, with credit and a link to the page it came from. If there is no usable image, leave `image` out.
> 5. Run: `python3 redesign/analyze.py feature redesign/feature_facts.json redesign/feature.json`. Exit 0 = use it. Any other exit = skip the feature this week and say nothing on the page.
> 6. Run the same second check as the daily report, on the feature: `python3 redesign/analyze.py claims redesign/feature.json redesign/feature_claims.json`, check every sentence against `feature_facts.json` and the source pages, write `redesign/feature_verdicts.json` in the same format, then `python3 redesign/analyze.py apply redesign/feature.json redesign/feature_verdicts.json`. If `story_1` or `teaser` ends up empty, skip the feature.
> 7. Build the section from the `#feature` block in `report-template-v2.html`. Paste headline, story_1, story_2 and details word for word. Never write, edit or shorten Claude's text.
>
> **Where it goes:**
> - **Website:** the full feature (picture, headline, story, details, sources) stays on the page for 7 days, from feature day through the following Saturday, then the next week's replaces it. Other days keep the section as it is.
> - **Email:** on feature day only, add a short block after your greeting: the headline, then the teaser from `feature.json` word for word, then a link "Read the full story" to `https://bourbon.fairclouds.com/#feature`. Do not add the story to the email. Do not put the image in the email unless the producer's image link allows hotlinking.
> - **Admin page:** show the feature's disagreements in the existing "Where Claude and Grok disagreed" card, labeled "Expression of the Week", the same way as the daily report.
> - **No feature that week:** remove the `#feature` section and its nav link.
