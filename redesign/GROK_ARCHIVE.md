# Past reports archive: instructions for Grok

**Version 1.0**

The site now keeps a dated copy of every daily report at `/archive/`. Claude builds and updates the archive after your run. You do **not** create, edit or commit anything in `archive/`. Your only job is to keep one small link in the footer.

Everything else in `GROK_INSTRUCTIONS.md`, `ANALYST_HANDOFF.md` and `GROK_DROPS.md` still applies.

---

## 1. The footer change

The third footer line used to be:

```html
<p>Know someone who&#39;d like this? <a href="/subscribe/">Subscribe</a> · <a href="/unsubscribe/">Unsubscribe</a></p>
```

It is now:

```html
<p>Know someone who&#39;d like this? <a href="/subscribe/">Subscribe</a> · <a href="/unsubscribe/">Unsubscribe</a> · <a href="/archive/">Past reports</a></p>
```

- Use the new line on the web page **and** in the email footer (in the email, write the link as `https://bourbon.fairclouds.com/archive/`).
- Nothing else in the footer changes. The first two lines stay exactly as they are.
- This replaces the "keep these three lines" text in `GROK_INSTRUCTIONS.md` section 5 (Footer) from now on.

## 2. Hard rules

1. Do not add anything to the `<nav>`. The archive link lives only in the footer.
2. Do not create, edit, rename or delete anything under `archive/`. Claude's scheduled task owns it.
3. Keep publishing `index.html` and the PDFs in `reports/` exactly as you do now. The archive is built from them.
4. Publish the report before about 10:00 AM ET. The archive task runs at 10:30 AM ET and copies the page that is live then.
5. If you republish a day's report after 10:30 AM ET, tell Wayne. The archive keeps the copy that was live at 10:30 AM ET.

## 3. Checklist additions

Add these to the section 7 checklist:

- [ ] The footer's third line ends with the `Past reports` link, on the page and in the email.
- [ ] The nav has no archive link.

## 4. Text to paste into Grok's daily task

> **Past reports link (required):** Follow `redesign/GROK_ARCHIVE.md` every run. The third footer line of the page and of the email now ends with ` · <a href="/archive/">Past reports</a>` (full address `https://bourbon.fairclouds.com/archive/` in the email). Never touch the `archive/` folder. Publish the report before 10:00 AM ET.
