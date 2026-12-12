# CHG-TW-029 — Nightly log commit when the log branch is checked out in another worktree

**Status:** DRAFT. Draft pull request for review. Not merged. Merge needs two plain PASS verdicts (Reviewer A and the critic) on the same head and the owner's GO. Nothing is published.
**Environment:** DEV. Only the local log step of the nightly runner changes. Nothing is published or pushed by this change.
**Pre-change SHA (rollback base):** `881aab3494057b74f417bf76600cef81640e57d6` (`origin/main`, 12 Dec 2026, Africa/Johannesburg).
**Date:** 12 Dec 2026 (Africa/Johannesburg)
**Branch:** `chg-tw-029-nightly-log-worktree`
**Owner ask:** the owner asked for an RFC and the fix ("rfc fix") on 12 Dec 2026, after the report on the weekly dry run of Fri 11 Dec 2026.
**Numbering:** `CHG-TW-029`. 026, 027 and 028 are on `origin/main`; 025 is held by an open draft PR. No branch or RFC uses 029.
**CAB:** the project lead and the build agent; review by Reviewer A and the critic.
**Reviewers:** Reviewer A and the critic.

Rollback is git: leave the branch unmerged, or `git revert` its merge commit. No force push, no rebase once pushed.

## Problem

The weekly dry run of Fri 11 Dec 2026 (`main` at `881aab34`) ran `python3 scripts/nightly.py`. Refresh, build, gate, tracked-clean, publish (dry run) and the live check all passed. The log-branch step failed with `git worktree failed (128)`. The run's own record under the git-ignored `data/local/nightly/` was still written. The log branch `ops/nightly-log` stayed at its 9 Dec 2026 tip, so that night's line is missing from the log branch. RESULT was still PASS, because the log step's outcome is recorded in `rec["log"]` but is not part of the PASS rule.

## Cause

`commit_log` calls `ensure_log_worktree`. When this checkout has no log worktree at `data/local/nightly-log/`, it runs `git worktree add <path> ops/nightly-log`. Git allows a branch to be checked out in only one worktree. On 11 Dec the log branch was already checked out in a log worktree that belongs to another development worktree of the same repository (made during the fresh-data-run work of 9 Dec). Git therefore refused with exit code 128: `fatal: 'ops/nightly-log' is already used by worktree at ...`. The code did not check where the branch was checked out before trying to add its own worktree. The failure is reproduced in a temporary repository by the new tests; on the code before this change, those tests fail.

## Options considered

1. **Detect the other checkout and reuse it or skip.** Committing inside the other worktree would write files in a worktree this run does not own, and `git add -A` there could pick up that worktree's own local changes. Skipping would keep the gap in the log branch. Not chosen.
2. **A per-checkout worktree path plus `git worktree prune`.** This does not help: the limit is on the branch, not the path. A second checkout of the same branch is refused wherever it is placed. `prune` only drops registrations whose directory is gone. Not chosen as the main fix; `prune` is used only for the stale-registration case below.
3. **Write the log commit without a worktree, with git plumbing on a temporary index.** Chosen. It does not need the branch checked out anywhere, does not add or remove any worktree, and produces the same commit content as the existing path.

## Change

* `tw/nightly.py`:
  * `commit_log` keeps its current behaviour when this checkout already has its own log worktree, or when the log branch is not checked out anywhere.
  * If this checkout has no log worktree and `git worktree list --porcelain` shows the log branch checked out in another worktree whose directory exists, it calls the new `commit_log_without_worktree`:
    1. Read the branch tip and its `nightly/results.csv`.
    2. Build the new tree with a temporary index (`GIT_INDEX_FILE` in a temporary directory): `read-tree`, `hash-object -w` for the updated CSV and the new JSON file, `update-index --add --cacheinfo`, `write-tree`. The file bytes are the same as `write_record` writes (a test compares the trees with the normal path, for scheduled and manual runs).
    3. `commit-tree` with the old tip as parent and the same message as before, with the publisher identity `TenderWatch publisher` (the noreply address already used for publish commits).
    4. `update-ref` with the old tip as the expected value (compare-and-swap), so the branch only moves forward and the update fails if the branch moved meanwhile.
    5. Move the other worktree's index and files forward to the new commit with `git read-tree -m -u <old> <new>` run in that worktree. This is needed because otherwise that worktree is left out of step: its next commit would put back the old files and drop this run's record from the tip. The two-tree merge refuses rather than overwrite local changes there (an edited tracked file, or an untracked file at a path the new commit adds).
    6. If step 5 fails, move the branch back to the old tip, only if it still points at this run's commit (compare-and-swap again), and raise an error. The log step is then recorded as `FAIL: ...`, the other worktree keeps its local changes, and the local record under `data/local/nightly/` is kept as before.
  * If the log branch is checked out in the running checkout itself, the step refuses with a clear error and changes nothing. Without this guard, step 5 would swap that checkout's working tree to the log branch's files.
  * If the worktree registered for the log branch has lost its directory (a stale registration), `git worktree prune` drops only stale registrations, and the normal path then adds this checkout's own log worktree.
  * The status text says when the plumbing path was used, for example `committed (not pushed; log branch checked out in another worktree)`.
  * A push happens only when `push_log` is true, as a plain `git push origin <log branch>`, never forced.
