# CHG-TW-036: Pull-request checks, repository ownership and commit identity

- **Repository**: GrokForum/tenderwatch-sa
- **Environment**: DEV
- **Branch**: `dev/CHG-TW-036-ci-and-publisher-identity`
- **Pre-change SHA**: `58c1cb5fc7098c53cd9a38db9d2d255a36085fa6`

## Goal

Add a read-only check for pull requests, assign ownership of repository automation files, preserve those files when publishing the site, and use one consistent identity for new commits.

## Files

- `.github/CODEOWNERS`: assigns `/.github/` to `@GrokForum`.
- `.github/workflows/pr-check.yml`: runs the job `pr-check / build-and-test` on pull requests to `main` and manually. It uses a fresh checkout, rejects environment files, unpublished drafts, private evidence and other files that must not be committed, installs hash-pinned dependencies, builds and runs tests. Actions are pinned to commit SHAs, checkout does not persist credentials, permissions are limited to reading contents, the job has a timeout, and a newer run cancels an older run for the same pull request. It never deploys or uploads artifacts.
- `tw/nightly.py`: adds `.github` and `tests` to the files preserved during publishing. Publication and run-log commits use `GrokForum <319833888+GrokForum@users.noreply.github.com>` as author and committer.
- `tests/test_nightly.py`: updates the expected publisher identity.
- `tests/test_publisher_preservation.py`: tests preservation during dry runs and publishing to an isolated repository, refusal when preserved files change, and commit identities.
- `tests/test_pr_check.py`: tests the workflow and local-only file checks.
- `changes/CHG-TW-036.md`: this change record.

## What stays

All existing files remain in the repository. `.github/workflows/ci.yml`, datasets, site generation, privacy rules and publishing configuration are unchanged. Publishing remains disabled. The ten shared privacy rules remain unchanged. Licence files and change records remain readable in the public repository. Existing Git history is not rewritten.

## Commit identity and merging

Every new commit, including squash commits, uses `GrokForum <319833888+GrokForum@users.noreply.github.com>` for both author and committer, set per command or per repository.

GitHub's own merge, including `gh pr merge --squash --match-head-commit`, records GitHub as the committer. After approval of the exact head, merge `GrokForum/tenderwatch-sa` before `GrokForum/tenderwatch-site`, using this procedure in a separate clean checkout:

1. Read the pull request head and confirm it equals the approved full SHA. Fetch `main` and that head. Confirm that `main` equals the pre-change SHA above; if either differs, stop.
2. Checkout the current `main` in detached state and run `git merge --squash <approved head>`.
3. Create the commit with `GIT_AUTHOR_NAME`, `GIT_AUTHOR_EMAIL`, `GIT_COMMITTER_NAME` and `GIT_COMMITTER_EMAIL` set to the identity above, with a neutral title and body.
4. Confirm that the resulting tree equals the approved head's tree and that its only parent is the current `main`. Confirm both identity fields.
5. Fast-forward push that squash commit to `https://github.com/GrokForum/tenderwatch-sa.git` without force. A concurrent change to `main` causes a non-fast-forward push to fail. Verify the resulting commit and its identity afterwards.

A direct push can conflict with required status checks or a rule requiring pull requests, because the new squash commit itself has not run the required check. If protection blocks this push, stop without bypassing protection until the merge method or protection setting is resolved.

## Repository protection

This change does not alter repository settings. Before this change, `main` has no classic branch protection and no rulesets; the default workflow token is read-only; workflow approval for outside contributors is set to `first_time_contributors`.

The following settings are to be applied separately after this change is merged and `pr-check / build-and-test` has succeeded on `main`:

- Require `pr-check / build-and-test` as a status check on `main`.
- Block force pushes and deletion on `main`.
- Protect `.github/` through `CODEOWNERS`, with administrator bypass through pull requests only, and without a required approving review that would prevent the single `GrokForum` account from merging.
- Require approval before running workflows from all external contributors and fork pull requests (`all_external_contributors`), and keep the default workflow token read-only.

Only settings actually applied and verified through the GitHub API should be recorded as active in a subsequent change record. Verify that a normal merge still works afterwards.

## Verification

Run the full test suite, a clean-checkout build and the data-quality gate. Build the committed synthetic fixtures with `scripts/dq_gate.py --fixtures`, and run the publisher against a local copy of the site repository. Confirm that a dry run leaves the site repository unchanged. After an approved merge, confirm that the pull-request check succeeds on `main`.

## Rollback

Revert this change with a forward commit. If `pr-check / build-and-test` is a required status check, remove or replace that requirement before reverting the workflow. The pre-change commit `58c1cb5fc7098c53cd9a38db9d2d255a36085fa6` remains the reference state. No data migration is involved.
