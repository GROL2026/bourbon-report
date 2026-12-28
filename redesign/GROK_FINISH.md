# Finish step: Claude's final edit, new format, then send

**Version 4.2 · Dec 28, 2026** (4.2: "No news today" is set by code, dates in older rumors can be corrected, a brief row can carry two tags. 4.1: edit limit raised to 250 and never silent, printed source addresses cleaned automatically, Claude can now fix tags in lists). This replaces how the report is laid out, published and emailed. Your research, sources, accuracy rules, analysis step and second check do not change.

**The old layout must never be published or emailed again.** You write a draft. Claude edits it and builds the web page, the PDF and the email. You check Claude's changes, then publish and send.

## Every morning

1. **Research, `facts.json`, `analyze.py`, second check:** exactly as now.
2. **Build the draft** from `redesign/report-template-v3.html`, exactly as you build the page now, with Drops, the Daily Dram, extra facts and the Wednesday feature. Save it as **`redesign/draft.html`**. Do not write to `index.html` and do not commit the draft.
   - Always use the v3 template, even when `analyze.py` fails. In that case put your own "Why it matters" text in the headline cards. Never use the v1 or v2 template.
3. **Run the finish step** from the repo root:
   `python3 redesign/v4/finish.py redesign/draft.html`
   It takes a few minutes. It uses the `ANTHROPIC_API_KEY` you already have.
4. **Read the exit code:**
   | Code | Meaning | What to do |
   |---|---|---|
   | 0 | Built, with Claude's edit | Go to step 5 |
   | 2 | Built in the new format, but Claude's edit was not available | Skip step 5, go to step 6 |
   | 1 | Nothing usable | Fix what it printed and run it once more. If it still fails, publish and email nothing, and tell Wayne right away with the lines it printed |
5. **Check Claude's changes.** Read `redesign/v4/out/check_these.txt`. Compare every numbered change and every front-page item with your facts. If any is wrong, veto it by number or name and rebuild:
   `python3 redesign/v4/finish.py redesign/draft.html --reject 3,7,hero`
   Give all vetoes in one command. Do not rewrite Claude's text yourself.
6. **Publish** (one commit, message `Report YYYY-MM-DD`, as now):
   - `redesign/v4/out/index.html` -> `index.html`
   - `redesign/v4/out/report.pdf` -> `reports/Bourbon-Report-YYYY-MM-DD.pdf` and `reports/latest.pdf`
   - If `report.pdf` was not made, print `redesign/v4/out/print.html` to PDF the way you make PDFs now (Letter, backgrounds on).
   - Do not change these files in any way.
7. **Confirm the site is live** with today's date and the new logo. The email uses pictures from the site, so this comes before sending.
8. **Email** the same readers, from the same address, with the same subject style as now:
   - HTML body: `redesign/v4/out/email.html`. Plain-text body: `redesign/v4/out/email.txt`.
   - In both, replace `{{UNSUBSCRIBE_URL}}` with that reader's own unsubscribe link. **Never send an email that still contains `{{`.**
   - Change nothing else. The greeting is already in it. Do not add the Drops or Daily Dram paragraphs yourself; they are already in it.
9. **Admin page:** as now, plus insert `redesign/v4/out/admin_edit_card.html` right before the "Report sections" card, replacing any older card with `id="claude-final-edit"`.
10. **Data file:** as now, last, from the published page.

## Rules
- Do not edit anything in `redesign/v4/` or `assets/v4/`. Do not commit `redesign/draft.html` or `redesign/v4/out/`.
- Never print or commit the API key.
- ACT needs a posted deadline an Ohio reader can use. Otherwise WATCH, everywhere the item appears.
- In the rumor ledger, the code adds "No news today." to every open rumor unless its note contains today's date. So when a rumor **does** have news, start its note with the date, for example "Dec 29: OHLQ listed it at $64.99." Adding that date is the one change you may make to a ledger note Claude wrote. Otherwise leave the note short; do not write that nothing was found.
- `finish.py` prints a line that starts "rumor ledger:" and names the rumors that show news today. Check that list against your facts.
- No notes about our own process on the page: no Gmail, "signed in", "read this morning", "our facts" or "the excerpt".
- Where older files disagree with this one (layout, email body, v1 fallback), this file wins.

## Test run (do this first)
Do not publish, commit or email readers.
1. Save today's report as `redesign/draft.html` (copy the current `index.html` if it is still in the old v3 layout).
2. Run step 3. Report the exit code, the `FINISH:` line and any `WARN` lines.
3. Do step 5 and say which changes you would veto, if any.
4. Send **one** test email, to Wayne's own record-copy address only, using step 8. Attach `report.pdf`, for this test only.
5. Confirm you can do each of these: run the script, reach api.anthropic.com, make or find the PDF, and fill in the unsubscribe link.
Then stop and wait for Wayne to say "go live".
