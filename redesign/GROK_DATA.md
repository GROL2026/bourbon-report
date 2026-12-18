# Daily data file: instructions for Grok

**Version 1.1 · Dec 2026** (1.1: name rule tightened, `batch` on new releases, `retail` price kind)

Each run, besides the HTML page and the email, write one JSON file with the facts the report already prints. The collection app (collection.fairclouds.com) reads this file to tell Wayne and Kerri when a bottle on their wishlist was seen, released or put in a lottery.

Nothing on the page or in the email changes. Everything in `GROK_INSTRUCTIONS.md`, `ANALYST_HANDOFF.md`, `GROK_DROPS.md` and `GROK_YOUTUBE.md` still applies.

---

## 1. The files

| File | What it is |
|---|---|
| `data/today.json` | Today's data. Overwrite it every run. |
| `data/YYYY-MM-DD.json` | The same content, saved under today's date (ET). Never edit an older dated file. |
| `redesign/check_data.py` | Checker. Run it before committing (section 3). |

Commit the two data files in their **own commit, after the report is published and the email is sent**. Never in the same commit as the report. Do not link to them from the page or the email.

## 2. What goes in it

Only facts that are on today's published page. **Do no new research for this file.** If the page doesn't have it, the file doesn't have it.

The values below are examples of the format only, not facts.

```json
{
  "schema": "bourbon-report-data/1",
  "report_date": "2026-12-18",
  "generated_et": "2026-12-18T08:20:00-05:00",
  "sightings": [
    {
      "store": "Joe D's Beverage & Deli",
      "city": "North Royalton",
      "region": "Northeast",
      "seen_at": "2026-12-18T07:11:00-05:00",
      "bottles": [
        {"name": "Stagg", "batch": "26E"},
        {"name": "Colonel E.H. Taylor Small Batch", "batch": null},
        {"name": "Blanton's Single Barrel", "batch": null}
      ],
      "source_type": "photo",
      "source_url": "https://...",
      "carried_over": false
    }
  ],
  "events": [
    {
      "type": "ohlq_release",
      "title": "OHLQ Old Forester release",
      "date": "2026-12-19",
      "time_et": "09:00",
      "deadline": null,
      "bottles": ["Full product name"],
      "limit": "1 per customer per transaction",
      "ohio_eligible": "yes",
      "status": "official",
      "source_url": "https://..."
    }
  ],
  "new_releases": [
    {
      "producer": "Distillery name",
      "name": "Full product name as on the label",
      "proof": 125.0,
      "age_years": null,
      "size_ml": 750,
      "batch": null,
      "style": "Wheated",
      "price": 39.99,
      "price_type": "OHLQ",
      "release_date": "2026-12-12",
      "in_ohio": "coming_soon",
      "source_url": "https://..."
    }
  ],
  "label_filings": [
    {"brand": "Brand", "name": "Product name", "approved_date": "2026-12-16", "ttb_id": null, "ohio_related": false, "source_url": "https://..."}
  ],
  "prices": [
    {"bottle": "Full product name", "price": 154.99, "kind": "ohlq_list", "date": "2026-12-18", "source_url": "https://..."}
  ],
  "rumors": [
    {"id": "r4", "claim": "same words as the Rumor ledger", "first_printed": "2026-12-10", "status": "open"}
  ],
  "featured_expression": null,
  "missing": []
}
```

### Field rules

