# GoatCounter no-JS traffic pixel and official no-JS SVG badge (DEV)

**Status:** DRAFT — not implemented, not reviewed, not merged, not deployed.
**Environment:** DEV — branch no-JavaScript visitor counter branch. This RFC is for later DEV work. Placing the pixel or the visible counter on the live site (tenderwatch.grokforum.site) is PROD and will need change-control board plus an explicit authorisation later. This RFC does not write a change-control board and does not ask the owner for an authorisation.
**Pre-change SHA (rollback base):** `c060fcd87a4af2da3d6845a00c9f3d9a371cb891` (`main` of GrokForum/tenderwatch-sa as of 2 Dec 2026, Africa/Johannesburg; licence: PolyForm Noncommercial (code) + CC BY-NC-SA (data/text)).
**Publish-target SHA (GrokForum/tenderwatch-site `main`, unchanged by this RFC):** `f9b97b2efa41e728aafe1b09d0ff2d50d82e9445` (publish of watch-network footer link/corrections notice E&OE notice and Watch back-link from tenderwatch-sa `c060fcd8`).
**Date:** 24 Nov 2026 (Africa/Johannesburg); refreshed 29 Nov 2026, again later that day, 30 Nov 2026, and 2 Dec 2026.
**Repo:** https://github.com/GrokForum/tenderwatch-sa (PRIVATE, generator). Live host (unchanged by this RFC): https://tenderwatch.grokforum.site/  (published from GrokForum/tenderwatch-site).

**Why 017 is kept:** 015 and 016 are on `main` / remote branches; 018 (watch back-link) and 019 (E&OE) are also on `main`, followed by the 2 Dec 2026 licence commit. **no-JavaScript visitor counter** was not found on `main` or remote branches and remains the free gap used by this draft.

The live site is **DRAFT, not indexed** (`noindex, nofollow` and `robots.txt` `Disallow: /`). This RFC must not change that.

**Revised 27 Nov 2026 (Africa/Johannesburg), DEV revision at that time:** the owner named site code `grokforum` (pixel only); renumbered from 015/016.

**Revised 29 Nov 2026 (Africa/Johannesburg), DEV revision at that time:** rebased onto current `main` `ed5d59a0`; confirmed that this visitor-counter change had no earlier record; recorded that the account is verified and was tested (test path `/visitor-counter-test`, to be purged before go-live); pixel and visible counter go on the **index page only**, with path `p=/tenderwatch/`; visible line is `visits nnn` from the public counter. This is not a change-control board and not a live-pixel authorisation. DEV builds must not point at the production GoatCounter site until that is explicitly agreed. Reviews, change-control board and a quoted PROD authorisation are still required before any live pixel or visible counter. Turning on "Allow adding visitor counts on your website" is an explicit authorisation step at go-live.

**Revised 29 Nov 2026, later the same day (Africa/Johannesburg), DEV revision at that time (t873; independent check follow-up):** the visible counter is GoatCounter's official no-JS `.svg` badge via a plain `<img>`, with GoatCounter's own wording ("Views for this page"); the previously proposed `visits nnn` line and any JSON fetch are dropped. "No JavaScript is used" stays true. Exact CSP is `img-src` plus `https://grokforum.goatcounter.com` only (no `script-src`, `connect-src`, or `frame-src`). Purging `/visitor-counter-test` is an explicit authorisation step at go-live, like the public-counter setting. The privacy or method page must say the visible badge is fetched from GoatCounter on each home-page view. The badge must not be published until the public-counter setting is on (the image cannot hide a 403). Jekyll/Pages exposure is recorded below, and is fixed in this branch where a `_config.yml` exclude is the safe fix.

**Revised 30 Nov 2026 (Africa/Johannesburg), DEV revision at that time:** the owner confirmed that `privacy@grokforum.site` may be published as the contact on every watch site, so a privacy or method page (and the footer) may name it. Rollback must remove the visible badge if GoatCounter's "Allow adding visitor counts on your website" setting is ever turned off.

**Revised 2 Dec 2026 (Africa/Johannesburg), DEV revision at that time:** forward-merged onto current `main` `c060fcd8` (licence commit). Pre-change SHA and tenderwatch-site publish-target SHA (`f9b97b2e`) refreshed. The visitor-counter change had no earlier record at that time. Privacy contact remains `privacy@grokforum.site`. This is still not a change-control board and not a live-pixel authorisation.

