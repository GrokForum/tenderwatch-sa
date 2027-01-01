"""Preservation of site repository files and commit identities."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tw import nightly
from tests.test_nightly import CFG, FakeRun, _build_ok, _g, _heads, _init_identity, _live_pass, _now, _site_pair


REPOSITORY_FILES = (
    ".github/CODEOWNERS",
    ".github/workflows/pr-check.yml",
    ".github/requirements-ci.txt",
    "changes/CHG-KEEP.md",
    "tests/test_site.py",
    "LICENSE",
    "LICENSE-DATA",
    "COMMERCIAL.md",
    "README.md",
    "_config.yml",
)


def test_publish_dry_run_and_publish_preserve_repository_files(tmp_path: Path):
    origin, site_dir, staging = _site_pair(tmp_path)
    for rel in REPOSITORY_FILES:
        path = site_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"repository file: {rel}\n", encoding="utf-8")
    _g("add", "--", *REPOSITORY_FILES, cwd=site_dir)
    _g("commit", "-q", "-m", "add repository files", cwd=site_dir)
    _g("push", "-q", "origin", "main", cwd=site_dir)
    before = {rel: (site_dir / rel).read_bytes() for rel in REPOSITORY_FILES}
    head = _heads(origin)

    rec = nightly.run_nightly(publish_flag=True, cfg=CFG, run=FakeRun(), live=_live_pass, refresh=lambda: None,
                              build=_build_ok, now=_now, log_commit=False, nightly_dir=tmp_path / "n",
                              staging=staging, site_dir=site_dir)
    assert rec["publish"] == "dry-run (publish not enabled)"
    with pytest.raises(nightly.PublishRefused):
        nightly.publish_to_site(staging, site_dir, CFG, True, "2026-11-20", allowed_remotes={str(origin)})
    assert _heads(origin) == head
    assert {rel: (site_dir / rel).read_bytes() for rel in REPOSITORY_FILES} == before

    status = nightly.publish_to_site(staging, site_dir, {**CFG, "publish_enabled": True}, True, "2026-11-20",
                                     allowed_remotes={str(origin)})
    assert status.startswith("published")
    for rel in REPOSITORY_FILES:
        assert (site_dir / rel).read_bytes() == before[rel]
        committed = subprocess.run(["git", "show", f"main:{rel}"], cwd=origin, capture_output=True, check=True).stdout
        assert committed == before[rel]
        assert not (staging / rel).exists(), rel
    ident = subprocess.run(["git", "log", "-1", "--format=%an <%ae>|%cn <%ce>", "main"], cwd=origin,
                           capture_output=True, text=True, check=True).stdout.strip()
    expected = "GrokForum <319833888+GrokForum@users.noreply.github.com>"
    assert ident == f"{expected}|{expected}"


@pytest.mark.parametrize("rel", REPOSITORY_FILES)
@pytest.mark.parametrize("action", ["delete", "rewrite"])
def test_publish_refuses_changed_repository_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rel, action):
    origin, site_dir, staging = _site_pair(tmp_path)
    path = site_dir / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("original repository file\n", encoding="utf-8")
    _g("add", "--", rel, cwd=site_dir)
    _g("commit", "-q", "-m", "add repository file", cwd=site_dir)
    _g("push", "-q", "origin", "main", cwd=site_dir)
    head = _heads(origin)
    original = nightly.shutil.copyfile

    def tamper(src, dst, *args, **kwargs):
        result = original(src, dst, *args, **kwargs)
        if action == "delete":
            path.unlink(missing_ok=True)
        else:
            path.write_text("changed repository file\n", encoding="utf-8")
        return result

    monkeypatch.setattr(nightly.shutil, "copyfile", tamper)
    with pytest.raises(nightly.PublishRefused, match="publish must not modify"):
        nightly.publish_to_site(staging, site_dir, {**CFG, "publish_enabled": True}, True, "2026-11-20",
                                allowed_remotes={str(origin)})
    assert _heads(origin) == head


def test_log_commits_use_the_repository_identity(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _g("init", "-q", "-b", "main", cwd=repo)
    _init_identity(repo)
    (repo / "a.txt").write_text("x")
    _g("add", "a.txt", cwd=repo)
    _g("commit", "-q", "-m", "init", cwd=repo)
    rec = {"trigger": "manual", "branch": "main", "result": "PASS",
           "started_sast": "2026-11-20T04:10:00+02:00", "date_sast": "2026-11-20"}
    nightly.commit_log(rec, CFG, root=repo, worktree=repo / "data" / "local" / "nightly-log")
    ident = subprocess.run(["git", "log", "-1", "--format=%an <%ae>|%cn <%ce>", "ops/nightly-log"], cwd=repo,
                           capture_output=True, text=True, check=True).stdout.strip()
    expected = "GrokForum <319833888+GrokForum@users.noreply.github.com>"
    assert ident == f"{expected}|{expected}"