- **Bottle names: full name as printed on the label**, not the page's short chip text, everywhere in the file (sightings, `events.bottles`, new releases, prices). Expand a short name **only when it always means one product**: `EHT Small Batch` becomes `Colonel E.H. Taylor Small Batch`; `Weller SR` becomes `W.L. Weller Special Reserve`; `Pappy 23` becomes `Pappy Van Winkle's Family Reserve 23 Year`.
- **Never add a detail the source didn't state.** If a short name could mean more than one product, keep the source's words: `Blanton's` stays `Blanton's` (it could be Original Single Barrel, Gold or Straight from the Barrel); `Eagle Rare` with no age stays `Eagle Rare`. Do not borrow a detail from another item or headline. The collection app does the matching.
- Put a batch or barrel code in `batch` (sightings and new releases), not in the name.
- **Unknown = `null`.** Never guess a price, proof, date, time or code. Same "unknown" policy as the page.
- **Numbers are numbers** (`39.99`, not `"$39.99"`). Proof is proof, not ABV.
- **Dates** are `YYYY-MM-DD`. **Times** are Eastern: `seen_at` and `generated_et` as full timestamps with the offset, `time_et` as `HH:MM` (24-hour).
- **Every row has a real `source_url`**, the same link the page uses. No row without one.
- **`carried_over`**: `true` only when the page marks the sighting as carried over; otherwise `false`.
- **Sighting times** with only a weekday on the page: use the most recent date with that weekday, Eastern time.
- **`region`**: one of `Northeast`, `Central`, `Southwest`, `Northwest`, `Southeast`, `Out of state`, `Statewide`.
- **`source_type`** (sightings): `photo`, `stock_flag` (Bottle Hunt Ohio or OHLQ inventory flag), `post` (someone's written report), `other`.
- **No people.** Do not put posters' names, handles or quotes in the file. Store names are fine.
- **`events.type`**: `ohlq_release`, `lottery`, `raffle`, `store_event`, `distillery_release`, `other`. `deadline` is when entry closes (full timestamp), or `null`.
- **`ohio_eligible`**: `yes`, `no`, `unknown`. **`status`**: `official` or `unconfirmed`.
- **`in_ohio`**: `on_shelves`, `coming_soon`, `ohio_exclusive`, `ohio_distillery`, `no`, `unknown`.
- **`price_type`**: `OHLQ`, `MSRP`, `Distillery shop`, `Retail`, or `null` when the price is unknown.
- **`prices.kind`**: `ohlq_list`, `ohlq_markdown`, `msrp`, `retail` (a store's shelf price), `secondary_sale`, `auction_bid`. Label auction bids as `auction_bid`, never as a sale. If the page doesn't say which kind a price is, leave the price out.
- **`rumors`**: only `open` rows from the Rumor ledger, same `id` and words.
- **`featured_expression`**: on days the Weekly Featured Expression runs, `{"name": "...", "date": "YYYY-MM-DD", "url": "https://bourbon.fairclouds.com/#..."}`. Otherwise `null`.
- **`missing`**: names of any part you could not fill today because the source was down (for example `["sightings"]`). An empty list means everything was checked. An empty array with nothing in `missing` means "checked, nothing found".
- Store drops (Today's Drops) are **not** in this file. Claude's drops task handles that data.

## 3. Daily steps

1. Build, check, publish and email the report exactly as now. **Finish all of that first.**
2. Only then, from the published page's facts, write `data/today.json` following section 2.
3. Run: `python3 redesign/check_data.py data/today.json`
4. Exit code 0: copy the file to `data/YYYY-MM-DD.json` (today, ET). Commit **only** those two files, in a separate commit named `Data YYYY-MM-DD`.
5. Any other exit code: fix what it printed and run it again, once. Still failing: **do not commit either data file**. Leave yesterday's `today.json` alone.
6. **The report never waits for this file and is never changed by it.** If anything here goes wrong, stop the data step; the report is already out.
7. Run summary: add one line, `Data: written (N sightings, N events, N releases, N labels, N prices)` or `Data: not written (reason)`.

## 4. Hard rules

1. Nothing in the file that isn't on today's page.
2. Never change the page, the email, `index.html`, `admin.html`, the archive or any template because of this file. The data commit touches only `data/today.json` and `data/YYYY-MM-DD.json`.
3. No names or handles of people, no email addresses, no phone numbers.
4. Valid JSON only: double quotes, no comments, no trailing commas.
5. Don't rename keys or add keys. If something doesn't fit, leave it out and mention it in the run summary.

## 5. Text to paste into Grok's daily task

> **Data file (required, after the report is published and emailed):** Follow `redesign/GROK_DATA.md` every run. Do this step last, only after the report is published and the email is sent. From the published page only (no new research), write `data/today.json` in the schema in section 2: full bottle names as on the label everywhere (expand a short name only when it always means one product; never add an age, expression or other detail the source didn't state), sightings, events (releases, lotteries, raffles), new releases, label filings, prices, open rumors, and the featured expression on Wednesdays. Unknown values are `null`; every row has its real source link; no people's names or handles. Run `python3 redesign/check_data.py data/today.json`. If it passes, copy it to `data/YYYY-MM-DD.json` and commit only those two files in a separate commit named "Data YYYY-MM-DD". If it fails twice, commit nothing. Never change the report, the email, `index.html`, `admin.html`, the archive or any template for this step. Add one line to your run summary: "Data: written (counts)" or "Data: not written (reason)".

## 6. Trial (once, before going live)

> Read `redesign/GROK_DATA.md`. Do NOT publish, email or commit anything. (1) From today's published report, write `redesign/trial_data.json` following section 2. (2) Run `python3 redesign/check_data.py redesign/trial_data.json` and tell me the exact output and exit code. (3) List any facts on today's page that you couldn't fit in the schema. (4) Show me how you wrote the bottle names for three of today's sightings, short page name next to full name.
