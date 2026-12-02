# TenderWatch SA

A neutral, sourced public register of South African government tender awards and how established each winning supplier is.

[PR #1](https://github.com/GrokForum/tenderwatch-sa/pull/1) (RFC CHG-TW-001) was merged to `main` on 17 Nov 2026 15:44:49 SAST as `fb5a4bcc`, on the owner's GO. The pre-merge rollback tag is `snapshot-2026-11-17-pre-tw-pr1` on `b812102`.

## Current work (DEV only)

The DEV pilot build is on branch `dev/CHG-TW-001-build`, pushed for review as draft PR #2. CAB gave a GO for that build, DEV only. Review branches are pushed under the owner's standing permission to push review branches; merges and publishing need the owner's GO on the exact head.

It was first raised as draft PR #1 at `c75e5ef` on 17 Nov 2026 11:48 SAST. `009ea171` was pushed to that PR on 17 Nov 2026 11:59 SAST. Both of those were review-branch pushes by the project lead.

The PR is not docs-only. At `c75e5ef` it added:

- documentation: this README, [`SOURCES.md`](SOURCES.md), [`STATUS.md`](STATUS.md), the parked idea note [`IDEA-tenderwatch.md`](IDEA-tenderwatch.md), and the RFC [`docs/rfc/CHG-TW-001.md`](docs/rfc/CHG-TW-001.md);
- sanitized award excerpts under [`data/samples/`](data/samples/) (eTenders OCDS JSON samples, a City of Cape Town register excerpt and provenance);
- a [`.gitignore`](.gitignore) update.

Later commits on that review branch addressed CAB comments (classifier, tests, identifier counts) before the merge. The DEV implementation and local run report are on `dev/CHG-TW-001-build`; see [`docs/dev/CHG-TW-001-run-report.md`](docs/dev/CHG-TW-001-run-report.md) and [`STATUS.md`](STATUS.md).

## Requirements

- Python 3.11 or newer. Runtime dependencies are the standard library only (see `pyproject.toml`).
- `pdftotext` from the `poppler-utils` system package, used to parse City of Cape Town monthly award-register PDFs.
- `pytest` for the test suite: `pip install -e ".[test]"`.


## Licence

Copyright (c) 2026 grokforum.site

This is a not-for-profit project.

- **Software** (source, scripts, templates, HTML/CSS/JS and other code) is licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE). Required notice: Credit: grokforum.site (https://grokforum.site). Paths are listed under “Scope by path” in `LICENSE`.
- **Project editorial material** — only this project's editorial text, methodology, scores and commentary, and the arrangement and presentation of the site — is licensed under [CC BY-NC-SA 4.0](LICENSE-DATA). Attribution: Credit: grokforum.site (https://grokforum.site). Paths are listed under “Scope by path” in `LICENSE-DATA`.
- Official and third-party source material remains under its own terms and is not relicensed by this repository. Official-source figures, including derived aggregates and extracts, stay under the source's terms. That includes, where present, government datasets and workbooks (including from SAPS, National Treasury and AGSA), Official Gazette instruments, Electoral Commission (IEC) data, eTenders / OCDS releases, municipal award registers, audit publications, news-outlet quotations and extracts, and public-domain basemaps such as Natural Earth. `data/samples/` holds official award excerpts (eTenders / OCDS and municipal registers) and stays under the source's terms. The Open Contracting Partnership mirror of eTenders OCDS data is published under the Open Data Commons Public Domain Dedication and License (PDDL). That PDDL notice is retained; this project does not replace it. The National Treasury / eTenders licence wording is unresolved (the data portal has referred to CC BY 4.0, the OCP mirror to PDDL, and the LearnMore page to its own terms). This project does not treat a single Treasury licence as settled. Upstream attribution is retained: attribute National Treasury / OCPO and link to the source and to https://data.etenders.gov.za/Home/LearnMore.
- These licences are **not** Open Source Initiative “open source” licences. They allow free non-commercial use with credit. Commercial use needs a written licence from the project, which will include a revenue share for the licensor (grokforum.site). See [COMMERCIAL.md](COMMERCIAL.md). Contact: privacy@grokforum.site.
