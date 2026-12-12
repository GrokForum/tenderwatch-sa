"""CHG-TW-007: nightly build, gated publish and live check, with one dated PASS/FAIL record per night.

Steps (each one is recorded):
  1. preflight   repository head, branch, tracked files clean
  1b. fetch      CHG-TW-027: only if config/nightly.json has "fetch_enabled": true. Fetch the eTenders OCDS releases
                 newer than the pinned OCP file from the free public API (robots read first, rate-limited) and stage
                 and classify their award rows under data/local/. Never publishes; a failed or incomplete fetch is
                 recorded: a fetch gap is AMBER in the night record; a robots refusal, a crash, an HTTP 4xx or zero
                 pages read is FAIL. The build still runs on the inputs held, and the fetch date never moves the stamp.
  2. refresh     re-run the CHG-TW-002 classification from the pinned DEV inputs (local files only)
  3. build       build the DRAFT site into data/local/site-build/ and run every public-file scan (the gate)
  4. tracked     no tracked file changed (the run report goes to data/local/nightly/, not docs/dev/)
  5. publish     only if config/nightly.json has "publish_enabled": true AND the run was given --publish AND the
                 gate passed: copy the managed files into the site checkout, commit, fast-forward push to main
                 (never force). Otherwise "dry-run": nothing is copied, committed or pushed.
  6. check_live  read-only check of the live site against tonight's build (tw/check_live.py)
  7. record      append one line to results.csv and write YYYY-MM-DD.json, under data/local/nightly/ and on the
                 log branch (a git worktree at data/local/nightly-log/; CHG-TW-029: if that branch is checked out in
                 another worktree, the commit is made with git plumbing instead); the log branch is pushed only if
                 "push_log": true; the push destination is pending a later reviewed decision

A night is PASS only if every step passed and the live site serves tonight's build. Only a scheduled run on
main counts for the streak; a manual run is recorded with trigger "manual".
"""
from __future__ import annotations

import csv
import io
import os
import tempfile
import json
import re
import shutil
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

from tw import check_live as cl

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "nightly.json"
NIGHTLY_DIR = ROOT / "data" / "local" / "nightly"
LOG_WORKTREE = ROOT / "data" / "local" / "nightly-log"
STAGING = ROOT / "data" / "local" / "site-build"
SAST = timezone(timedelta(hours=2), "SAST")
CSV_FIELDS = ["date_sast", "started_sast", "finished_sast", "trigger", "branch", "repo_head", "refresh", "build",
              "gate", "tracked_clean", "publish", "check_live", "check_live_failed", "content_sha256", "result"]
SITE_KEEP = {"CNAME", "README.md", ".git", "LICENSE", "LICENSE-DATA", "COMMERCIAL.md", "changes", "_config.yml"}
# Publish copies only MANAGED_FILES and must not delete SITE_KEEP paths (especially changes/).

Runner = Callable[..., subprocess.CompletedProcess]


class PublishRefused(RuntimeError):
    pass


def snapshot_site_keep(site_dir: Path) -> dict[str, dict[str, bytes]]:
    """Byte contents of existing SITE_KEEP files, including files under keep directories."""
    snap: dict[str, dict[str, bytes]] = {}
    for name in SITE_KEEP:
        root = site_dir / name
        files: dict[str, bytes] = {}
        if root.is_file():
            files[name] = root.read_bytes()
        elif root.is_dir():
            for path in root.rglob("*"):
                if path.is_file():
                    files[path.relative_to(site_dir).as_posix()] = path.read_bytes()
        if files:
            snap[name] = files
    return snap


def assert_site_keep(site_dir: Path, snap: dict[str, dict[str, bytes]]) -> None:
    """Refuse the publish if a SITE_KEEP path was removed or rewritten."""
    for files in snap.values():
        for rel, data in files.items():
            path = site_dir / rel
            if not path.is_file() or path.read_bytes() != data:
                raise PublishRefused(f"publish must not modify {rel}")