## Goal

Add a cookie-free, JavaScript-free GoatCounter traffic pixel to the TenderWatch **home page only** (the register index), widen the shared CSP so `img-src` allows the count pixel and the official SVG badge, show that discreet official "Views for this page" badge in or next to the footer on that same page, and update the privacy-page visitor sentence so it stays honest (including that the visible badge is fetched from GoatCounter on each home-page view). Use the shared `grokforum` account and endpoint `https://grokforum.goatcounter.com/count`. No `count.js`, no JSON fetch, and no JavaScript. "No scripts" wording stays true.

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

The `p` query is the page path and must be set in the HTML source (the official pixel page says this explicitly). This RFC sets one path per site, `p=/<site-slug>/`, so the six sites can be told apart in the single `grokforum` GoatCounter account (recorded decision 29 Nov 2026). Optional documented query keys (`t` title, `r` referrer, `s` screen size, `q` campaign, `e` event, `b` bot flag, `rnd` cache buster) are **not** required: the sites send `Referrer-Policy: no-referrer`, and screen size would need script. The distinguishing site slug is in the path.

If a Content-Security-Policy exists, it must allow both the count pixel and the official SVG badge as images from the GoatCounter origin. **Exact CSP rule:** add `https://grokforum.goatcounter.com` to `img-src` only. Do **not** add `script-src`, `connect-src`, or `frame-src` for GoatCounter. The full existing CSP string for this site, with that origin added to `img-src`, is given in Scope.

### Discrepancy with "image pixel, no script"

