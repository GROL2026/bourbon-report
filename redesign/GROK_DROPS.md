# Todays Drops: instructions for Grok

**Version 1.0 · goes with `redesign/report-template-v2.html`**

This adds one section, **Todays Drops**, to the daily Bourbon Report. You do **not** research, write or calculate anything for it. Claude builds the section each morning before your 8:00 AM run and saves it as a file. Your only job is to check that the file is fresh, paste it in unchanged, and report what you did.

Everything else in `GROK_INSTRUCTIONS.md` and `ANALYST_HANDOFF.md` still applies.

---

## 1. What it is

- **Todays Drops** lists Ohio stores that community reports say get their allocated deliveries on today's weekday. The data comes from Bottle Hunt Ohio's Delivery Days page.
- Saturday has the longest list (about 190 stores). Other days are much shorter.
- It is community-reported, not official. The section already says so. Do not add or remove disclaimers.

## 2. The file

- Path: `redesign/drops_section.html`
- Written by Claude's scheduled task at about 7:20 AM ET, committed to the repo's `main` branch.
- Line 1 is a date stamp: `<!-- drops-date: YYYY-MM-DD -->`
- Then one `<section id="drops"> ... </section>` block. It uses only classes already in the template.

## 3. Daily steps

1. At the start of your run, read `redesign/drops_section.html` fresh from the repo. Do not reuse a copy from an earlier run.
2. **Freshness check.** Compare the date stamp with today's date in Eastern Time.
   - Same date and the file has a `<section id="drops">` block: **use it** (step 3).
   - Different date, missing file, empty file, or no section block: **skip it** (step 4).
3. **Use it.**
   - Copy everything from `<section id="drops">` to its closing `</section>`. Leave out the date-stamp line.
   - Paste it into the report **between `#ledger` and `#sightings`**.
   - Add `<a href="#drops">Drops</a>` to the `<nav>` **between "Rumor ledger" and "Sightings"**.
4. **Skip it.** Leave out the section and the nav link entirely. Do not use yesterday's file. Do not write a placeholder. Nothing about it appears on the page.
5. **Email.** If the section was used, include only the text of the first paragraph inside `<div class="read">`, followed by one link: `https://bourbon.fairclouds.com/#drops`. Do not put the store lists in the email. If the section was skipped, add nothing.
6. **Run summary.** In your summary to Wayne, add one line: `Drops: used (N stores)` or `Drops: skipped (reason: stale / missing / empty)`. Nothing about this goes on the page or in the email.
7. Do not commit anything for this section. Claude's task owns that file.

## 4. Hard rules

1. **Never edit the section.** Do not change, shorten, reword, re-order, correct or add to any text, store name, city, time, number or link in it. If you think something is wrong, paste it as is and say so in your run summary.
2. **Do not fetch Bottle Hunt Ohio yourself for this section** and do not build the list yourself. The file is the only source.
3. **Do not edit the template's `<style>` or `<script>` blocks.** The section needs no new CSS.
4. Keep `id="drops"` and the nav link text `Drops` exactly as written.
5. All other rules still apply: first names only (never the last name Harris), only `@fairclouds.com` addresses, no external scripts or assets, valid HTML with every tag closed.

## 5. Changes to your other rules

- Section ids are now: `read`, `today`, `headlines`, `ledger`, **`drops`**, `sightings`, `releases`, `calendar`, `lotteries`, `ohio`, `distilleries`, `prices`, `industry`, `labels`, `extra`.
- The rule "never delete a section" does not apply to `drops`. It is present only when the file is fresh.
- Add these lines to the section 7 checklist:
  - [ ] `drops` is present only if the file's date stamp is today (ET), and then it is unchanged from the file.
  - [ ] If `drops` is present, the nav has the `Drops` link in the right place; if not, the link is absent too.
  - [ ] The date-stamp comment is not in the published page.
  - [ ] The email has the first paragraph of the section and the link, and no store lists.

## 6. Text to paste into Grok's daily task

> **Todays Drops (required):** Follow `redesign/GROK_DROPS.md` every run. Read `redesign/drops_section.html` fresh. If its first-line date stamp is today (ET), paste its `<section id="drops">` block unchanged between the `ledger` and `sightings` sections and add the "Drops" nav link; otherwise skip the section and the link. Never edit its text and never build it yourself. Email only the first paragraph of the section plus a link to `https://bourbon.fairclouds.com/#drops`. Put nothing about it on the page or in the email when it is skipped. Add one line to your run summary: "Drops: used (N stores)" or "Drops: skipped (reason)".

---

## 7. Trial (do this once, before going live)

Tell Grok:

> Read `redesign/GROK_DROPS.md`. Do NOT publish or email anything. (1) Confirm you can read `redesign/drops_section.html` and tell me the date stamp on its first line. (2) Build a trial copy of today's report with the section pasted in as the document says, and save it as `redesign/trial.html`, not as the live report. (3) Tell me whether the freshness check passed, and run the checklist in section 5. (4) Tell me what you would do if the stamp were yesterday's.

Then check the trial page, and give Grok the section 6 text to go live.