* `tests/test_nightly.py`: 7 new tests (below).
* This RFC. `STATUS.md`, `config/nightly.json` and `scripts/nightly.py` are not edited.

The change never force-pushes, rebases, resets, or removes a worktree, and never deletes another worktree's files. It does not run `git worktree remove` or `git worktree prune` on a worktree whose directory exists.

## What stays

* `publish_enabled`, `push_log` and `fetch_enabled` stay false. The push destination of the log branch is still pending a later reviewed decision.
* The PASS rule, the record format, the CSV fields, the log commit message and the local record are unchanged.
* The normal log path (own log worktree) is unchanged.
* `GrokForum/tenderwatch-site` is not touched. The site stamp stays 19 Oct 2026.
* The existing log worktree in the other development worktree stays where it is. This change does not move or remove it.

## Risk

| Risk | Mitigation |
|---|---|
| The other worktree is left out of step and its next commit drops the new record | Step 5 moves it forward; on failure step 6 moves the branch back. A test has the other worktree add its next record and checks that the earlier record is still on the branch. |
| Local changes in the other worktree are overwritten | The two-tree merge refuses on local changes; the branch is moved back; a test checks the local edit is kept. |
| The branch moves between reading the tip and updating it | Compare-and-swap `update-ref` fails instead of overwriting. |
| The running checkout itself holds the log branch | Refused, with a test. |
| History rewritten | Only new commits on top of the old tip; no force, rebase or reset. |
| Log content differs from the normal path | Byte comparison test of the trees. |
| Commit identity | Set explicitly to the publisher identity; a test checks author and committer. |

Residual risk: between step 4 and step 5 the other worktree briefly sees the branch ahead of its files. A run of the log step in that worktree at that moment could clash. The weekly run is a single scheduled job, so this is accepted.

## Test plan

* `uv run -q --no-project --with pytest python -m pytest -q` in the work tree and in a clean `git archive` export.
* New tests in `tests/test_nightly.py`:
  1. The log branch is checked out in a log worktree of another linked worktree (the 11 Dec case): the commit succeeds, sits on the old tip, has the right message and identity, the other worktree is kept, moved forward and clean, no second checkout is made, and the other worktree's next record keeps this one.
  2. The plumbing path writes trees byte-identical to the normal path, for scheduled and manual runs.
  3. The other log worktree has a local edit: the step raises, the branch is back at its old tip, and the edit is kept.
  4. No push while `push_log` is false, and no force, rebase, reset, `worktree remove` or `worktree prune` in that case.
  5. The running checkout itself holds the log branch: refused, nothing changed.
  6. A stale registration: the normal path recovers.
  7. A failing log step is reported as `FAIL` and the local record is kept.
* Mutation check: with `tw/nightly.py` reverted to `origin/main`, tests 1 to 6 fail.
* `review_kit.py --base origin/main` and `--scan-tree`; POPIA check of the diff.

## DEV / TEST / PROD path

* **DEV:** this branch, in its own worktree. Tests and checks as above.
* **TEST:** review of the draft PR by Reviewer A and the critic, bound to the exact head. A manual dry run of the log step in a temporary copy is optional; the real weekly run is not re-run for this change.
* **PROD:** merge only on the owner's GO on the exact reviewed head. After the merge, the next weekly dry run (Fri 18 Dec 2026) shows whether the log step commits. No publish and no log push follow from this change.

## Rollback

Git: close the draft PR, or after a merge `git revert <merge commit>` through the same review and GO path. The log branch is append-only evidence and is not rewritten by a rollback. A revert returns to the 11 Dec behaviour (log step FAIL while the branch is held elsewhere).

## Seen, not touched

* A log-step failure does not change RESULT. On 11 Dec the log step failed and RESULT was PASS. Whether a failed log step should make the night AMBER or FAIL is an owner decision, not part of this fix.
* `rec["log"]` is set after the local record is written, so the saved JSON and CSV do not hold the log-step outcome; it appears only in the printed report.
* The record of 11 Dec is not on the log branch. Adding it later would be a separate, reviewed step.
* `scripts/nightly_streak.py` reads this checkout's log worktree if present, else the local record. Unchanged.

## Open questions for the owner

1. Should a failed log step change RESULT (AMBER or FAIL)? Today it does not.
2. Should the missing 11 Dec record be added to the log branch later?
3. The log worktree in the other development worktree can stay; this fix no longer depends on it.

---
*POPIA check: PASS. Counts and check results only; no supplier names, personal information or box paths.*