Official getting-started documents a JavaScript snippet (`count.js` from `gc.zgo.at`) as the default integration, and shows the pixel inside `<noscript>` only as a fallback when the script is also present. Official docs also fully document a standalone no-JS image pixel and a no-JS visitor-counter SVG, PNG, or HTML widget. This RFC follows the recorded decision of 29 Nov 2026: **no GoatCounter script, no `gc.zgo.at`, no `count.js`, no JSON fetch, and no JavaScript at all for this feature.** "No JavaScript is used" (or the site's equivalent wording) stays true.

### One account, several sites

One GoatCounter.com account covers all six watch sites, with the owner-named site code `grokforum` and endpoint `https://grokforum.goatcounter.com/count`. Separate per-site codes, if wanted later, need their own named change. Because the six sites share one code, each site's pixel uses `p=/<site-slug>/` rather than a bare `p=/`.

### Account status (29 Nov 2026)

The `grokforum` account exists, is verified, and was tested on 29 Nov 2026 (Africa/Johannesburg) with a test hit to path `/visitor-counter-test`. Purging that test path from the GoatCounter site, so it does not pollute the public counts, is an **explicit authorisation step at go-live**, like turning on "Allow adding visitor counts on your website". This RFC does not take that step. This is not a change-control board and not an authorisation to put the pixel or the visible badge on a live host. DEV builds must not point at the production GoatCounter site until that is explicitly agreed.

### Free plan

GoatCounter.com "is currently offered for free for reasonable public usage" (personal sites and small-to-medium use; not millions of pageviews a day). Donations are optional. Paying is **out of scope** and needs a later explicit authorisation. The only contact named in the account and in these pages is `privacy@grokforum.site`. Never put the owner's personal mailbox in an RFC, the repo, or the GoatCounter account form.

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

### Visible official SVG badge (recorded decision 29 Nov 2026, t873, which replaces the earlier proposed `visits nnn` wording)

On the same main page only, show GoatCounter's official no-JS counter **SVG badge**, with GoatCounter's own wording ("Views for this page"). Place it small and low-contrast, in the footer or next to it. `no_branding=1` and the documented `style=` query may be used to keep it discreet (official default size is 200×80, or 200×60 with `no_branding`). Do not pass `start` or `end` (those would make a per-period count).

Use a plain `<img>` pointing at the `.svg` URL. Do **not** use the official HTML widget (typically an iframe, which would need `frame-src`), and do not use `.png` or `.json`. There is no JSON fetch and no JavaScript.

Example markup (the path must be exactly the pixel `p=` value, including the leading `/`):

```html
<img src="https://grokforum.goatcounter.com/counter//tenderwatch/.svg?no_branding=1" alt="Views for this page">
```

So `p=/tenderwatch/` becomes `/counter//tenderwatch/.svg`. A trailing-slash mismatch can 404. Official docs: https://www.goatcounter.com/help/visitor-counter (rechecked 29 Nov 2026). Official responses may be cached for up to four hours.

The setting **"Allow adding visitor counts on your website"** defaults to off, to prevent unintentional leaking of data.

**Go-live ordering** (explicit authorisation steps; this RFC does not take them):

1. Explicit authorisation to turn on "Allow adding visitor counts on your website". The SVG badge is an `<img>` and cannot hide a 403; **do not publish the visible badge until this setting is on**.
2. Explicit authorisation to purge the `/visitor-counter-test` test path from the GoatCounter site, so it does not pollute the public counts.
3. change-control board plus a quoted PROD authorisation to place the pixel and the visible badge on the live host.

The home page ships the pixel and the badge together, so neither is published until steps 1 and 3 are done.

**CSP (exact):** `img-src` adds `https://grokforum.goatcounter.com`, which covers both `/count` (pixel) and `/counter/…` (SVG badge). No `script-src`, `connect-src`, or `frame-src` is added for GoatCounter.

The privacy page (or, where the site has no privacy page, the method page) must say that the visible badge is fetched from GoatCounter on each home-page view.

Per-page counters on sub-pages are out of scope. Add them later only if the counts show a sub-page is popular, under a new RFC.



## GoatCounter site code and path

Owner-named site code (27 Nov 2026, Africa/Johannesburg): `grokforum`. Endpoint: `https://grokforum.goatcounter.com/count`.

This site's slug is `tenderwatch`. The only tracking path is:

`https://grokforum.goatcounter.com/count?p=/tenderwatch/`

The matching public-counter URL is:

`https://grokforum.goatcounter.com/counter//tenderwatch/.svg?no_branding=1`

Do **not** put a pixel or a visible badge on `/method/`, `/privacy/`, `404.html`, or any other sub-page.

## Scope — files that change (DEV)

| Path | Change |
|---|---|
| `tw/site.py` | Set `CSP` to exactly `default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data: https://grokforum.goatcounter.com; base-uri 'none'; form-action 'none'; frame-ancestors 'none'` (today it is the same string with `img-src 'self' data:` only). Keep existing `frame-ancestors 'none'` (it is not `frame-src`). Do not add `script-src`, `connect-src`, or `frame-src`. In `page()`, add the no-JS pixel with `p=/tenderwatch/` and the official SVG badge as a plain `<img src="https://grokforum.goatcounter.com/counter//tenderwatch/.svg?no_branding=1" alt="Views for this page">` (optional discreet `style=`) **only when rendering the register home page**. Other pages may inherit the widened `img-src` but must not get the pixel or the badge. Update the privacy-page visitor sentence (around the current "no cookies, no analytics, no trackers and no scripts" text) so it stays honest: no cookies, no scripts, no forms, no accounts; this image pixel and official SVG badge are used on the home page only; the visible badge is fetched from GoatCounter on each home-page view; aggregates (browser, OS, country-level location, language, path counts); no IP in the GoatCounter database; 8-hour in-memory IP/User-Agent; individual pageviews off; public-counter setting used to display the badge; hosting in Finland and Germany, operator in Ireland. Contact remains `privacy@grokforum.site`. Do not add `count.js` (tests forbid a script). |
| `tests/test_site_build.py` | Keep `test_every_page_has_draft_noindex_privacy_csp` (noindex, DRAFT, privacy link, CSP present, no unexpected `<script>`, robots `Disallow: /`). Add assertions for the home-page pixel and official SVG badge, their absence on method / privacy / 404, the exact CSP string above, and the privacy-page sentence that the badge is fetched from GoatCounter on each home-page view. Update any wording assertion that required "no analytics". |
| `docs/rfc/no-javascript-visitor-counter.md` | This RFC. |
| `STATUS.md` | Implementation row when the code change is made. |

The later publish to GrokForum/tenderwatch-site (`index.html`, `404.html`, `method/index.html`, `privacy/index.html`) is PROD and is not done by this RFC. Do not hand-edit the public site repo as the lasting change.

## What stays

- `noindex, nofollow` and `robots.txt` `Disallow: /`.
- DRAFT banner, register content, masking and holds, method page, and the rest of the privacy page.
- No GoatCounter `count.js`, no `gc.zgo.at`. Public pages stay script-free. "No scripts" on the privacy page stays true.
- `Referrer-Policy: no-referrer`.
- Role contact `privacy@grokforum.site` only.
- The repo's private visibility; this RFC must not be copied to the public site repo in a form that would publish internal paths or private-tree notes beyond what the public site already shows.

## Out of scope

Implementation in this draft; review or merge; paying for GoatCounter; the go-live owner authorisations in the ordering section above (public-counter setting, `/visitor-counter-test` purge, change-control board + PROD authorisation); DNS; live HTML edits; changing robots or indexing; making this private repo public; per-page counters on sub-pages (new RFC later, only if a sub-page is popular).

## POPIA / privacy

Same processing as the shared docs section. The public counter, once enabled, exposes the cumulative visit total for `p=/tenderwatch/`. The privacy page must not keep a bare "no analytics, no trackers" claim after the pixel is added. Leave individual pageviews off. popia-review on the built pages before publish (held rows and masking stay as they are). No personal mailbox, keys, or account ids in the RFC or the diff.

Decision, 30 Nov 2026 (Africa/Johannesburg): `privacy@grokforum.site` may be published as the contact on every watch site. Naming it on a privacy page, a method page, or in the footer is intended and allowed. It remains the only email these pages may name. Never publish the owner's personal mailbox, or any key, token, or account id.

## robots / noindex

Unchanged. The site stays noindex with `Disallow: /`. The pixel still fires for human visitors and may be requested by crawlers (official bot-count caveat).

## Success proof (DEV)

- `tests/test_site_build.py` (and the usual test run) pass.
- The home page has one GoatCounter count `<img>` with `p=/tenderwatch/` and one official SVG badge `<img>` (`/counter//tenderwatch/.svg`, optional `no_branding=1` / discreet `style=`), no `count.js`, and no script. CSP is exactly `default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data: https://grokforum.goatcounter.com; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`.
- Method, privacy, and 404 pages have **no** count pixel and **no** visible badge.
- Privacy page describes this home-page counter and states that the visible badge is fetched from GoatCounter on each home-page view; noindex and `Disallow: /` unchanged.
- No secrets or personal mailbox in the diff. The public site code `grokforum` may appear.
- popia-review: PASS.

## Rollback

Rollback is git. Do not make `.bkp` files.

- Before merge: close the branch or pull request; `main` is unchanged.
- After merge, before publish: revert the merge commit on the code repo.
- After a PROD publish (only once change-control board and an explicit authorisation exist): revert the publish commit in the site repo (and the generator commit if it would republish the pixel) to the pre-change SHA recorded above, or to the revert of the implementation commit, and republish that tree.

- If the GoatCounter setting "Allow adding visitor counts on your website" is ever turned off after the badge is live, rollback must remove the visible badge from the published home page and republish. Git remains the mechanism (revert to the pre-change SHA, or a forward commit that drops the badge `<img>`). The badge is an `<img>` and cannot hide a 403. A full rollback of this RFC also removes the count pixel, which this change ships together with the badge.

Success of a later rollback drill belongs in a change-control board, which this RFC does not write.

## Seen, not touched

Unrelated dead code, register content, masking and holds, DRAFT banners, and indexing are left alone. This RFC does not change robots.txt or `noindex` / `index` metas. It does not turn on the public-counter setting, and it does not put keys, tokens, account ids, or any personal mailbox in the tree.


## Pages / Jekyll exposure (checked 29 Nov 2026)

This repo (tenderwatch-sa) is the private generator, not the GitHub Pages source. It has no `_config.yml` and no `.nojekyll`. This RFC file lives under `docs/rfc/` and is not published from this repo. The publish target is GrokForum/tenderwatch-site. Do not copy this RFC into the public site repo.

## Approval

| Role | Name | Commit approved | Date | Result |
|---|---|---|---|---|
| Author | (DEV implementation, later) | | | |
| independent check | | | | |
| second independent check | | | | |
