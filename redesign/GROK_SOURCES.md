# Extra facts: instructions for Grok

**Version 1.1 · goes with `redesign/report-template-v3.html`**

Each morning Claude checks a short list of extra sources and saves what it found in one file. You do **not** check those sources yourself. Your job: see that the file is fresh, add its facts to your own, check them like any other fact, and say what you did.

Everything in `GROK_INSTRUCTIONS.md`, `ANALYST_HANDOFF.md`, `GROK_DROPS.md`, `GROK_YOUTUBE.md` and `GROK_DATA.md` still applies. The report keeps its 8 sections. This adds no section.

---

## 1. The file

- Path: `redesign/extra_facts.json`
- Written by Claude's scheduled task at about 6:40 AM ET, committed to `main`.
- `date` is the freshness stamp (Eastern date).
- `items` holds the facts. An empty `items` list on a fresh file is normal: it means nothing new was found.
- `source_log`, `seen` and `previous_report_check` are Claude's own notes. Ignore them.

Each item has:

| Field | Meaning |
|---|---|
| `id` | Starts with `x-`. Keep it. |
| `topic` | `release`, `price_guide`, `auction`, `event` or `law` |
| `section` | Where it belongs: `releases`, `briefly`, `week` or `ledger` |
| `facts` | Short sourced statements |
| `not_stated` | What the source does not say. Print these as `unknown`, or leave them out. Never fill them in. |
| `sources` | Label, link and type, the same shape as `facts.json` |
| `first_seen` | The day Claude first found it. Items stay in the file for 3 days. |

## 2. Daily steps

1. At the start of your run, read `redesign/extra_facts.json` fresh from `main`. Do not reuse an earlier copy.
2. **Freshness check.** If `date` is today (ET), go on. If it is another date, or the file is missing or broken, skip it and use nothing from it.
3. **Remove repeats.** If a past report already printed the item and nothing changed, leave it out.
4. **Check each remaining item.** Open its link. If you can confirm the facts, use them. If you cannot open the page or it says something else, leave the item out and note it in your run summary. If the page's own words do not state one detail (for example, only a link hints at it), leave that detail out and tell Wayne, so Claude can correct the file.
5. **Add the items to `redesign/facts.json`** before you run `analyze.py`, with the same facts, links and source types. Keep the `x-` id. You decide `kind` and badges by your usual rules.
6. If your own research disagrees with an item, record both facts with both links.
7. Print each item in the section it names. An item becomes a headline only if it earns it under your normal rules.
8. Your second check covers these facts too, the same as all the others.
9. **The 8:00 AM report never waits for this file.**

## 3. Price rules

- `price_guide` items are a **guide's estimate**, not a sale. Always say "price guide estimate" and give the guide's "Updated" month.
- `auction` items are **hammer prices**. Say "hammer price". Do not call them the price a buyer paid in total.
- Never put a `price_guide` item in `data/today.json`. It is not one of the allowed price kinds.
- Never copy a price guide's table. Use only the bottles in the file.

## 4. Sources you must not use

Do not open, quote or link to these, in any part of the report:

| Site | Why |
|---|---|
| `whiskyfindr.com` | Its terms ban bots and using its prices in a newsletter |
| `eventbrite.com` | Its terms prohibit scraping |
| `thedailypour.com` | Its terms ban automated crawling |
| `old.media-azi.md` | Unreliable; looks auto-generated |
| `onlydrams.app` | Calendar was months out of date when checked |

## 5. Sources that are blocked or down

- Try each source once. If it refuses, skip it. **Never use a mirror, a proxy, a cached copy or any other way around a block.**
- r/OhioLiquor: if Reddit refuses, use Bottle Hunt Ohio and the Facebook groups you can already read.
- Chasing the Unicorn: if it refuses 3 days in a row, tell Wayne so he can write to them.
- On the admin page, show the last date each failing source worked.

## 6. Admin page

- **Never print the name of the account used to read Facebook or Instagram.** Write only `Facebook (read-only)` or `Instagram (read-only)`.
- Add one line to the "Pipeline status" card: `Extra facts: used N of N` or `Extra facts: skipped (reason)`.
- Nothing about this file or these checks goes on the report page or in the email.

## 7. Run summary

Add one line for Wayne: `Extra facts: used N of N (left out: id and reason)` or `Extra facts: skipped (stale / missing / broken)`.

Do not commit or change `redesign/extra_facts.json` or this document. Claude's task owns them.

---

## 8. Text for the daily task (only after Wayne approves the trial)

> **Extra facts (required):** Follow `redesign/GROK_SOURCES.md` every run. Read `redesign/extra_facts.json` fresh. If its `date` is today (ET), remove repeats, confirm each remaining item at its link, and add the confirmed items to `redesign/facts.json` before running `analyze.py`. Otherwise skip the file. Print each item in the section it names. Follow the price rules, the list of sources not to use, and the admin page rules in that document. Never let this delay the 8:00 AM report. Add one line to your run summary: "Extra facts: used N of N" or "Extra facts: skipped (reason)".
