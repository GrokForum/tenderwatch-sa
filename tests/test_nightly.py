"""CHG-TW-007: nightly run, publish locks, live check, results log and streak. Invented names only."""
from __future__ import annotations

import csv
import functools
import http.server
import json
import subprocess
import threading
from datetime import datetime
from pathlib import Path

import pytest

from tw import check_live as cl
from tw import nightly, site
from tests.test_site_build import fixture_rows


# --- a local site server (plain http; TLS verification is the only part not exercised here) ---

class _Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):  # quiet
        pass

    def send_error(self, code, message=None, explain=None):
        if code == 404:
            body = (Path(self.directory) / "404.html").read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().send_error(code, message, explain)


@pytest.fixture()
def served(tmp_path: Path):
    root = tmp_path / "www"
    manifest = site.build_site(fixture_rows(), root, etenders_retrieved="2026-10-19")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Handler, directory=str(root)))
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    yield url, root, manifest
    srv.shutdown()


def _fetch(url):
    return cl.make_fetch(url, retries=0, timeout=5, verify_tls=False)


def test_check_live_passes_on_a_good_site(served):
    url, _root, manifest = served
    res = cl.check_live(url, expected=manifest, fetch=_fetch(url))
    assert cl.overall(res) == cl.PASS, res
    assert {c for c, _, _ in res} >= {"tls_home", "page:/", "page:/method/",
                                       "page:/method/registration-numbers/", "page:/privacy/", "not_found", "robots",
                                       "privacy_page", "manifest", "files"}


def test_check_live_fails_when_live_differs_from_tonight(served):
    url, _root, manifest = served
    res = dict((c, s) for c, s, _ in cl.check_live(url, expected={**manifest, "content_sha256": "0" * 64}, fetch=_fetch(url)))
    assert res["manifest"] == cl.FAIL


def test_check_live_catches_missing_draft_noindex_robots_and_tampering(served):
    url, root, manifest = served
    p = root / "method" / "index.html"
    p.write_text(p.read_text().replace("<strong>DRAFT.</strong>", "").replace("noindex, nofollow", "index"))
    (root / "robots.txt").write_text("User-agent: *\nAllow: /\n")
    (root / "register.csv").write_text("tampered\n")
    res = dict((c, s) for c, s, _ in cl.check_live(url, expected=manifest, fetch=_fetch(url)))
    assert res["page:/method/"] == res["robots"] == res["files"] == cl.FAIL
    assert res["page:/"] == cl.PASS


def test_check_live_placeholder_fails(served):
    url, root, _ = served
    (root / "index.html").write_text("<html><meta name=\"robots\" content=\"noindex,nofollow\">Coming soon</html>")
    (root / "manifest.json").unlink()
    res = dict((c, s) for c, s, _ in cl.check_live(url, fetch=_fetch(url)))
    assert res["page:/"] == res["manifest"] == res["files"] == cl.FAIL


def test_check_live_tls_failure_is_a_fail():
    def bad(_url):
        raise ConnectionError("TLS certificate verification failed")
    res = cl.check_live("https://example.invalid", fetch=bad)
    # CHG-TW-009: the fetch error is classified in the detail, so the run record can count it.
    assert res == [("tls_home", cl.FAIL, "TLS certificate verification failed [fetch error: tls_certificate]")]
    assert cl.overall(res) == cl.FAIL
    assert cl.overall([]) == cl.FAIL


# --- fake git runner ------------------------------------------------------------

class FakeRun:
    def __init__(self, *, dirty: bool = False):
        self.calls: list[list[str]] = []
        self.dirty = dirty

    def __call__(self, cmd, cwd=None, capture_output=True, text=True, timeout=None):
        self.calls.append(list(cmd))
        out = ""
        if cmd[:3] == ["git", "rev-parse", "HEAD"]:
            out = "a" * 40
        elif cmd[:3] == ["git", "rev-parse", "--abbrev-ref"]:
            out = "main"
        elif cmd[:3] == ["git", "status", "--porcelain"] and self.dirty:
            out = " M README.md"
        return subprocess.CompletedProcess(cmd, 0, out, "")

    def pushed(self) -> bool:
        return any(c[:2] == ["git", "push"] for c in self.calls)


CFG = {"site_url": "https://tenderwatch.example", "site_repo": "GrokForum/tenderwatch-site", "publish_enabled": False,
       "push_log": False, "log_branch": "ops/nightly-log", "pages_wait_seconds": 0}