def load_config(path: Path = CONFIG) -> dict:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    for key in ("site_url", "site_repo", "publish_enabled", "push_log", "log_branch"):
        if key not in cfg:
            raise ValueError(f"config/nightly.json lacks {key}")
    if not isinstance(cfg["publish_enabled"], bool) or not isinstance(cfg["push_log"], bool):
        raise ValueError("publish_enabled and push_log must be true or false")
    return cfg


PUBLISHER_NAME = "TenderWatch publisher"
PUBLISHER_EMAIL = "319833888+GrokForum@users.noreply.github.com"


def _git(args: list[str], cwd: Path, run: Runner = subprocess.run, check: bool = True) -> str:
    p = run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=300)
    if check and p.returncode != 0:
        raise RuntimeError(f"git {args[0]} failed ({p.returncode})")
    return (p.stdout or "").strip()


def default_site_dir(cfg: dict, root: Path = ROOT) -> Path:
    """The nightly's own clean clone of the site repository, beside this checkout; never the development site checkout."""
    return root.parent / cfg.get("site_checkout", "tenderwatch-site-nightly")


def publish_allowed(cfg: dict, publish_flag: bool) -> bool:
    """Both locks must be open: the committed config flag and the --publish argument."""
    return cfg.get("publish_enabled") is True and publish_flag is True


def origin_matches(remote: str, site_repo: str, allowed_remotes: set[str] | None = None) -> bool:
    """Exact match on the GitHub repository (https or ssh form), with an optional trailing .git or /.
    No suffix matching: a look-alike host or owner path is refused. Tests pass allowed_remotes for a local bare repo."""
    norm = remote.strip().rstrip("/").removesuffix(".git")
    allowed = allowed_remotes if allowed_remotes is not None else {
        f"https://github.com/{site_repo}", f"git@github.com:{site_repo}", f"ssh://git@github.com/{site_repo}"}
    return norm in {a.rstrip("/").removesuffix(".git") for a in allowed}


def publish_to_site(staging: Path, site_dir: Path, cfg: dict, publish_flag: bool, date_sast: str,
                    run: Runner = subprocess.run, allowed_remotes: set[str] | None = None) -> str:
    """Copy the managed files into the site checkout, commit and fast-forward push main. Returns a status text."""
    if not publish_allowed(cfg, publish_flag):
        raise PublishRefused("publish is not enabled (config publish_enabled and --publish are both required)")
    remote = _git(["remote", "get-url", "origin"], site_dir, run)
    if not origin_matches(remote, cfg["site_repo"], allowed_remotes):
        raise PublishRefused("site checkout origin is not the configured site repository")
    # The push URL can differ from the fetch URL (remote.origin.pushurl): verify it too, then push to that exact URL.
    push_url = _git(["remote", "get-url", "--push", "origin"], site_dir, run)
    if not origin_matches(push_url, cfg["site_repo"], allowed_remotes):
        raise PublishRefused("site checkout push URL is not the configured site repository")
    _git(["fetch", "origin", "main"], site_dir, run)
    _git(["checkout", "main"], site_dir, run)
    _git(["merge", "--ff-only", "origin/main"], site_dir, run)
    if _git(["status", "--porcelain"], site_dir, run):
        raise PublishRefused("site checkout has local changes")
    if _git(["rev-list", "origin/main..main"], site_dir, run):
        raise PublishRefused("site checkout main has commits not on origin/main")
    from tw.site import MANAGED_FILES
    kept = snapshot_site_keep(site_dir)
    for rel in MANAGED_FILES:
        dst = site_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(staging / rel, dst)
    assert_site_keep(site_dir, kept)
    _git(["add", "--", *MANAGED_FILES], site_dir, run)
    if not _git(["status", "--porcelain"], site_dir, run):
        return "unchanged"
    # Public commits carry the neutral role identity only, never the box's git identity (no bot or personal name).
    _git(["-c", f"user.name={PUBLISHER_NAME}", "-c", f"user.email={PUBLISHER_EMAIL}",
          "commit", "-q", f"--author={PUBLISHER_NAME} <{PUBLISHER_EMAIL}>",
          "-m", f"data: nightly build {date_sast} (CHG-TW-007)"], site_dir, run)
    sha = _git(["rev-parse", "HEAD"], site_dir, run)
    _git(["push", push_url, "main:main"], site_dir, run)  # the verified URL; fast-forward only: no --force, ever
    return f"published {sha[:12]}"


