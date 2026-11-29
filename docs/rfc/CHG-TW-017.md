# CHG-TW-017 — GoatCounter no-JS traffic pixel and visits counter (DEV)

**Status:** DRAFT — not implemented, not reviewed, not merged, not deployed.
**Environment:** DEV — branch `rfc/CHG-TW-017`. This RFC is for later DEV work. Placing the pixel or the visible counter on the live site (tenderwatch.grokforum.site) is PROD and will need CAB plus a quoted owner GO later. This RFC does not write a CAB and does not ask the owner for a GO.
**Pre-change SHA (rollback base):** `ed5d59a0c412d31f9cbdc9ead3076af7dcd9942e` (`main` of GrokForum/tenderwatch-sa as of 29 Nov 2026, Africa/Johannesburg; CHG-TW-019 E&OE / corrections notice, squash of PR #28).
**Publish-target SHA (GrokForum/tenderwatch-site `main`, unchanged by this RFC):** `58e680027003db99de01e689308773ad6fba0251`.
**Date:** 24 Nov 2026 (Africa/Johannesburg); refreshed 29 Nov 2026.
**Repo:** https://github.com/GrokForum/tenderwatch-sa (PRIVATE, generator). Live host (unchanged by this RFC): https://tenderwatch.grokforum.site/  (published from GrokForum/tenderwatch-site).

**Why 017 is kept:** 015 and 016 are on `main` / remote branches; 018 (watch back-link) and 019 (E&OE, now on `main`) are also taken. **CHG-TW-017** was not found on `main` or remote branches and remains the free gap used by this draft.

The live site is **DRAFT, not indexed** (`noindex, nofollow` and `robots.txt` `Disallow: /`). This RFC must not change that.

**Revised 27 Nov 2026 (Africa/Johannesburg), local only, not pushed:** the owner named site code `grokforum` (pixel only); renumbered from 015/016.

**Revised 29 Nov 2026 (Africa/Johannesburg), local only, not pushed:** rebased onto current `main` `ed5d59a0`; confirmed 017 is still free; recorded that the account is verified and was tested (test path `/cavus-test`, to be purged before go-live); pixel and visible counter go on the **index page only**, with path `p=/tenderwatch/`; visible line is `visits nnn` from the public counter (t870u, t871u). This is not a CAB and not a live-pixel GO. DEV builds must not point at the production GoatCounter site until that is explicitly agreed. Reviews, CAB and a quoted PROD GO are still required before any live pixel or visible counter. Turning on "Allow adding visitor counts on your website" is an owner GO step at go-live.

## Goal

Add a cookie-free, JavaScript-free GoatCounter traffic pixel to the TenderWatch **home page only** (the register index), widen the shared CSP so the count image and the public counter image are allowed, show a discreet `visits nnn` line in or next to the footer on that same page, and update the privacy-page visitor sentence so it stays honest. Use the shared `grokforum` account and endpoint `https://grokforum.goatcounter.com/count`. No `count.js`.

## Official GoatCounter docs verified (24 Nov 2026, rechecked 29 Nov 2026)

Sources opened, not from memory:

- Pixel (no JavaScript): https://www.goatcounter.com/help/pixel
- Visitor counter (public count, SVG/HTML/PNG/JSON): https://www.goatcounter.com/help/visitor-counter
- Getting started (default is JavaScript): https://www.goatcounter.com/help
- Product / pricing: https://www.goatcounter.com/
- Privacy policy (8 June 2025): https://www.goatcounter.com/privacy
- GDPR notes: https://www.goatcounter.com/help/gdpr
- API sites (one account, many sites): https://www.goatcounter.com/help/api

### Markup (owner constraint: pixel only, no `count.js`)

Official no-JS tracker: a 1×1 GIF from `GET https://MYCODE.goatcounter.com/count`, for example:

```html
<img src="https://grokforum.goatcounter.com/count?p=/SITE-SLUG/" alt="">
```

The `p` query is the page path and must be set in the HTML source (the official pixel page says this explicitly). This RFC sets one path per site, `p=/<site-slug>/`, so the six sites can be told apart in the single `grokforum` GoatCounter account (owner decision 29 Nov 2026, t870u). Optional documented query keys (`t` title, `r` referrer, `s` screen size, `q` campaign, `e` event, `b` bot flag, `rnd` cache buster) are **not** required: the sites send `Referrer-Policy: no-referrer`, and screen size would need script. The distinguishing site slug is in the path.

If a Content-Security-Policy exists, official pixel docs require allowing the count image. This RFC also needs the public counter resource (see below), so `img-src` must allow the GoatCounter origin, not only the `/count` path, for example:

```
img-src 'self' https://grokforum.goatcounter.com
```

(CSP host/path syntax should follow official guidance for site code `grokforum`, widened enough for both `/count` and `/counter/…`.)

### Discrepancy with "image pixel, no script"

Official getting-started documents a JavaScript snippet (`count.js` from `gc.zgo.at`) as the default integration, and shows the pixel inside `<noscript>` only as a fallback when the script is also present. Official docs also fully document a standalone no-JS image pixel and a no-JS visitor-counter image/HTML. This RFC follows the owner constraint: **no GoatCounter script, no `gc.zgo.at`, no `count.js`.** A tiny first-party fetch of the official JSON counter is allowed only as the fallback described below, and never loads `count.js`.

### One account, several sites

One GoatCounter.com account covers all six watch sites, with the owner-named site code `grokforum` and endpoint `https://grokforum.goatcounter.com/count`. Separate per-site codes, if wanted later, need their own named change. Because the six sites share one code, each site's pixel uses `p=/<site-slug>/` rather than a bare `p=/`.

### Account status (29 Nov 2026)

The `grokforum` account exists, is verified, and was tested on 29 Nov 2026 (Africa/Johannesburg) with a test hit to path `/cavus-test`. That test path must be **purged from the GoatCounter site before go-live** so it does not pollute the public counts. This is not a CAB and not a GO to put the pixel or the visible counter on a live host. DEV builds must not point at the production GoatCounter site until that is explicitly agreed.

### Free plan

GoatCounter.com "is currently offered for free for reasonable public usage" (personal sites and small-to-medium use; not millions of pageviews a day). Donations are optional. Paying is **out of scope** and needs a later owner GO. The only contact named in the account and in these pages is `privacy@grokforum.site`. Never put the owner's personal mailbox in an RFC, the repo, or the GoatCounter account form.

### What the pixel causes GoatCounter to store (privacy / POPIA)

From the official privacy policy:

- No cookies, localStorage, or other storage in the visitor's browser.
- No IP address or full User-Agent stored in the database; those headers are used to derive aggregates (browser name/version, OS, country-level location, language).
- Counts are stored in separate aggregate tables per day or hour, not as a joinable person profile.
- To count repeat visits, site name + IP + User-Agent is held **in memory for up to 8 hours** and mapped to a random id; that mapping is not written to the database unless "collect individual pageviews" is on.
- "Collect individual pageviews" is **disabled by default** and must stay off.
- Hosted data is on Hetzner servers in Finland and Germany; the service is operated from Ireland. That is a cross-border transfer and must be disclosed on the privacy note.
- Sites may disable collecting some aggregates (for example screen size, which this pixel will not send anyway).

Account-side cookies (login / flash messages) apply only to people who sign in to GoatCounter.com, not to watch-site visitors.

### Visible 'visits nnn' counter (owner decision 29 Nov 2026, t871u)

On the same main page only, show a discreet visible count as the plain text `visits nnn`: cumulative since this site's GoatCounter launch, with no date and no per-period figures, in international grouping (for example `visits 1,234`). Place it small and low-contrast, in the footer or next to it.

Official visitor-counter docs (https://www.goatcounter.com/help/visitor-counter, rechecked 29 Nov 2026):

- The setting **"Allow adding visitor counts on your website"** must be turned on in the GoatCounter site settings. It defaults to off, to prevent unintentional leaking of data. Turning that setting on is an **owner GO step at go-live**, not a step this RFC takes.
- Direct URL: `https://grokforum.goatcounter.com/counter/[PATH].[EXT]` where `[PATH]` is the full path including the leading `/` (so a path `/watch/` is `/counter//watch/.svg` or `/counter/` + URL-encoded path), and `[EXT]` is `html`, `png`, `svg`, or `json`. The path must be **exactly** the same as the pixel `p=` value and as it later appears in the GoatCounter dashboard. A trailing-slash mismatch can 404.
- Do not pass `start` or `end` (those would make a per-period count). Do use `no_branding=1` if the official image/HTML is used, so "by GoatCounter" is omitted.
- JSON returns `{"count": "1,234", "count_unique": "1,234"}`. Official docs: `count` is the total as a formatted string with thousands separators; `count_unique` is backwards-compatible and identical, and must not be used for new code. There is no `total` key; `count` is the cumulative total the owner asked for.
- Official responses may be cached for up to four hours.
- The official SVG/HTML/PNG widget's default wording is "Views for this page" and its default size is 200×80 (200×60 with `no_branding`). That is not yet the owner's phrase `visits nnn`.

Implementation rule:

1. **Prefer no-JS.** If the official `/counter/<path>.svg` (or `.html`/`.png`) can be styled (`style=`, `no_branding=1`) to a small, low-contrast footer line that reads as `visits nnn` with international grouping, use that image or HTML and add no script.
2. **Otherwise**, a tiny first-party fetch of `https://grokforum.goatcounter.com/counter/` + `encodeURIComponent('/<site-slug>/')` + `.json`, display `visits ` plus the `count` field, and **hide the whole line** if the request fails, 404s, or returns an empty or unusable body. Never load `count.js` or `gc.zgo.at`.
3. **CSP impact.** For the no-JS image: widen `img-src` to `https://grokforum.goatcounter.com` (covers `/count` and `/counter/`). For the JSON fallback only: also allow `connect-src https://grokforum.goatcounter.com` and a tightly scoped `script-src` for a small same-origin or (only where a page already allows it) tightly limited inline snippet on the index page. If a script is required, any "no JavaScript" / "no scripts" sentence on the privacy or method page must be updated so it stays true. Sites that currently ship no JavaScript should use the no-JS image unless it cannot meet the wording.

Per-page counters on sub-pages are out of scope. Add them later only if the counts show a sub-page is popular, under a new RFC (t870u).


## GoatCounter site code and path

Owner-named site code (27 Nov 2026, Africa/Johannesburg): `grokforum`. Endpoint: `https://grokforum.goatcounter.com/count`.

This site's slug is `tenderwatch`. The only tracking path is:

`https://grokforum.goatcounter.com/count?p=/tenderwatch/`

The matching public-counter URL is:

`https://grokforum.goatcounter.com/counter//tenderwatch/.json`

Do **not** put a pixel or a visible counter on `/method/`, `/privacy/`, `404.html`, or any other sub-page.

## Scope — files that change (DEV)

| Path | Change |
|---|---|
| `tw/site.py` | Extend `CSP` (today: `default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`) so `img-src` also allows `https://grokforum.goatcounter.com`. If and only if the JSON fallback is used on the home page, also allow `connect-src https://grokforum.goatcounter.com` and a tightly scoped `script-src` for that snippet. In `page()`, add the no-JS pixel with `p=/tenderwatch/` and the `visits nnn` line **only when rendering the register home page**. Other pages may inherit the widened CSP but must not get the pixel or the visits line. Update the privacy-page visitor sentence (around the current "no cookies, no analytics, no trackers and no scripts" text) so it stays honest: no cookies, no forms, no accounts; this image pixel is used on the home page only; the visible `visits nnn` figure is the cumulative total for this site since launch; aggregates (browser, OS, country-level location, language, path counts); no IP in the GoatCounter database; 8-hour in-memory IP/User-Agent; individual pageviews off; public-counter setting used to display the total; hosting in Finland and Germany, operator in Ireland. Keep "no scripts" only if the no-JS widget is used; if the JSON fallback is required, qualify that sentence so it stays true. Contact remains `privacy@grokforum.site`. Do not add `count.js` (tests forbid a GoatCounter script). |
| `tests/test_site_build.py` | Keep `test_every_page_has_draft_noindex_privacy_csp` (noindex, DRAFT, privacy link, CSP present, no unexpected `<script>`, robots `Disallow: /`). Add assertions for the home-page pixel and visits line, their absence on method / privacy / 404, and the widened `img-src`. Update any wording assertion that required "no analytics". |
| `docs/rfc/CHG-TW-017.md` | This RFC. |
| `STATUS.md` | Implementation row when the code change is made. |

The later publish to GrokForum/tenderwatch-site (`index.html`, `404.html`, `method/index.html`, `privacy/index.html`) is PROD and is not done by this RFC. Do not hand-edit the public site repo as the lasting change.

## What stays

- `noindex, nofollow` and `robots.txt` `Disallow: /`.
- DRAFT banner, register content, masking and holds, method page, and the rest of the privacy page.
- No GoatCounter `count.js`, no `gc.zgo.at`. Public pages stay script-free unless the JSON fallback is required on the home page only, in which case the privacy wording must match.
- `Referrer-Policy: no-referrer`.
- Role contact `privacy@grokforum.site` only.
- The repo's private visibility; this RFC must not be copied to the public site repo in a form that would publish internal paths or private-tree notes beyond what the public site already shows.

## Out of scope

Implementation in this draft; review or merge; paying for GoatCounter; turning on "Allow adding visitor counts on your website" (go-live GO); purging the `/cavus-test` path (do that before go-live); DNS; live HTML edits; changing robots or indexing; making this private repo public; per-page counters on sub-pages (new RFC later, only if a sub-page is popular).

## POPIA / privacy

Same processing as the shared docs section. The public counter, once enabled, exposes the cumulative visit total for `p=/tenderwatch/`. The privacy page must not keep a bare "no analytics, no trackers" claim after the pixel is added. Leave individual pageviews off. popia-review on the built pages before publish (held rows and masking stay as they are). No personal mailbox, keys, or account ids in the RFC or the diff.

## robots / noindex

Unchanged. The site stays noindex with `Disallow: /`. The pixel still fires for human visitors and may be requested by crawlers (official bot-count caveat).

## Success proof (DEV)

- `tests/test_site_build.py` (and the usual test run) pass.
- The home page has one GoatCounter count `<img>` with `p=/tenderwatch/`, the `visits nnn` line (or official no-JS widget styled to that phrase; or a fetch that hides the line on failure), no `count.js`, and a CSP that allows the GoatCounter origin (and `connect-src` / a scoped script only if the JSON fallback is used).
- Method, privacy, and 404 pages have **no** count pixel and **no** visits line.
- Privacy page describes this home-page counter and the cumulative figure; noindex and `Disallow: /` unchanged.
- No secrets or personal mailbox in the diff. The public site code `grokforum` may appear.
- popia-review: PASS.

## Rollback

Rollback is git. Do not make `.bkp` files.

- Before merge: close the branch or pull request; `main` is unchanged.
- After merge, before publish: revert the merge commit on the code repo.
- After a PROD publish (only once CAB and a quoted owner GO exist): revert the publish commit in the site repo (and the generator commit if it would republish the pixel) to the pre-change SHA recorded above, or to the revert of the implementation commit, and republish that tree.

Success of a later rollback drill belongs in a CAB, which this RFC does not write.

## Seen, not touched

Unrelated dead code, register content, masking and holds, DRAFT banners, and indexing are left alone. This RFC does not change robots.txt or `noindex` / `index` metas. It does not turn on the public-counter setting, and it does not put keys, tokens, account ids, or any personal mailbox in the tree.

## Approval

| Role | Name | Commit approved | Date | Result |
|---|---|---|---|---|
| Author | (DEV implementation, later) | | | |
| Reviewer | | | | |
| Reviewer / Janus | | | | |