def _build_ok(staging: Path):
    m = site.build_site(fixture_rows(), staging, etenders_retrieved="2026-10-19")
    return {"content_sha256": m["content_sha256"], "rows_total": 9, "group_counts": m["group_counts"],
            "year_counts": m["year_counts"], "scans": {"pii": 0}, "scans_clean": True}


def _live_pass(url, expected=None):
    return [("tls_home", cl.PASS, "HTTP 200"), ("manifest", cl.PASS, "DRAFT")]


def _live_tls_fail(url, expected=None):
    return [("tls_home", cl.FAIL, "TLS certificate verification failed")]


def _now():
    return datetime(2026, 11, 20, 4, 10, tzinfo=nightly.SAST)


@pytest.mark.parametrize("enabled,flag,allowed", [(False, False, False), (False, True, False), (True, False, False), (True, True, True)])
def test_publish_needs_both_locks(enabled, flag, allowed):
    assert nightly.publish_allowed({**CFG, "publish_enabled": enabled}, flag) is allowed


def test_committed_config_keeps_publish_and_log_push_off():
    cfg = nightly.load_config()
    assert cfg["publish_enabled"] is False and cfg["push_log"] is False
    assert cfg["site_url"] == "https://tenderwatch.grokforum.site"


def test_publish_to_site_refuses_when_disabled(tmp_path: Path):
    run = FakeRun()
    with pytest.raises(nightly.PublishRefused):
        nightly.publish_to_site(tmp_path, tmp_path, CFG, True, "2026-11-20", run)
    assert run.calls == []


def test_dry_run_never_pushes_even_with_publish_flag(tmp_path: Path):
    run = FakeRun()
    rec = nightly.run_nightly(publish_flag=True, cfg=CFG, run=run, live=_live_pass, refresh=lambda: None,
                              build=_build_ok, now=_now, log_commit=False, nightly_dir=tmp_path / "n",
                              staging=tmp_path / "s")
    assert rec["publish"] == "dry-run (publish not enabled)"
    assert not run.pushed()
    assert rec["result"] == "PASS"  # live serves tonight's build (stubbed)


def test_night_fails_on_tls_failure_and_is_recorded(tmp_path: Path):
    rec = nightly.run_nightly(cfg=CFG, run=FakeRun(), live=_live_tls_fail, refresh=lambda: None, build=_build_ok,
                              now=_now, log_commit=False, nightly_dir=tmp_path / "n", staging=tmp_path / "s")
    assert rec["result"] == "FAIL" and rec["check_live"] == "FAIL"
    rows = list(csv.DictReader((tmp_path / "n" / "results.csv").open()))
    assert rows[0]["date_sast"] == "2026-11-20" and rows[0]["result"] == "FAIL"
    assert "TLS certificate" in rows[0]["check_live_failed"]
    assert json.loads((tmp_path / "n" / "2026-11-20.json").read_text())["result"] == "FAIL"


def test_gate_failure_refuses_publish_and_fails_the_night(tmp_path: Path):
    def build_bad(staging):
        r = _build_ok(staging)
        return {**r, "scans": {"pii": 1}, "scans_clean": False}
    run = FakeRun()
    rec = nightly.run_nightly(publish_flag=True, cfg={**CFG, "publish_enabled": True}, run=run, live=_live_pass,
                              refresh=lambda: None, build=build_bad, now=_now, log_commit=False,
                              nightly_dir=tmp_path / "n", staging=tmp_path / "s")
    assert rec["gate"] == "FAIL" and rec["publish"].startswith("refused") and rec["result"] == "FAIL"
    assert not run.pushed()


def test_dirty_tree_fails_preflight(tmp_path: Path):
    rec = nightly.run_nightly(cfg=CFG, run=FakeRun(dirty=True), live=_live_pass, refresh=lambda: None,
                              build=_build_ok, now=_now, log_commit=False, nightly_dir=tmp_path / "n",
                              staging=tmp_path / "s")
    assert rec["result"] == "FAIL" and rec["refresh"] == "not run"


def test_manual_run_recorded_separately(tmp_path: Path):
    rec = nightly.run_nightly(manual=True, cfg=CFG, run=FakeRun(), live=_live_pass, refresh=lambda: None,
                              build=_build_ok, now=_now, log_commit=False, nightly_dir=tmp_path / "n",
                              staging=tmp_path / "s")
    assert rec["trigger"] == "manual"
    assert (tmp_path / "n" / "2026-11-20-manual-041000.json").is_file()


# --- real git: publish fast-forward and the log branch ---------------------------