def ensure_log_worktree(branch: str, run: Runner = subprocess.run, root: Path = ROOT,
                        worktree: Path = LOG_WORKTREE) -> Path:
    if (worktree / ".git").exists():
        return worktree
    exists = run(["git", "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"], cwd=root,
                 capture_output=True, text=True).returncode == 0
    worktree.parent.mkdir(parents=True, exist_ok=True)
    if exists:
        _git(["worktree", "add", str(worktree), branch], root, run)
    else:
        _git(["worktree", "add", "--detach", str(worktree)], root, run)
        _git(["checkout", "-q", "--orphan", branch], worktree, run)
        _git(["rm", "-rq", "--cached", "."], worktree, run, check=False)
        for p in worktree.iterdir():
            if p.name != ".git":
                shutil.rmtree(p) if p.is_dir() else p.unlink()
        (worktree / "README.md").write_text(
            "# TenderWatch nightly log (CHG-TW-007)\n\nOne line per night in `nightly/results.csv` and one JSON "
            "file per night. Counts and check results only; no names.\n", encoding="utf-8")
    return worktree


def write_record(rec: dict, directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    csv_path = directory / "results.csv"
    new = not csv_path.exists()
    with csv_path.open("a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_FIELDS, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerow({k: rec.get(k, "") for k in CSV_FIELDS})
    suffix = "" if rec["trigger"] == "scheduled" else "-manual-" + rec["started_sast"][11:19].replace(":", "")
    (directory / f"{rec['date_sast']}{suffix}.json").write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n",
                                                                encoding="utf-8")


def _record_files(rec: dict, previous_csv: bytes | None) -> dict[str, bytes]:
    """CHG-TW-029: the files one run adds to the log, as {path: bytes}, the same as write_record would write."""
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CSV_FIELDS, lineterminator="\n")
    if previous_csv is None:
        w.writeheader()
    w.writerow({k: rec.get(k, "") for k in CSV_FIELDS})
    suffix = "" if rec["trigger"] == "scheduled" else "-manual-" + rec["started_sast"][11:19].replace(":", "")
    return {"nightly/results.csv": (previous_csv or b"") + buf.getvalue().encode("utf-8"),
            f"nightly/{rec['date_sast']}{suffix}.json": (json.dumps(rec, indent=2, sort_keys=True) + "\n").encode("utf-8")}


def _log_branch_worktree(branch: str, run: Runner, root: Path) -> Path | None:
    """The worktree that has the log branch checked out, if any (from the worktree list in porcelain form)."""
    listing = _git(["worktree", "list", "--porcelain"], root, run)
    current: Path | None = None
    for line in listing.splitlines():
        if line.startswith("worktree "):
            current = Path(line[len("worktree "):])
        elif line.strip() == f"branch refs/heads/{branch}" and current is not None:
            return current
    return None


def _git_raw(args: list[str], cwd: Path, run: Runner, data: bytes | None = None, env: dict | None = None) -> bytes:
    p = run(["git", *args], cwd=cwd, input=data, capture_output=True, timeout=300, env=env)
    if p.returncode != 0:
        err = p.stderr.decode("utf-8", "replace") if isinstance(p.stderr, bytes) else (p.stderr or "")
        raise RuntimeError(f"git {args[0]} failed ({p.returncode}): {err.strip()[:200]}")
    return p.stdout if isinstance(p.stdout, bytes) else (p.stdout or "").encode("utf-8")


