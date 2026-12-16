# The Daily Dram: instructions for Grok

**Version 1.1 · goes with `redesign/report-template-v2.html`**

This adds one section, **The Daily Dram** (bourbon on YouTube), to the daily Bourbon Report. You do **not** research, write or judge anything for it. Claude builds the section each morning before your 8:00 AM run and saves it as a file. Your only job is to check that the file is fresh, paste it in unchanged, and report what you did.

Everything else in `GROK_INSTRUCTIONS.md`, `GROK_DROPS.md` and `ANALYST_HANDOFF.md` still applies.

---

## 1. What it is

- **The Daily Dram** recaps new videos (published in the last 48 hours) from bourbon YouTube channels, one collapsed card per channel.
- The recaps are spoiler-free on purpose: no proofs, ages, scores, verdicts, or which bottle was in a blind tasting. Do not add any. (Video titles are the channels' own and may name a bottle or age. That is fine.)
- Claude checks every bourbon channel it finds, so the list changes day to day. Some days it is short, and on a quiet day it is one sentence.

## 2. The files

| File | Who writes it | What you do with it |
|---|---|---|
| `redesign/youtube_section.html` | Claude, about 7:00 to 7:50 AM ET, committed to `main` | **Paste into the report** (section 3) |
| `youtube/human/YYYY-MM-DD.html` | Claude | Nothing. Dated archive. |
| `youtube/admin/latest.md` and `youtube/admin/YYYY-MM-DD.md` | Claude | **Do not publish.** Admin only. Do not put any of it on the page or in the email. |
| `youtube/data/YYYY-MM-DD.json` | Claude | Nothing now. It is reserved for a later crawl project. |

`redesign/youtube_section.html` has:
- Line 1: `<!-- youtube-date: YYYY-MM-DD -->`
- Then one `<section id="dram"> ... </section>` block that uses only classes already in the template.

## 3. Daily steps

1. At the start of your run, read `redesign/youtube_section.html` fresh from the repo's `main` branch. Do not reuse a copy from an earlier run.
2. **Freshness check.** Compare the date stamp with today's date in Eastern Time.
   - Same date and the file has a `<section id="dram">` block: **use it** (step 3).
   - Different date, missing file, empty file, or no section block: **skip it** (step 4).
3. **Use it.**
   - Copy everything from `<section id="dram">` to its closing `</section>`. Leave out the date-stamp line.
   - Paste it into the report **between `#industry` and `#labels`**.
   - Add `<a href="#dram">Daily Dram</a>` to the `<nav>` **between "Industry" and "Labels"** (use the exact visible nav text those two links have in the template).
4. **Skip it.** Leave out the section and the nav link entirely. Do not use yesterday's file. Do not write a placeholder. Nothing about it appears on the page.
5. **Email.** If the section was used, include only the text of the first paragraph inside `<div class="read">`, followed by one link: `https://bourbon.fairclouds.com/#dram`. Do not put the channel cards or recaps in the email. If the section was skipped, add nothing.
6. **Run summary.** In your summary to Wayne, add one line: `Dram: used (N channels, N videos)` or `Dram: skipped (reason: stale / missing / empty)`. Nothing about this goes on the page or in the email.
7. Do not commit anything for this section. Claude's task owns those files.

## 4. Quiet days

If there are no new bourbon videos, Claude still writes today's file with one short sentence in `<div class="read">` and no channel cards. That counts as a fresh file: **use it** like any other day. Do not treat it as empty.

## 5. Hard rules

1. **Never edit the section.** Do not change, shorten, reword, re-order, correct or add to any text, name, date, number or link in it. If you think something is wrong, paste it as is and say so in your run summary.
2. **Spoiler check (the only exception to rule 1).** Check the **recap paragraphs only**. Do not check video titles, channel names or links, which belong to the channels. If a recap paragraph states a proof, age, score, verdict, or which bottle was revealed in a blind tasting, do not paste the section. Skip it (step 4) and write `Dram: skipped (reason: possible spoiler)` in your run summary with the sentence in question. Do not fix it yourself.
3. **Do not research YouTube yourself for this section.** Do not search channels, watch or summarize videos, or write recaps. The file is the only source.
4. **Do not publish the admin report or any file under `youtube/`**. No links to them on the page or in the email.
5. **Do not edit the template's `<style>` or `<script>` blocks.** The section needs no new CSS.
6. Keep `id="dram"` and the nav link text `Daily Dram` exactly as written.
7. All other rules still apply: first names only (never the last name Harris), only `@fairclouds.com` addresses, no external scripts or assets, valid HTML with every tag closed.
8. If the section contains crude language, an email address, or a phone number, skip it and say so in the run summary.

## 6. Changes to your other rules

- Section ids are now: `read`, `today`, `headlines`, `ledger`, `drops`, `sightings`, `releases`, `calendar`, `lotteries`, `ohio`, `distilleries`, `prices`, `industry`, **`dram`**, `labels`, `extra`.
- The rule "never delete a section" does not apply to `dram`. It is present only when the file is fresh.
- Add these lines to the section 7 checklist in `GROK_INSTRUCTIONS.md`:
  - [ ] `dram` is present only if the file's date stamp is today (ET), and then it is unchanged from the file.
  - [ ] If `dram` is present, the nav has the `Daily Dram` link in the right place; if not, the link is absent too.
  - [ ] The date-stamp comment is not in the published page.
  - [ ] The email has the first paragraph of the section and the link, and no channel cards.
  - [ ] Nothing from `youtube/admin/` or `youtube/data/` is on the page or in the email.

## 7. Text to paste into Grok's daily task

> **The Daily Dram (required):** Follow `redesign/GROK_YOUTUBE.md` every run. Read `redesign/youtube_section.html` fresh. If its first-line date stamp is today (ET), paste its `<section id="dram">` block unchanged between the `industry` and `labels` sections and add the "Daily Dram" nav link; otherwise skip the section and the link. A short "no new videos" file is still valid. Never edit its text, never research YouTube yourself, and never publish anything from the `youtube/admin/` or `youtube/data/` folders. Check recap paragraphs only (not video titles): if a recap states a proof, age, score, verdict or a revealed blind-tasting bottle, skip the section and report the sentence. Email only the first paragraph of the section plus a link to `https://bourbon.fairclouds.com/#dram`. Put nothing about it on the page or in the email when it is skipped. Add one line to your run summary: "Dram: used (N channels, N videos)" or "Dram: skipped (reason)".

---

## 8. Trial (do this once, before going live)

Tell Grok:

> Read `redesign/GROK_YOUTUBE.md`. Do NOT publish or email anything. (1) Confirm you can read `redesign/youtube_section.html` and tell me the date stamp on its first line. (2) Build a trial copy of today's report with the section pasted in as the document says, and save it as `redesign/trial.html`, not as the live report. (3) Tell me whether the freshness check passed, and run the checklist in section 6. (4) Tell me what you would do if the stamp were yesterday's, and what you would do if a recap paragraph stated a bottle's proof.

Then check the trial page, and give Grok the section 7 text to go live.

## 9. Later (not now)

Claude also saves, for each channel, its official links (Patreon, Instagram, Facebook, X, Discord, merch) in `youtube/data/`. A later project will crawl those for news. Do nothing with them until Wayne gives you a separate instruction.