def _g(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def _init_identity(repo: Path):
    _g("config", "user.name", "Test Author", cwd=repo)
    _g("config", "user.email", "test@example.invalid", cwd=repo)


def test_publish_fast_forwards_the_site_when_enabled(tmp_path: Path):
    origin = tmp_path / "GrokForum" / "tenderwatch-site.git"
    origin.parent.mkdir(parents=True)
    _g("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    seed = tmp_path / "seed"
    _g("clone", "-q", str(origin), str(seed), cwd=tmp_path)
    _init_identity(seed)
    (seed / "CNAME").write_text("tenderwatch.example\n")
    _g("add", "CNAME", cwd=seed)
    _g("commit", "-q", "-m", "init", cwd=seed)
    _g("push", "-q", "origin", "HEAD:main", cwd=seed)
    site_dir = tmp_path / "site"
    _g("clone", "-q", str(origin), str(site_dir), cwd=tmp_path)
    _init_identity(site_dir)
    staging = tmp_path / "staging"
    site.build_site(fixture_rows(), staging, etenders_retrieved="2026-10-19")
    cfg = {**CFG, "publish_enabled": True}
    status = nightly.publish_to_site(staging, site_dir, cfg, True, "2026-11-20", allowed_remotes={str(origin)})
    assert status.startswith("published")
    log = subprocess.run(["git", "log", "--oneline", "main"], cwd=origin, capture_output=True, text=True).stdout
    assert "data: nightly build 2026-11-20 (CHG-TW-007)" in log
    ident = subprocess.run(["git", "log", "-1", "--format=%an <%ae>|%cn <%ce>", "main"], cwd=origin,
                           capture_output=True, text=True).stdout.strip()
    assert ident == "TenderWatch publisher <319833888+GrokForum@users.noreply.github.com>|TenderWatch publisher <319833888+GrokForum@users.noreply.github.com>"
    assert nightly.publish_to_site(staging, site_dir, cfg, True, "2026-11-21", allowed_remotes={str(origin)}) == "unchanged"
    assert (site_dir / "CNAME").read_text() == "tenderwatch.example\n"  # never touched


def test_publish_refuses_a_foreign_origin(tmp_path: Path):
    origin = tmp_path / "Someone" / "other.git"
    origin.parent.mkdir(parents=True)
    _g("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    site_dir = tmp_path / "site"
    _g("clone", "-q", str(origin), str(site_dir), cwd=tmp_path)
    with pytest.raises(nightly.PublishRefused):
        nightly.publish_to_site(tmp_path, site_dir, {**CFG, "publish_enabled": True}, True, "2026-11-20")


def test_log_branch_gets_one_commit_per_night_and_is_not_pushed(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _g("init", "-q", "-b", "main", cwd=repo)
    _init_identity(repo)
    (repo / "a.txt").write_text("x")
    _g("add", "a.txt", cwd=repo)
    _g("commit", "-q", "-m", "init", cwd=repo)
    wt = repo / "data" / "local" / "nightly-log"
    base = {"trigger": "scheduled", "branch": "main", "result": "PASS", "started_sast": "2026-11-20T04:10:00+02:00"}
    assert nightly.commit_log({**base, "date_sast": "2026-11-20"}, CFG, root=repo, worktree=wt) == "committed (not pushed)"
    assert nightly.commit_log({**base, "date_sast": "2026-11-21", "result": "FAIL"}, CFG, root=repo, worktree=wt) == "committed (not pushed)"
    log = subprocess.run(["git", "log", "--format=%s", "ops/nightly-log"], cwd=repo, capture_output=True, text=True).stdout
    assert log.splitlines() == ["nightly 2026-11-21 scheduled: FAIL (CHG-TW-007)", "nightly 2026-11-20 scheduled: PASS (CHG-TW-007)"]
    rows = list(csv.DictReader((wt / "nightly" / "results.csv").open()))
    assert [r["result"] for r in rows] == ["PASS", "FAIL"]
    files = subprocess.run(["git", "ls-tree", "-r", "--name-only", "ops/nightly-log"], cwd=repo, capture_output=True, text=True).stdout.split()
    assert "a.txt" not in files  # orphan branch: the log only


# --- streak ---------------------------------------------------------------------

def _r(d, result="PASS", trigger="scheduled", branch="main"):
    return {"date_sast": d, "result": result, "trigger": trigger, "branch": branch}


def test_streak_counts_first_scheduled_run_on_main():
    rows = [_r(f"2026-11-{d:02d}") for d in range(20, 31)] + [_r(f"2026-12-0{d}") for d in range(1, 4)]
    s = nightly.streak(rows, "2026-12-03")
    assert s["streak"] == 14 and s["reaches_14"] and s["nights"][0] == "2026-11-20"


def test_streak_breaks_on_fail_gap_or_manual_fix():
    rows = [_r("2026-11-20"), _r("2026-11-21", "FAIL"), _r("2026-11-21", "PASS", trigger="manual"),
            _r("2026-11-22"), _r("2026-11-23")]
    assert nightly.streak(rows, "2026-11-23")["streak"] == 2
    assert nightly.streak([_r("2026-11-20"), _r("2026-11-22")], "2026-11-22")["streak"] == 1
    assert nightly.streak([_r("2026-11-22")], "2026-11-23")["streak"] == 1  # tonight not run yet
    assert nightly.streak([_r("2026-11-22", branch="dev/x")], "2026-11-22")["streak"] == 0


def test_origin_must_match_the_github_repository_exactly():
    repo = "GrokForum/tenderwatch-site"
    for ok in ("https://github.com/GrokForum/tenderwatch-site", "https://github.com/GrokForum/tenderwatch-site.git",
               "https://github.com/GrokForum/tenderwatch-site/", "git@github.com:GrokForum/tenderwatch-site.git"):
        assert nightly.origin_matches(ok, repo), ok
    for bad in ("https://evil.example/GrokForum/tenderwatch-site", "https://github.com/x/GrokForum/tenderwatch-site",
                "https://github.com/GrokForum/tenderwatch-site-fork", "/tmp/GrokForum/tenderwatch-site.git", ""):
        assert not nightly.origin_matches(bad, repo), bad


def test_scheduled_run_refuses_a_branch_other_than_main(tmp_path: Path):
    class OnDevBranch(FakeRun):
        def __call__(self, cmd, cwd=None, capture_output=True, text=True, timeout=None):
            if cmd[:3] == ["git", "rev-parse", "--abbrev-ref"]:
                self.calls.append(list(cmd))
                return subprocess.CompletedProcess(cmd, 0, "dev/some-branch", "")
            return super().__call__(cmd, cwd, capture_output, text, timeout)
    fake = OnDevBranch()
    rec = nightly.run_nightly(cfg=CFG, run=fake, live=_live_pass, refresh=lambda: None, build=_build_ok, now=_now,
                              log_commit=False, nightly_dir=tmp_path / "n", staging=tmp_path / "s")
    assert rec["result"] == "FAIL" and "on main" in rec["steps"]["preflight"]
    assert not fake.pushed()


def _site_pair(tmp_path: Path):
    origin = tmp_path / "GrokForum" / "tenderwatch-site.git"
    origin.parent.mkdir(parents=True)
    _g("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    seed = tmp_path / "seed"
    _g("clone", "-q", str(origin), str(seed), cwd=tmp_path)
    _init_identity(seed)
    (seed / "CNAME").write_text("tenderwatch.example\n")
    _g("add", "CNAME", cwd=seed)
    _g("commit", "-q", "-m", "init", cwd=seed)
    _g("push", "-q", "origin", "HEAD:main", cwd=seed)
    site_dir = tmp_path / "site"
    _g("clone", "-q", str(origin), str(site_dir), cwd=tmp_path)
    _init_identity(site_dir)
    staging = tmp_path / "staging"
    site.build_site(fixture_rows(), staging, etenders_retrieved="2026-10-19")
    return origin, site_dir, staging


def _heads(origin: Path) -> str:
    return subprocess.run(["git", "rev-parse", "main"], cwd=origin, capture_output=True, text=True).stdout.strip()


def test_publish_refuses_a_push_url_that_differs_from_the_fetch_url(tmp_path: Path):
    origin, site_dir, staging = _site_pair(tmp_path)
    other = tmp_path / "Someone" / "other.git"
    other.parent.mkdir(parents=True)
    _g("init", "-q", "--bare", "-b", "main", str(other), cwd=tmp_path)
    _g("remote", "set-url", "--push", "origin", str(other), cwd=site_dir)
    before = _heads(origin)
    with pytest.raises(nightly.PublishRefused, match="push URL"):
        nightly.publish_to_site(staging, site_dir, {**CFG, "publish_enabled": True}, True, "2026-11-20",
                                allowed_remotes={str(origin)})
    assert _heads(origin) == before
    assert subprocess.run(["git", "rev-parse", "--verify", "-q", "main"], cwd=other, capture_output=True).returncode != 0


def test_publish_refuses_local_commits_not_on_origin(tmp_path: Path):
    origin, site_dir, staging = _site_pair(tmp_path)
    (site_dir / "stray.txt").write_text("x\n")
    _g("add", "stray.txt", cwd=site_dir)
    _g("commit", "-q", "-m", "stray", cwd=site_dir)
    before = _heads(origin)
    with pytest.raises(nightly.PublishRefused, match="not on origin/main"):
        nightly.publish_to_site(staging, site_dir, {**CFG, "publish_enabled": True}, True, "2026-11-20",
                                allowed_remotes={str(origin)})
    assert _heads(origin) == before


def test_manual_publish_off_main_is_refused(tmp_path: Path):
    class OnDevBranch(FakeRun):
        def __call__(self, cmd, cwd=None, capture_output=True, text=True, timeout=None):
            if cmd[:3] == ["git", "rev-parse", "--abbrev-ref"]:
                self.calls.append(list(cmd))
                return subprocess.CompletedProcess(cmd, 0, "dev/some-branch", "")
            return super().__call__(cmd, cwd, capture_output, text, timeout)
    fake = OnDevBranch()
    rec = nightly.run_nightly(publish_flag=True, manual=True, cfg={**CFG, "publish_enabled": True}, run=fake,
                              live=_live_pass, refresh=lambda: None, build=_build_ok, now=_now, log_commit=False,
                              nightly_dir=tmp_path / "n", staging=tmp_path / "s", site_dir=tmp_path / "site")
    assert rec["publish"] == "refused (not on main)"
    assert rec["result"] == "FAIL"
    assert not fake.pushed()
    assert not any(c[:3] == ["git", "remote", "get-url"] for c in fake.calls)


def test_default_site_dir_is_the_dedicated_nightly_clone(tmp_path: Path):
    root = tmp_path / "tenderwatch-sa-nightly"
    assert nightly.default_site_dir({"site_checkout": "tenderwatch-site-nightly"}, root) == tmp_path / "tenderwatch-site-nightly"
    assert nightly.default_site_dir({}, root).name == "tenderwatch-site-nightly"
    assert nightly.load_config()["site_checkout"] == "tenderwatch-site-nightly"


def test_missing_holds_file_fails_the_night_and_never_publishes(tmp_path: Path):
    from tw.site import UnsafeBuild

    def _build_no_holds(staging: Path):
        raise UnsafeBuild("holds file missing: seed data/local/popia_holds.json (CHG-TW-008); not building")

    fake = FakeRun()
    rec = nightly.run_nightly(publish_flag=True, cfg={**CFG, "publish_enabled": True}, run=fake, live=_live_pass,
                              refresh=lambda: None, build=_build_no_holds, now=_now, log_commit=False,
                              nightly_dir=tmp_path / "n", staging=tmp_path / "s", site_dir=tmp_path / "site")
    assert rec["build"] == "FAIL: UnsafeBuild"
    assert rec["publish"] == "refused (an earlier step failed)"
    assert rec["result"] == "FAIL"
    assert not fake.pushed()


def test_publish_leaves_the_site_changes_folder_in_place(tmp_path: Path):
    """A publish copies only managed files and must not delete changes/ (standing rule)."""
    origin = tmp_path / "GrokForum" / "tenderwatch-site.git"
    origin.parent.mkdir(parents=True)
    _g("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    seed = tmp_path / "seed"
    _g("clone", "-q", str(origin), str(seed), cwd=tmp_path)
    _init_identity(seed)
    (seed / "CNAME").write_text("tenderwatch.example\n")
    (seed / "changes").mkdir()
    (seed / "changes" / "RFC-KEEP.md").write_text("SITE CHANGES TOKEN-CHANGES\n")
    _g("add", "CNAME", "changes/RFC-KEEP.md", cwd=seed)
    _g("commit", "-q", "-m", "init with changes", cwd=seed)
    _g("push", "-q", "origin", "HEAD:main", cwd=seed)
    site_dir = tmp_path / "site"
    _g("clone", "-q", str(origin), str(site_dir), cwd=tmp_path)
    _init_identity(site_dir)
    staging = tmp_path / "staging"
    site.build_site(fixture_rows(), staging, etenders_retrieved="2026-10-19")
    cfg = {**CFG, "publish_enabled": True}
    status = nightly.publish_to_site(staging, site_dir, cfg, True, "2026-11-20", allowed_remotes={str(origin)})
    assert status.startswith("published")
    assert (site_dir / "changes" / "RFC-KEEP.md").read_text(encoding="utf-8") == "SITE CHANGES TOKEN-CHANGES\n"
    assert (site_dir / "CNAME").read_text() == "tenderwatch.example\n"
    assert (site_dir / "health-line.js").is_file()


def test_assert_site_keep_catches_a_deleted_changes_file(tmp_path: Path):
    (tmp_path / "changes").mkdir()
    (tmp_path / "changes" / "RFC-KEEP.md").write_text("SITE CHANGES TOKEN-CHANGES\n")
    (tmp_path / "LICENSE").write_text("LIC\n")
    snap = nightly.snapshot_site_keep(tmp_path)
    assert "changes" in snap and "LICENSE" in snap
    (tmp_path / "changes" / "RFC-KEEP.md").unlink()
    with pytest.raises(nightly.PublishRefused, match="changes/RFC-KEEP.md"):
        nightly.assert_site_keep(tmp_path, snap)


def test_publish_to_site_consults_site_keep(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Removing the SITE_KEEP snapshot or check from publish_to_site must fail this test."""
    calls: list[str] = []
    orig_snap = nightly.snapshot_site_keep
    orig_assert = nightly.assert_site_keep
    monkeypatch.setattr(nightly, "snapshot_site_keep", lambda d: calls.append("snap") or orig_snap(d))
    monkeypatch.setattr(nightly, "assert_site_keep", lambda d, s: calls.append("assert") or orig_assert(d, s))

    origin = tmp_path / "GrokForum" / "tenderwatch-site.git"
    origin.parent.mkdir(parents=True)
    _g("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    seed = tmp_path / "seed"
    _g("clone", "-q", str(origin), str(seed), cwd=tmp_path)
    _init_identity(seed)
    (seed / "CNAME").write_text("tenderwatch.example\n")
    (seed / "changes").mkdir()
    (seed / "changes" / "RFC-KEEP.md").write_text("SITE CHANGES TOKEN-CHANGES\n")
    _g("add", "CNAME", "changes/RFC-KEEP.md", cwd=seed)
    _g("commit", "-q", "-m", "init with changes", cwd=seed)
    _g("push", "-q", "origin", "HEAD:main", cwd=seed)
    site_dir = tmp_path / "site"
    _g("clone", "-q", str(origin), str(site_dir), cwd=tmp_path)
    _init_identity(site_dir)
    staging = tmp_path / "staging"
    site.build_site(fixture_rows(), staging, etenders_retrieved="2026-10-19")
    cfg = {**CFG, "publish_enabled": True}
    status = nightly.publish_to_site(staging, site_dir, cfg, True, "2026-11-20", allowed_remotes={str(origin)})
    assert status.startswith("published")
    assert calls == ["snap", "assert"]
    assert "changes" in nightly.SITE_KEEP
    assert "_config.yml" in nightly.SITE_KEEP
    assert (site_dir / "changes" / "RFC-KEEP.md").read_text(encoding="utf-8") == "SITE CHANGES TOKEN-CHANGES\n"



# --- CHG-TW-029: the log branch is checked out in another worktree -------------------

def _log_repo_with_branch_held_elsewhere(tmp_path: Path):
    """A repository whose log branch is checked out in a worktree that belongs to a second (linked) worktree,
    as on 11 Dec 2026. Returns (repo, holder)."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _g("init", "-q", "-b", "main", cwd=repo)
    _init_identity(repo)
    (repo / "a.txt").write_text("x")
    _g("add", "a.txt", cwd=repo)
    _g("commit", "-q", "-m", "init", cwd=repo)
    base = {"trigger": "manual", "branch": "main", "result": "PASS", "started_sast": "2026-12-09T18:08:34+02:00"}
    other = tmp_path / "other-dev"
    _g("worktree", "add", "-q", str(other), "-b", "dev/other", cwd=repo)
    nightly.commit_log({**base, "date_sast": "2026-12-09"}, CFG, root=other,
                       worktree=other / "data" / "local" / "nightly-log")
    holder = other / "data" / "local" / "nightly-log"
    assert (holder / ".git").exists()
    assert not (repo / "data" / "local" / "nightly-log").exists()
    return repo, holder


def _log_tip(repo: Path) -> str:
    return subprocess.run(["git", "rev-parse", "ops/nightly-log"], cwd=repo, capture_output=True, text=True).stdout.strip()


def _show(repo: Path, path: str) -> bytes:
    return subprocess.run(["git", "show", f"ops/nightly-log:{path}"], cwd=repo, capture_output=True).stdout


def test_log_commit_succeeds_when_log_branch_is_checked_out_in_another_worktree(tmp_path: Path):
    repo, holder = _log_repo_with_branch_held_elsewhere(tmp_path)
    before = _log_tip(repo)
    rec = {"trigger": "scheduled", "branch": "main", "result": "PASS", "date_sast": "2026-12-11",
           "started_sast": "2026-12-11T14:20:01+02:00"}
    status = nightly.commit_log(rec, CFG, root=repo, worktree=repo / "data" / "local" / "nightly-log")
    assert status == "committed (not pushed; log branch checked out in another worktree)"
    tip = _log_tip(repo)
    assert tip != before
    parent = subprocess.run(["git", "rev-parse", "ops/nightly-log^"], cwd=repo, capture_output=True, text=True).stdout.strip()
    assert parent == before  # forward only: the new commit sits on the old tip
    log = subprocess.run(["git", "log", "--format=%s", "ops/nightly-log"], cwd=repo, capture_output=True, text=True).stdout
    assert log.splitlines()[0] == "nightly 2026-12-11 scheduled: PASS (CHG-TW-007)"
    # same content as the worktree path writes
    rows = list(csv.DictReader(_show(repo, "nightly/results.csv").decode().splitlines()))
    assert [r["date_sast"] for r in rows] == ["2026-12-09", "2026-12-11"]
    assert _show(repo, "nightly/2026-12-11.json") == (json.dumps(rec, indent=2, sort_keys=True) + "\n").encode()
    files = subprocess.run(["git", "ls-tree", "-r", "--name-only", "ops/nightly-log"], cwd=repo, capture_output=True, text=True).stdout.split()
    assert "a.txt" not in files and "README.md" in files
    ident = subprocess.run(["git", "log", "-1", "--format=%an <%ae>|%cn <%ce>", "ops/nightly-log"], cwd=repo,
                           capture_output=True, text=True).stdout.strip()
    assert ident == f"{nightly.PUBLISHER_NAME} <{nightly.PUBLISHER_EMAIL}>|{nightly.PUBLISHER_NAME} <{nightly.PUBLISHER_EMAIL}>"
    # the other worktree is kept, still holds the branch, is moved forward and is clean
    listing = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=repo, capture_output=True, text=True).stdout
    assert str(holder) in listing
    assert subprocess.run(["git", "rev-parse", "HEAD"], cwd=holder, capture_output=True, text=True).stdout.strip() == tip
    assert subprocess.run(["git", "status", "--porcelain"], cwd=holder, capture_output=True, text=True).stdout == ""
    assert (holder / "nightly" / "2026-12-11.json").is_file()
    assert not (repo / "data" / "local" / "nightly-log").exists()  # no second checkout was made
    # the holding worktree can still add its own next record on top, without losing this one
    nightly.commit_log({**rec, "date_sast": "2026-12-18"}, CFG, root=holder.parent.parent.parent, worktree=holder)
    rows = list(csv.DictReader(_show(repo, "nightly/results.csv").decode().splitlines()))
    assert [r["date_sast"] for r in rows] == ["2026-12-09", "2026-12-11", "2026-12-18"]
    assert _show(repo, "nightly/2026-12-11.json")


def test_log_commit_bytes_match_the_worktree_path(tmp_path: Path):
    """The plumbing path writes byte-identical files to the normal worktree path, for scheduled and manual runs."""
    recs = [{"trigger": "scheduled", "branch": "main", "result": "PASS", "date_sast": "2026-12-11",
             "started_sast": "2026-12-11T14:20:01+02:00"},
            {"trigger": "manual", "branch": "main", "result": "FAIL", "date_sast": "2026-12-11",
             "started_sast": "2026-12-11T15:01:02+02:00"}]
    (tmp_path / "held").mkdir()
    repo, holder = _log_repo_with_branch_held_elsewhere(tmp_path / "held")
    plain = tmp_path / "plain" / "repo"
    plain.mkdir(parents=True)
    _g("init", "-q", "-b", "main", cwd=plain)
    _init_identity(plain)
    (plain / "a.txt").write_text("x")
    _g("add", "a.txt", cwd=plain)
    _g("commit", "-q", "-m", "init", cwd=plain)
    nightly.commit_log({"trigger": "manual", "branch": "main", "result": "PASS", "date_sast": "2026-12-09",
                        "started_sast": "2026-12-09T18:08:34+02:00"}, CFG, root=plain,
                       worktree=plain / "data" / "local" / "nightly-log")
    for rec in recs:
        nightly.commit_log(rec, CFG, root=repo, worktree=repo / "data" / "local" / "nightly-log")
        nightly.commit_log(rec, CFG, root=plain, worktree=plain / "data" / "local" / "nightly-log")
        a = subprocess.run(["git", "rev-parse", "ops/nightly-log^{tree}"], cwd=repo, capture_output=True, text=True).stdout
        b = subprocess.run(["git", "rev-parse", "ops/nightly-log^{tree}"], cwd=plain, capture_output=True, text=True).stdout
        assert a == b


def test_log_commit_refuses_when_the_other_log_worktree_has_local_changes(tmp_path: Path):
    repo, holder = _log_repo_with_branch_held_elsewhere(tmp_path)
    csv_path = holder / "nightly" / "results.csv"
    csv_path.write_text(csv_path.read_text() + "local,edit\n")
    before = _log_tip(repo)
    rec = {"trigger": "scheduled", "branch": "main", "result": "PASS", "date_sast": "2026-12-11",
           "started_sast": "2026-12-11T14:20:01+02:00"}
    with pytest.raises(RuntimeError, match="another worktree"):
        nightly.commit_log(rec, CFG, root=repo, worktree=repo / "data" / "local" / "nightly-log")
    assert _log_tip(repo) == before  # moved back: the branch is where it was
    assert csv_path.read_text().endswith("local,edit\n")  # the other worktree's edit is kept
    assert not (holder / "nightly" / "2026-12-11.json").exists()
    assert holder.is_dir()


def test_log_commit_elsewhere_never_pushes_while_push_log_is_false(tmp_path: Path):
    repo, holder = _log_repo_with_branch_held_elsewhere(tmp_path)
    calls: list[list[str]] = []

    def spy(cmd, **kw):
        calls.append(list(cmd))
        return subprocess.run(cmd, **kw)

    rec = {"trigger": "scheduled", "branch": "main", "result": "PASS", "date_sast": "2026-12-11",
           "started_sast": "2026-12-11T14:20:01+02:00"}
    nightly.commit_log(rec, CFG, run=spy, root=repo, worktree=repo / "data" / "local" / "nightly-log")
    assert not any(c[:2] == ["git", "push"] for c in calls)
    flat = [" ".join(c) for c in calls]
    assert not any((" --force" in f or " -f " in f or "rebase" in f or "reset" in f or "worktree remove" in f
                    or "worktree prune" in f) for f in flat)
    assert nightly.load_config()["push_log"] is False


def test_log_failure_is_reported_and_the_local_record_is_kept(tmp_path: Path):
    def boom(rec, cfg, run):
        raise RuntimeError("git worktree failed (128)")
    import tw.nightly as n
    orig = n.commit_log
    n.commit_log = boom
    try:
        rec = nightly.run_nightly(manual=True, cfg=CFG, run=FakeRun(), live=_live_pass, refresh=lambda: None,
                                  build=_build_ok, now=_now, log_commit=True, nightly_dir=tmp_path / "n",
                                  staging=tmp_path / "s")
    finally:
        n.commit_log = orig
    assert rec["log"] == "FAIL: git worktree failed (128)"
    assert (tmp_path / "n" / "results.csv").is_file()


def test_log_commit_refuses_when_this_checkout_itself_holds_the_log_branch(tmp_path: Path):
    repo, holder = _log_repo_with_branch_held_elsewhere(tmp_path)
    _g("worktree", "remove", str(holder), cwd=holder.parent.parent.parent)
    _g("checkout", "-q", "ops/nightly-log", cwd=repo)
    before = _log_tip(repo)
    files_before = sorted(p.name for p in repo.iterdir())
    rec = {"trigger": "scheduled", "branch": "main", "result": "PASS", "date_sast": "2026-12-11",
           "started_sast": "2026-12-11T14:20:01+02:00"}
    with pytest.raises(RuntimeError, match="this checkout itself"):
        nightly.commit_log(rec, CFG, root=repo, worktree=repo / "data" / "local" / "nightly-log")
    assert _log_tip(repo) == before
    assert sorted(p.name for p in repo.iterdir()) == files_before
    assert subprocess.run(["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True).stdout == ""


def test_log_commit_recovers_from_a_stale_log_worktree_registration(tmp_path: Path):
    import shutil
    repo, holder = _log_repo_with_branch_held_elsewhere(tmp_path)
    shutil.rmtree(holder)  # the directory is gone, but git still lists the worktree
    rec = {"trigger": "scheduled", "branch": "main", "result": "PASS", "date_sast": "2026-12-11",
           "started_sast": "2026-12-11T14:20:01+02:00"}
    wt = repo / "data" / "local" / "nightly-log"
    assert nightly.commit_log(rec, CFG, root=repo, worktree=wt) == "committed (not pushed)"
    assert (wt / ".git").exists()
    log = subprocess.run(["git", "log", "--format=%s", "ops/nightly-log"], cwd=repo, capture_output=True, text=True).stdout
    assert log.splitlines()[0] == "nightly 2026-12-11 scheduled: PASS (CHG-TW-007)"
