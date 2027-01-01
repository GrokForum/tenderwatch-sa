# TenderWatch SA

A neutral, sourced public register of South African government tender awards and how established each winning supplier is.

[PR #1](https://github.com/GrokForum/tenderwatch-sa/pull/1) (initial source survey record) was merged to `main` on 17 Nov 2026 15:44:49 SAST as `fb5a4bcc`, with explicit authorisation. The pre-merge rollback tag is `snapshot-2026-11-17-pre-tw-pr1` on `b812102`.

## Current work (DEV only)

The DEV pilot build is on branch initial source survey branch, pushed for review as draft PR #2. Authorisation was given for that build, DEV only. Review branches are pushed under the owner's standing permission to push review branches; merges and publishing need the explicit authorisation on the exact head.

It was first raised as draft PR #1 at `c75e5ef` on 17 Nov 2026 11:48 SAST. `009ea171` was pushed to that PR on 17 Nov 2026 11:59 SAST. Both of those were review-branch pushes by the project lead.

The PR is not docs-only. At `c75e5ef` it added:

- documentation: this README, [`SOURCES.md`](SOURCES.md), [`STATUS.md`](STATUS.md), the parked idea note [`IDEA-tenderwatch.md`](IDEA-tenderwatch.md), and the RFC [`docs/rfc/initial-source-survey.md`](docs/rfc/initial-source-survey.md);
- sanitized award excerpts under [`data/samples/`](data/samples/) (eTenders OCDS JSON samples, a City of Cape Town register excerpt and provenance);
- a [`.gitignore`](.gitignore) update.

Later commits on that review branch addressed change-control comments (classifier, tests, identifier counts) before the merge. The DEV implementation and local run report are on initial source survey branch; see [`docs/dev/initial-source-survey-run-report.md`](docs/dev/initial-source-survey-run-report.md) and [`STATUS.md`](STATUS.md).

## Requirements

- Python 3.11 or newer. Runtime dependencies are the standard library only (see `pyproject.toml`).
- `pdftotext` from the `poppler-utils` system package, used to parse City of Cape Town monthly award-register PDFs.
- `pytest` for the test suite: `pip install -e ".[test]"`.


## Licence

Copyright (c) 2026 grokforum.site

This is a not-for-profit project.

- **Software** (source, scripts, templates, HTML/CSS/JS and other code) is licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0). You may use, fork, modify and redistribute it, including commercially, on the AGPL-3.0 terms; if you run a modified version as a network service you must offer its source to the users of that service. Credit: grokforum.site (https://grokforum.site). Code paths are listed under “Code paths under AGPL-3.0” below.
- **Project editorial material** — only this project's editorial text, methodology, scores and commentary, and the arrangement and presentation of the site — is licensed under [CC BY-SA 4.0](LICENSE-DATA). Attribution: Credit: grokforum.site (https://grokforum.site). Adaptations must be shared under CC BY-SA 4.0 or a compatible licence. Paths are listed under “Scope by path” in `LICENSE-DATA`.
- Official and third-party source material remains under its own terms and is not relicensed by this repository. Official-source figures, including derived aggregates and extracts, stay under the source's terms. That includes, where present, government datasets and workbooks (including from SAPS, National Treasury and AGSA), Official Gazette instruments, Electoral Commission (IEC) data, eTenders / OCDS releases, municipal award registers, audit publications, news-outlet quotations and extracts, and public-domain basemaps such as Natural Earth. `data/samples/` holds official award excerpts (eTenders / OCDS and municipal registers) and stays under the source's terms. The Open Contracting Partnership mirror of eTenders OCDS data is published under the Open Data Commons Public Domain Dedication and License (PDDL). That PDDL notice is retained; this project does not replace it. The National Treasury / eTenders licence wording is unresolved (the data portal has referred to CC BY 4.0, the OCP mirror to PDDL, and the LearnMore page to its own terms). This project does not treat a single Treasury licence as settled. Upstream attribution is retained: attribute National Treasury / OCPO and link to the source and to https://data.etenders.gov.za/Home/LearnMore.
- These are open licences: they allow use, forking and redistribution, including commercial use, on their terms. Anyone who wants closed or proprietary use outside the AGPL-3.0 and CC BY-SA terms can ask for a separate written licence. See [COMMERCIAL.md](COMMERCIAL.md). Contact: privacy@grokforum.site.
- **Earlier versions:** copies published before the change to these licences, under the PolyForm Noncommercial License 1.0.0 and CC BY-NC-SA 4.0, stay under the terms they were published under. The AGPL-3.0 and CC BY-SA 4.0 apply to material published from the change onward. This is not legal advice.

### Code paths under AGPL-3.0

These paths are software under the AGPL-3.0 (`LICENSE`), except for the official and third-party material named above:

- `tw/`
- `scripts/`
- `tests/`
- `config/`
- `.github/`
- `pyproject.toml`