def commit_log_without_worktree(rec: dict, cfg: dict, holder: Path, run: Runner = subprocess.run,
                                root: Path = ROOT) -> str:
    """CHG-TW-029: add this run's record to the log branch with git plumbing (temporary index, hash-object,
    write-tree, commit-tree, compare-and-swap update-ref), because the branch is checked out in another worktree
    and git refuses a second checkout of it. Never forces, rebases, resets or removes any worktree.

    The other worktree's index and files are then moved forward to the new commit with a two-tree read-tree
    merge, which refuses rather than overwrite local changes there. If that fails, the branch is moved back to
    where it was (only if it still points at this run's commit), so the other worktree is not left out of step.
    """
    branch = cfg["log_branch"]
    ref = f"refs/heads/{branch}"
    old = _git(["rev-parse", "--verify", ref], root, run)
    prev = run(["git", "show", f"{old}:nightly/results.csv"], cwd=root, capture_output=True, timeout=300)
    previous_csv = (prev.stdout if isinstance(prev.stdout, bytes) else (prev.stdout or "").encode("utf-8")) \
        if prev.returncode == 0 else None
    with tempfile.TemporaryDirectory(prefix="tw-log-index-") as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index")}
        _git_raw(["read-tree", old], root, run, env=env)
        for path, data in _record_files(rec, previous_csv).items():
            blob = _git_raw(["hash-object", "-w", "--stdin"], root, run, data=data).decode().strip()
            _git_raw(["update-index", "--add", "--cacheinfo", f"100644,{blob},{path}"], root, run, env=env)
        tree = _git_raw(["write-tree"], root, run, env=env).decode().strip()
    msg = f"nightly {rec['date_sast']} {rec['trigger']}: {rec['result']} (CHG-TW-007)"
    new = _git(["-c", f"user.name={PUBLISHER_NAME}", "-c", f"user.email={PUBLISHER_EMAIL}",
                "commit-tree", tree, "-p", old, "-m", msg], root, run)
    _git(["update-ref", "-m", msg, ref, new, old], root, run)  # compare-and-swap: fails if the branch moved
    try:
        _git_raw(["read-tree", "-m", "-u", old, new], holder, run)
    except (RuntimeError, OSError) as e:
        back = run(["git", "update-ref", "-m", "CHG-TW-029: undo, log worktree not moved forward", ref, old, new],
                   cwd=root, capture_output=True, text=True, timeout=300)
        undone = "branch moved back" if back.returncode == 0 else "branch NOT moved back (it moved on)"
        raise RuntimeError(f"log branch is checked out in another worktree with local changes there; {undone}; {e}")
    if cfg.get("push_log") is True:
        _git(["push", "origin", branch], root, run)  # plain push, never force; push_log stays false until the owner's GO
        return "committed and pushed (log branch checked out in another worktree)"
    return "committed (not pushed; log branch checked out in another worktree)"


def commit_log(rec: dict, cfg: dict, run: Runner = subprocess.run, root: Path = ROOT,
               worktree: Path = LOG_WORKTREE) -> str:
    branch = cfg["log_branch"]
    if not (worktree / ".git").exists():
        holder = _log_branch_worktree(branch, run, root)
        if holder is not None and holder.resolve() != worktree.resolve():
            if holder.resolve() == root.resolve():
                # This checkout itself has the log branch checked out: moving its files forward would swap
                # the working tree to the log branch's files. Refuse and leave everything as it is.
                raise RuntimeError("log branch is checked out in this checkout itself; log not committed")
            if holder.is_dir():
                return commit_log_without_worktree(rec, cfg, holder, run, root)
            # The registered worktree's directory is gone (stale registration): drop only stale registrations.
            _git(["worktree", "prune"], root, run)
    wt = ensure_log_worktree(branch, run, root, worktree)
    write_record(rec, wt / "nightly")
    _git(["add", "-A"], wt, run)
    _git(["commit", "-q", "-m", f"nightly {rec['date_sast']} {rec['trigger']}: {rec['result']} (CHG-TW-007)"], wt, run)
    if cfg.get("push_log") is True:
        _git(["push", "origin", cfg["log_branch"]], wt, run)
        return "committed and pushed"
    return "committed (not pushed)"


