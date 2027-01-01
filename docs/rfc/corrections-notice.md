# E&OE / corrections notice on every built page

| Field | Value |
|---|---|
| Change | Corrections notice |
| Type | Site-builder chrome change in this repository only. |
| Environment | DEV: local tests and the site-build checks. TEST: the test suite in a clean export. PROD: none in this change; `GrokForum/tenderwatch-site` is not touched. The notice reaches https://tenderwatch.grokforum.site only after a later, separately reviewed publish. `publish_enabled` stays false. |
| Branch | corrections notice branch from `aba0f3f9f4503afdb5cdae9b6ce0f9ddc5603b36` (watch-network footer link, open as draft PR #27, not on `main`). |
| Rollback reference | `aba0f3f9f4503afdb5cdae9b6ce0f9ddc5603b36`. Revert this change only; do not rewrite or move watch-network footer link. No reset, no force push. |
| Author | the author |
| Independent checks | the first assessor and the second assessor |
| Basis | Owner instruction of 28 Nov 2026, received through an intermediary: every watch site should carry an E&OE / corrections notice. Push, PR, merge and publish stay gated with explicit authorisation on the exact head. `publish_enabled` stays false. |
| Status | Push, PR, merge and publish stay gated with explicit authorisation on the exact head. `publish_enabled` stays false. |

## 1. Goal

Add a short, visible E&OE / corrections notice to every built HTML page, pointing to this site's public methodology page and to the role address for error reports. This is a surgical chrome change only. It does not change existing footer wording except to append the notice, and it does not change indexing, robots, DRAFT banners, data, DNS or Pages settings.

## 2. What changes (exact files)

* `tw/site.py` function `page()`: after the existing footer paragraphs (including the watch-network footer link Watch-network link), append one paragraph: `E&OE. Findings are subject to the source data. Our methodology is published. Report errors to privacy@grokforum.site; confirmed errors will be retracted.` "Our methodology is published" is a plain `<a href="/method/">` link to the existing Sources and method page (`method/index.html`). That is the same root-relative form already used in the site nav and footer, so it works from every page depth. The role address is a `mailto:` link using the existing `ROLE_EMAIL` constant (`privacy@grokforum.site`). The ampersand in E&OE is written as `&amp;` in the HTML. Register, method, registration-numbers, privacy and 404 already go through `page()`.
* `tests/test_site_build.py` `test_every_page_has_draft_noindex_privacy_csp`: every built `*.html` page must contain the notice text, `href="/method/">Our methodology is published</a>`, and `mailto:privacy@grokforum.site`. Existing assertions for the Watch-network back-link, `noindex, nofollow`, the DRAFT banner, CSP, the privacy link and `robots.txt` `Disallow: /` stay.
* This RFC. `STATUS.md` is not edited (feature PRs do not add STATUS rows; that is a later docs PR).

## 3. What stays

* `publish_enabled` and `push_log` stay false; `GrokForum/tenderwatch-site` is not touched; `CNAME` is not touched; `robots.txt` remains `User-agent: *` / `Disallow: /`.
* Every HTML page remains DRAFT with `<meta name="robots" content="noindex, nofollow">`.
* Existing footer sentences, the watch-network footer link Watch-network link, nav, privacy contact, CSP, referrer policy, and the absence of third-party scripts or trackers.
* The Sources and method page itself is not rewritten; this change only links to it.
* Forward-only history after this branch is published: no rebase, no force push. Watch-network footer link is open as draft PR #27; its reviewed feature commit `916f8ae6a159b39b537e941161b3736b5fda0110` was not amended. A later forward docs commit `aba0f3f9f4503afdb5cdae9b6ce0f9ddc5603b36` records that PR. This change does not rewrite 018.

## 4. Success

* The full pytest suite passes in the work tree and in a clean `git archive` export. Counts are recorded in the commit and notes.
* Every built HTML page contains the notice (key text, the methodology href on the published-methodology phrase, and `privacy@grokforum.site`), the Watch-network back-link, `noindex, nofollow`, and `Disallow: /`.
* Mutation of the new assertions: removing the notice, or changing the methodology href, makes the test fail.

## 5. Rollback

Revert this commit (or the later merge of this branch into `main`). Pre-change commit: `aba0f3f9f4503afdb5cdae9b6ce0f9ddc5603b36`. Watch-network footer link remains. The published site is not changed by this RFC.

## 6. POPIA

No private person's personal information, no named firms, and no identity numbers are added. The only contact address is the existing role address `privacy@grokforum.site`.

## 7. Seen, not touched

* `STATUS.md` is left for a later docs PR.
* `GrokForum/tenderwatch-site`.
* An unpublished GoatCounter pixel RFC is already no-JavaScript visitor counter (local head `81b7f69e`, unpublished). That draft is not in this repository and is not edited here. Watch-network footer link is the Watch-network footer link, open as draft PR #27. This change is 019.
* Indexing policy, robots, DRAFT banner copy, CSP, CNAME, DNS, Pages settings, and `publish_enabled`.
* The body of `/method/` and `/privacy/`.
* Turning publishing on, or copying a build to the site repository, needs a later change and an authorisation on that head.

Result: SUCCEEDED in DEV and TEST. Push, PR, merge and publish stay gated with explicit authorisation on the exact head. `publish_enabled` stays false.
