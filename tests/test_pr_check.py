"""Pull-request workflow, repository ownership and local-only file checks."""
from __future__ import annotations

import subprocess
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "pr-check.yml"


def _guard(root: Path) -> subprocess.CompletedProcess:
    text = WORKFLOW.read_text(encoding="utf-8")
    step = text.split("      - name: Check that local-only files are absent\n", 1)[1]
    body = step.split("python3 - <<'PY'\n", 1)[1].split("\n          PY", 1)[0]
    return subprocess.run(["python3", "-c", textwrap.dedent(body)], cwd=root, capture_output=True, text=True,
                          timeout=30)


def _repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, capture_output=True)
    (tmp_path / "index.html").write_text("public page\n", encoding="utf-8")
    subprocess.run(["git", "add", "index.html"], cwd=tmp_path, check=True, capture_output=True)
    return tmp_path


def test_repository_ownership_and_read_only_check():
    assert (ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8") == "/.github/ @GrokForum\n"
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "  pull_request:\n    branches: [main]\n  workflow_dispatch:" in text
    assert "    name: pr-check / build-and-test\n" in text
    assert "\npermissions:\n  contents: read\n" in text
    assert "    permissions:\n      contents: read\n" in text
    assert "persist-credentials: false" in text
    assert "timeout-minutes:" in text
    assert "github.event.pull_request.number || github.ref" in text
    assert "--require-hashes -r .github/requirements-ci.txt" in text
    assert "python -m pytest -q -p no:cacheprovider" in text
    for line in text.splitlines():
        if "uses:" in line:
            ref = line.split("@", 1)[1].split()[0]
            assert len(ref) == 40 and all(ch in "0123456789abcdef" for ch in ref), line
    for word in ("secrets.", "pull_request_target", "git push", "upload-artifact", "deploy-pages",
                 "configure-pages", "contents: write", "write-all", "--publish"):
        assert word not in text, word


def test_local_only_guard_accepts_public_files(tmp_path: Path):
    p = _guard(_repo(tmp_path))
    assert p.returncode == 0, p.stdout + p.stderr


LOCAL_ONLY = [
    "service.env",
    ".env",
    ".env.production",
    "drafts-local/note.txt",
    "private-evidence/record.txt",
    "private_evidence.txt",
    "sample.local.txt",
    "nested/SAMPLE.LOCAL.JSON",
    "data/local/record.json",
    "data/raw/record.json",
]


@pytest.mark.parametrize("rel", LOCAL_ONLY)
@pytest.mark.parametrize("tracked", [False, True])
def test_local_only_guard_rejects_files(tmp_path: Path, rel: str, tracked: bool):
    root = _repo(tmp_path)
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("synthetic\n", encoding="utf-8")
    if tracked:
        subprocess.run(["git", "add", "-f", "--", rel], cwd=root, check=True, capture_output=True)
        path.unlink()
    p = _guard(root)
    assert p.returncode != 0
    assert "Unexpected local-only files" in p.stderr