def run_nightly(*, publish_flag: bool = False, manual: bool = False, site_dir: Path | None = None,
                cfg: dict | None = None, run: Runner = subprocess.run, live: Callable = cl.check_live,
                refresh: Callable | None = None, build: Callable | None = None, now: Callable = None,
                fetch: Callable | None = None,
                log_commit: bool = True, nightly_dir: Path = NIGHTLY_DIR, staging: Path = STAGING,
                sleep: Callable = time.sleep) -> dict:
    now = now or (lambda: datetime.now(SAST))
    cfg = cfg or load_config()
    started = now()
    rec: dict = {"date_sast": started.strftime("%Y-%m-%d"), "started_sast": started.isoformat(timespec="seconds"),
                 "trigger": "manual" if manual else "scheduled", "refresh": "not run", "build": "not run",
                 "gate": "not run", "tracked_clean": "not run", "publish": "not run", "check_live": "not run",
                 "check_live_failed": "", "content_sha256": "", "steps": {},
                 "fetch_errors": {"count": 0, "by_kind": {}, "note": "check_live not run"}}
    ok = True
    try:
        rec["repo_head"] = _git(["rev-parse", "HEAD"], ROOT, run)
        rec["branch"] = _git(["rev-parse", "--abbrev-ref", "HEAD"], ROOT, run)
        if _git(["status", "--porcelain", "--untracked-files=no"], ROOT, run):
            raise RuntimeError("tracked files have local changes before the run")
        if not manual and rec["branch"] != "main":
            # The routine runs in its own clean checkout of main, never in a development worktree.
            raise RuntimeError("a scheduled run must be on main in the nightly checkout")
    except Exception as e:  # noqa: BLE001
        rec["steps"]["preflight"] = f"FAIL: {e}"
        ok = False
    manifest = None
    fetch_ok = True
    fetch_amber = False
    fetched = None
    if ok and cfg.get("fetch_enabled") is True:
        try:
            if fetch is None:
                from tw.config import load_config as load_dev, ocds_input_path
                from tw import ocds_delta
                try:
                    pinned = ocds_input_path(load_dev())
                except FileNotFoundError:
                    pinned = None
                fetched = ocds_delta.run_fetch(pinned_path=pinned)
            else:
                fetched = fetch()
            rec["steps"]["fetch"] = fetched
            gaps = fetched.get("notices_unreadable_skipped", 0)
            if fetched.get("outcome") == "fail":
                rec["fetch"] = f"FAIL: {fetched.get('fail_reason') or 'zero pages read'}"
                fetch_ok = False
            elif fetched.get("complete"):
                rec["fetch"] = "PASS"
            else:
                # Reviewers' proposal (pending the owner's decision): a fetch gap (time or request cap, unreadable
                # notices, HTTP 5xx) is AMBER, with the counts and skips; it is not a night FAIL.
                if fetched.get("time_budget_stop"):
                    what = "was not started (the run-time budget was used up before robots.txt)"
                else:
                    what = "has skipped notices" if fetched.get("complete_with_skips") else "is incomplete"
                rec["fetch"] = (f"AMBER: the window {what} (releases {fetched.get('releases_fetched_this_run', 0)}, "
                                f"skipped notices {gaps})")
                if fetched.get("gap_unknown_before"):
                    rec["fetch"] += f"; earliest notice read {fetched['gap_unknown_before']}"
                fetch_amber = True
        except Exception as e:  # noqa: BLE001
            rec["fetch"] = f"FAIL: {type(e).__name__}"
            fetch_ok = False
    else:
        rec["fetch"] = "not run (fetch not enabled)" if ok else "not run"
    if ok:
        try:
            if refresh is None:
                from tw.classification_report import run as classify
                from tw.config import load_config as load_dev, ocds_input_path
                try:
                    ocds = ocds_input_path(load_dev())
                except FileNotFoundError:
                    ocds = None
                nightly_dir.mkdir(parents=True, exist_ok=True)
                classify(report_path=nightly_dir / "classification-report.md", ocds_path=ocds)
            else:
                refresh()
            rec["refresh"] = "PASS"
        except Exception as e:  # noqa: BLE001
            rec["refresh"] = f"FAIL: {type(e).__name__}"
            ok = False
    if ok:
        try:
            if build is None:
                from tw.site_build import run_build
                result = run_build(staging)  # CHG-TW-027: the fetch date is never wired into the retrieval stamp
            else:
                result = build(staging)
            rec["build"] = "PASS"
            rec["content_sha256"] = result["content_sha256"]
            rec["steps"]["counts"] = {"rows_total": result["rows_total"], "group_counts": result["group_counts"],
                                      "year_counts": result["year_counts"]}
            rec["steps"]["scans"] = result["scans"]
            rec["gate"] = "PASS" if result["scans_clean"] and result["rows_total"] == sum(result["group_counts"].values()) else "FAIL"
            manifest = json.loads((staging / "manifest.json").read_text(encoding="utf-8"))
            ok = rec["gate"] == "PASS"
        except Exception as e:  # noqa: BLE001
            rec["build"] = f"FAIL: {type(e).__name__}"
            ok = False
    try:
        rec["tracked_clean"] = "PASS" if not _git(["status", "--porcelain", "--untracked-files=no"], ROOT, run) else "FAIL"
    except Exception:  # noqa: BLE001
        rec["tracked_clean"] = "FAIL"
    ok = ok and rec["tracked_clean"] == "PASS"
    if not publish_allowed(cfg, publish_flag):
        rec["publish"] = "dry-run (publish not enabled)"
    elif not ok:
        rec["publish"] = "refused (an earlier step failed)"
    elif rec.get("branch") != "main":
        # Any publish, manual runs included, needs this repository (GrokForum/tenderwatch-sa) on main.
        rec["publish"] = "refused (not on main)"
        ok = False
    else:
        try:
            rec["publish"] = publish_to_site(staging, site_dir or default_site_dir(cfg), cfg,
                                             publish_flag, rec["date_sast"], run)
        except Exception as e:  # noqa: BLE001
            rec["publish"] = f"FAIL: {e}"
            ok = False
    # Live check: always run, so a night with a broken build still records the state of the live site.
    results = live(cfg["site_url"], expected=manifest)
    if rec["publish"].startswith("published"):
        deadline = time.monotonic() + float(cfg.get("pages_wait_seconds", 600))
        while cl.overall(results) != cl.PASS and time.monotonic() < deadline:
            sleep(30)
            results = live(cfg["site_url"], expected=manifest)
    rec["check_live"] = cl.overall(results)
    rec["check_live_failed"] = ";".join(f"{c}: {d}" for c, s, d in results if s != cl.PASS)
    rec["fetch_errors"] = live_fetch_errors(results)  # CHG-TW-009: never silent; counted in the record
    rec["steps"]["check_live"] = [list(r) for r in results]
    ok = ok and rec["check_live"] == cl.PASS and manifest is not None and fetch_ok
    rec["result"] = "FAIL" if not ok else ("AMBER" if fetch_amber else "PASS")
    rec["finished_sast"] = now().isoformat(timespec="seconds")
    write_record(rec, nightly_dir)
    if log_commit:
        try:
            rec["log"] = commit_log(rec, cfg, run)
        except Exception as e:  # noqa: BLE001
            rec["log"] = f"FAIL: {e}"
    return rec


