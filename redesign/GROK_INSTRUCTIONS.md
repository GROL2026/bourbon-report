# Bourbon Report: Layout Instructions for Grok

**Version 1.0 · goes with `redesign/report-template.html`**

These instructions change **how the daily Bourbon Report looks**. They do **not** change what you research, which sources you check, or your rules about accuracy, sign-ins and "unknown". Keep doing all of that exactly as before. Only the HTML you produce at the end changes.

---

## 1. The short version

1. Each run, open `redesign/report-template.html` from this repository.
2. Copy it exactly: everything in `<head>`, the whole `<style>` block, the `<script>` at the bottom, every class name and every section `id`.
3. Replace the **example content** (it's from the Nov 29, 2026 report) with today's findings, following the marker comments:
   - `<!-- REPEAT: name -->` … `<!-- /REPEAT -->` marks one item. Copy that block once per item you have. Example items after the `/REPEAT` marker use the same pattern; replace or delete them.
   - `<!-- FILL: what -->` means "replace the text right after this comment."
4. Publish the result to the same place, with the same filename, as you do today.
5. Run the checklist in section 7 before publishing.

---

## 2. Hard rules (never break these)

1. **Do not edit the `<style>` block or the `<script>` block.** Not one character. The phone and computer layouts both depend on it.
2. **Do not rename, add or remove class names or section ids.** Use only the classes shown in the template.
3. **Do not add external scripts, stylesheets, images or iframes.** The only external links allowed are the Google Fonts stylesheet and the one GoatCounter visit-counter `<script data-goatcounter=...>` line already in `<head>`. Keep that counter line exactly as it is in the template; never remove it.
4. **Keep the 11 sections in this order**, with these ids:
   `today` → `headlines` → `sightings` → `releases` → `calendar` → `lotteries` → `ohio` → `distilleries` → `prices` → `industry` → `labels` → `extra`
   (`today` is the "Next 7 Days" box; it is not numbered.) Never delete a section. If a section has nothing today, keep its heading and put `<p class="note">Nothing new today.</p>` in place of its list.
5. **Do not change the navigation links** in `<nav>`. They are fixed.
6. **Escape special characters** in all text: `&` → `&amp;`, `<` → `&lt;`, `>` → `&gt;`. Straight quotes are fine.
7. **Every link must be a real URL you actually visited or got from a source.** Never invent a link.
8. **Anything not published reads `unknown`.** Never guess a price, proof, age or date.
9. Remove the marker comments' example content entirely. **No Nov 29 example item may remain** in today's report unless it is still true and you checked it today (then mark it Carried over).
10. The file must be valid HTML: every tag you open, you close.
11. **Never print the last name Harris on the report.** Credit and “prepared for” lines use first names only (Wayne, or Wayne &amp; Kerri). The printed contact address is `webmaster@fairclouds.com`, including `mailto:` links. Every email address printed on the report, the PDF, the email body or footer, or the subscribe/unsubscribe pages must be an `@fairclouds.com` address. Do not print `3527@live.com`, `wayne.a.harris@gmail.com`, or any other non-fairclouds address.

---

## 3. Badges used everywhere

| Badge | HTML | When to use |
|---|---|---|
| New | `<span class="pill new">New</span>` | First time this item appears in any of our reports |
| Carried over | `<span class="pill old">Carried over</span>` | Reported in an earlier report and still relevant |
| Unconfirmed | `<span class="pill rumor">Unconfirmed</span>` | Rumors, secondhand claims, label approvals with no announcement |

Put the New/Carried over badge at the **start** of a headline title, release maker line, or bullet. An item can have both Carried over and Unconfirmed.

---

## 4. The page header and top of page

| Where | What to fill |
|---|---|
| `<title>` | `Bourbon Report – Weekday, Month D, YYYY` |
| `.brand .date` | Short form: `Sun Nov 29 · 8:21 AM` (generation time, ET) |
| `.side-extra` | `Prepared for Wayne &amp; Kerri. Sightings window: since [start of window].` |
| `.meta` paragraph | Full date, `Generated H:MM AM ET`, sightings window. Leave the two badge explanations as they are. |

Leave the Expand all / Collapse all buttons alone.

---

## 5. Section by section

### Next 7 Days (`#today`)

The most important box on the page. Someone should get the day's essentials in 10 seconds.

- **3 to 7 items**, soonest first. Pull them from everything else in the report: deadlines, drops, Ohio releases worth watching, anything time-sensitive for an Ohio buyer.
- Each item:
  ```html
  <li><span class="when">Wed<br>Dec 2</span><span>One or two plain sentences.</span></li>
  ```
- The `.when` tag holds a short time label on two lines, joined by `<br>`: `Today<br>noon`, `Mon<br>11:59 CT`, `Sat<br>Dec 5`. For items with no date, use `Watch`.
- Add the class `urgent` (`<span class="when urgent">`) **only** when the deadline or event is within 48 hours of the report time.
- Bold (`<b>`) the bottle name when the item is about one bottle.
- Add the Unconfirmed pill inside the sentence for rumors.
- Update the four numbers in `.counts`: headlines (and how many new), store reports in Sightings, releases, lotteries.

### 1. Top headlines (`#headlines`)

- **5 to 8 headlines**, most important first. Ohio news ranks highest.
- Only the **first** headline has the `open` attribute. All others are closed.
- Each headline:
  - `.title`: badge, then a plain-English headline under about 100 characters.
  - `.sub`: one short line of key facts (proof, price, date). Under about 90 characters. Use ` · ` between facts.
  - `.body` paragraph: what happened, with names, times and numbers. 2–4 sentences.
  - `.why`: starts with `<b>Why it matters:</b>` then 1–2 sentences aimed at an Ohio buyer. Use it on every headline where there is a real reason; leave it out rather than pad it.
  - `.src`: one `<a>` per source, with a short label as the link text (site or account name). Don't write "Sources:"; the page adds that label.
- Update the span in `.sec-head`: `N headlines · N new`.

### 2. Ohio sightings (`#sightings`)

- Update the `.sec-head` span: `Since [day time] · N store reports`.
- Keep the note line `What people said they saw, not official OHLQ inventory.`
- **Regions, always in this order:** Northeast, Central, Southwest, Northwest, Southeast, Nearby out of state, Statewide / store not named.
- **Always include all five Ohio regions.** If an Ohio region has no reports, keep its box and use exactly:
  ```html
  <div class="stop empty">No Southeast Ohio reports in the window.</div>
  ```
  (change the region name). Leave out "Nearby out of state" and "Statewide / store not named" entirely when they have nothing.
- Region header: `<span>N reports</span>` (use "1 report" for one).
- Each store:
  ```html
  <div class="stop">
    <div class="stop-h"><b>Store name · City</b><time>Sat 9:10a</time></div>
    <div class="chips"><span class="chip">Bottle</span><span class="chip">Bottle</span></div>
    <span class="by">Who posted it · short quote or detail</span>
  </div>
  ```
  - `<time>`: day + time, short: `Sat 9:10a`, `Sun 4:18p`.
  - One `<span class="chip">` per bottle. Short names: `EHT Small Batch`, `Weller SR`, `Eagle Rare 10`, `Woodford Master's Coll.`
  - `.by`: source and any useful detail (line length, "multiples", a short quote). Add `<span class="pill old">Carried over</span>` at the end if the sighting was already reported.
- Several stores in one city with the same flags may share one `.stop`, as in the Cleveland example.
- After the regions: one `<p class="note">` on data quality (how fresh stock-check flags are, emoji shorthand), then a `.src` row of links.

### 3. New releases (`#releases`)

- Order: **available in Ohio first**, then everything else, newest first within each group.
- Each release card:
  ```html
  <div class="rel">
    <div class="rel-top">
      <div><div class="maker">BADGE Distillery · Parent or place</div><div class="name">Full product name</div></div>
      <div class="price"><div class="amt">$39.99</div><div class="lbl">OHLQ</div></div>
    </div>
    <div class="chips"><span class="spec proof">125 proof</span><span class="spec">375 ml</span><span class="spec">Wheated</span></div>
    <p class="desc">One or two short facts.</p>
    <div class="rel-foot"><span>Release date · Where sold</span><span class="oh-yes">● In Ohio: Coming Soon</span></div>
  </div>
  ```
- **Price:** show the Ohio (OHLQ) price if known, with label `OHLQ`. Otherwise MSRP with label `MSRP`, or `Distillery shop`, `Gift shop`, `Tasting room`. If no price is published, `<div class="amt">?</div><div class="lbl">Unknown</div>`.
- **Spec chips**, in this order, only the ones that are known: proof (always first, class `spec proof`; write `100 proof · BiB` for bottled-in-bond), age (`10 yr`), size (`750 ml`), mash bill or style (`Wheated`, `High-rye`), barrel or finish (`Cognac barrel finish`). If proof is unknown, use `<span class="spec proof">Proof unknown</span>`.
- **`.desc`** is optional: mash bill detail, bottle count, notes. Leave the line out if there's nothing useful.
- **Ohio status**, last span of `.rel-foot`, exactly one of:
  - `<span class="oh-yes">● In Ohio: Coming Soon</span>` (or `In Ohio: on shelves`, `In Ohio: Ohio distillery`, `In Ohio: OHLQ exclusive`)
  - `<span class="oh-no">In Ohio: no</span>`
  - `<span class="oh-unk">In Ohio: unknown</span>`
- After the cards: one `.src` row with every source used in the section.
- Update `.sec-head` span: `N releases · OHLQ = Ohio state price`.

### 4. Next 30 Days (`#calendar`)

- Covers today through today + 30 days. Update the `.sec-head` span with the range and entry count.
- **One `.day` block per date**, in date order. Several events on one date share one `<ul>`.
- Today's block gets the class `is-today`: `<div class="day is-today">`.
- Date column: `<small>Weekday (3 letters)</small><strong>Day number</strong><em>Month (3 letters)</em>`.
- Each event:
  ```html
  <li>What happens, with time and price<span class="w">Where · who can take part</span></li>
  ```
  Put a New or Unconfirmed pill at the start when it applies. Don't mark every event Carried over; the calendar only shows New and Unconfirmed.
- Items with a month but no day go in one final block: `<small>Dec</small><strong>—</strong><em>No day</em>`.
- Drop dates that have passed.

### 5. Lotteries & raffles (`#lotteries`)

- Order: **soonest deadline first.** The OHLQ (Ohio) lottery card always goes last when nothing is open, first when one is open.
- Each lottery:
  ```html
  <div class="lot">
    <div class="lot-h"><b>Lottery name</b><span class="ohio y">Ohio: yes</span></div>
    <p class="bot">Bottles offered</p>
    <p class="dl">Closes <b>Mon Nov 30, 11:59 PM CT</b> · how to enter · pickup</p>
  </div>
  ```
- **Ohio pill** (can Ohio residents enter?):
  - `ohio y` → `Ohio: yes` (add a few words if needed: `Ohio: yes, in person`, `Ohio: yes, KY pickup`)
  - `ohio n` → `Ohio: no`
  - `ohio u` → `Ohio: unknown` or `Ohio: check rules`
  - For the OHLQ card with nothing open: `<span class="ohio n">None open</span>`
- `.dl` always puts the **key deadline in bold**, using the verb that fits: `Closes`, `Draws`, `Sales close`, `Open`, `Pickup`.
- After the cards: a `<p class="note">` listing lotteries dropped as closed, then the `.src` row.

### 6. OHLQ & Ohio news (`#ohio`)

- One collapsed card per topic group. Use these groups when they have items, in this order: **Weekend allocated release**, **Bonus / holiday drop**, **OHLQ exclusives &amp; Single Barrel Saturday**, **OHLQ Coming Soon**, **OHLQ lottery status**, **Just across the border**, **Ohio law &amp; pricing**. Add another group only if something doesn't fit.
- Card `.sub`: the single most useful fact in the group, or the item count.
- Inside: a `<ul>` with one `<li>` per item, each starting with a badge and ending with an inline source link.
- Update the `.sec-head` span with the total item count.

### 7. Distillery roundup (`#distilleries`)

- One collapsed card per producer, Ohio-relevant producers first.
- `.title` = producer name. `.sub` = the headline fact. `.body` = one short paragraph, plus an optional `.src` row.

### 8. Prices & market (`#prices`), 9. Industry news (`#industry`), 10. Label approvals & rumors (`#labels`)

- Same collapsed-card pattern: badge + topic in `.title`, the key numbers in `.sub`, details and sources in `.body`.
- Prices: secondary sales, auction bids (say "bids, not sales"), OHLQ markdowns, Ohio list prices to know. Keep the closing `<p class="note">` about MSRP changes and sources.
- Labels: keep the warning note at the top of the section exactly as is. Ohio labels first.

### 11. Anything else worth knowing (`#extra`)

This is **your open section**. Use it for anything useful to an Ohio bourbon buyer that doesn't fit elsewhere: a trend you noticed, a buying tip, a store policy change, an event, a warning about scams or forced bundles, a pattern across sources.

- **0 to 5 items**, same collapsed-card pattern as headlines (badge, title, sub, body, optional `.why`, `.src`).
- Same accuracy rules as everywhere else: real sources, nothing invented, opinions labelled as such.
- If you have nothing, replace the whole `<div class="list two">` with `<p class="note">Nothing extra today.</p>`. Don't pad.


### Footer

Keep these three lines. Do not add the last name Harris. Every printed email must be an `@fairclouds.com` address. The printed contact address is `webmaster@fairclouds.com` (including the `mailto:` link). Never print `3527@live.com` or `wayne.a.harris@gmail.com`.

```html
<p>These reports are hand-crafted every day by Wayne with the help of Grok Bot.</p>
<p>Feedback and suggestions are always welcome: <a href="mailto:webmaster@fairclouds.com">webmaster@fairclouds.com</a></p>
<p><a href="/subscribe/">Subscribe</a> · <a href="/unsubscribe/">Unsubscribe</a></p>
```

---

## 6. Writing style

- Plain English, short sentences. Write for someone reading on a phone in a store parking lot.
- Lead with the fact the reader needs: bottle, price, place, time.
- Prices with `$` and cents for Ohio prices (`$39.99`). Proof as a number (`125 proof`). Times in ET unless the source gives another zone; then say it (`CT`, `CST`).
- Use the ` · ` separator (space, middle dot, space) between short facts in `.sub`, `.w`, `.by` and `.rel-foot`.
- No emoji in the report text.

---

## 7. Checklist before publishing

Go through every line. Fix anything that fails, then publish.

- [ ] `<style>` and `<script>` blocks are identical to the template.
- [ ] All 12 section ids are present, in order (`today` plus the 11 numbered sections). There is no `behind` section any more; do not add one.
- [ ] Title, header date, `.side-extra` and `.meta` show **today's** date and time.
- [ ] No leftover Nov 29 example content (search for "Nov 29" and "November 29": only today's dates should appear).
- [ ] "Next 7 Days" has 3–7 items, soonest first; `urgent` only on items within 48 hours.
- [ ] Counts in "Next 7 Days" and every `.sec-head` span match the number of items actually shown.
- [ ] Only the first headline has `open`.
- [ ] All five Ohio regions are present in Sightings; empty ones use the `stop empty` line.
- [ ] Every release has a price (or `?` / `Unknown`), proof first in the chips, and exactly one Ohio status.
- [ ] Every lottery has an Ohio pill and a bold deadline; sorted soonest first.
- [ ] Calendar has one block per date, in order, today marked `is-today`, no past dates.
- [ ] Every rumor or unconfirmed claim has the Unconfirmed pill.
- [ ] Every `<a href>` is a real URL from today's research.
- [ ] All `&` in text are written `&amp;`.
- [ ] Every opened tag is closed (`details`, `summary`, `div`, `ul`, `li`, `p`, `span`).
- [ ] Footer and `.side-extra` credit Wayne (and Kerri) by first name only — never the last name Harris — and the printed contact address is webmaster@fairclouds.com. Every printed email is an @fairclouds.com address.

---

## 8. Text to paste into Grok's daily task

Paste this at the end of the existing daily task, replacing any old instructions about HTML layout or formatting:

> **Layout (required):** Build the HTML report from the template at `redesign/report-template.html` in this repository, following every rule in `redesign/GROK_INSTRUCTIONS.md`. Read both files fresh at the start of each run. Copy the template's `<head>`, `<style>` and `<script>` exactly and don't change any class names or section ids. Replace all of the template's Nov 29, 2026 example content with today's findings. Keep the same research, sources, accuracy rules and "unknown" policy you use now. Publish to the same place and filename as before. Run the checklist in section 7 of the instructions before publishing.