FETCH_ERROR_RE = re.compile(r"\[fetch error: ([a-z_]+)\]")


def live_fetch_errors(results: list) -> dict:
    """CHG-TW-009: count the live checks that failed because a fetch failed, by kind (TLS certificate etc.)."""
    kinds: dict[str, int] = {}
    for r in results:
        m = FETCH_ERROR_RE.search(str(r[2])) if len(r) > 2 else None
        if m:
            kinds[m.group(1)] = kinds.get(m.group(1), 0) + 1
    return {"count": sum(kinds.values()), "by_kind": dict(sorted(kinds.items()))}


def streak(rows: list[dict], today: str) -> dict:
    """Green nights in a row, ending today or yesterday (a night not run yet today does not break it).

    Only the first scheduled run on main per date counts; a missing date, or a FAIL, ends the streak.
    """
    first: dict[str, dict] = {}
    for r in rows:
        if r.get("trigger") == "scheduled" and r.get("branch") == "main" and r["date_sast"] not in first:
            first[r["date_sast"]] = r
    day = datetime.strptime(today, "%Y-%m-%d").date()
    if today not in first:
        day -= timedelta(days=1)
    n, nights = 0, []
    while True:
        r = first.get(day.isoformat())
        if not r or r.get("result") != "PASS":
            break
        n += 1
        nights.append(day.isoformat())
        day -= timedelta(days=1)
    return {"streak": n, "nights": sorted(nights), "reaches_14": n >= 14}
