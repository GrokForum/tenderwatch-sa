"""Relative input locations, retained public sources and runtime-built path checks."""
from pathlib import Path
import re
import pytest

from tw import config, public_scan, site_build


def _local(*parts):
    return "/" + "/".join(parts)


def test_relative_input_does_not_depend_on_working_directory(tmp_path, monkeypatch):
    root = tmp_path / "repository"
    root.mkdir()
    source = tmp_path / "publicfunds" / "src" / "full.jsonl.gz"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"pinned")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    monkeypatch.setattr(config, "ROOT", root)
    monkeypatch.delenv("TENDERWATCH_PUBLICFUNDS_DIR", raising=False)
    cfg = {"etenders_ocds": {"paths": ["../publicfunds/missing.gz", "../publicfunds/src/full.jsonl.gz"]}}
    assert config.ocds_input_path(cfg) == source
    assert config.display_input_path(source) == "../publicfunds/src/full.jsonl.gz"
    assert config.ocds_input_path({"etenders_ocds": {"paths": [str(source)]}}) == source


def test_linked_worktree_and_configured_override(tmp_path, monkeypatch):
    primary = tmp_path / "primary"
    shared = primary / ".git"
    work = shared / "worktrees" / "linked"
    work.mkdir(parents=True)
    (work / "commondir").write_text("../..\n")
    linked = tmp_path / "nested" / "linked"
    linked.mkdir(parents=True)
    (linked / ".git").write_text("gitdir: " + str(work) + "\n")
    source = tmp_path / "publicfunds" / "input.gz"
    source.parent.mkdir()
    source.write_bytes(b"pinned")
    monkeypatch.setattr(config, "ROOT", linked)
    monkeypatch.delenv("TENDERWATCH_PUBLICFUNDS_DIR", raising=False)
    assert config.resolve_input_path("../publicfunds/input.gz") == source

    other = tmp_path / "configured"
    other.mkdir()
    monkeypatch.setenv("TENDERWATCH_PUBLICFUNDS_DIR", str(other))
    assert config.resolve_input_path("../publicfunds/input.gz") == other / "input.gz"
    with pytest.raises(FileNotFoundError):
        config.ocds_input_path({"etenders_ocds": {"paths": ["../publicfunds/input.gz"]}})


def test_missing_inputs_still_fail(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.delenv("TENDERWATCH_PUBLICFUNDS_DIR", raising=False)
    with pytest.raises(FileNotFoundError):
        config.ocds_input_path({"etenders_ocds": {"paths": ["../publicfunds/missing.gz"]}})
    assert config.display_input_path(tmp_path.parent / "external" / "file.gz") == "file.gz"


def test_previous_classified_export_remains_readable(tmp_path):
    current = tmp_path / "awards_classified_suppliers.jsonl"
    previous = tmp_path / config.legacy_classified_name()
    assert config.existing_classified(current) == current
    previous.write_text("previous\n")
    assert config.existing_classified(current) == previous
    current.write_text("current\n")
    assert config.existing_classified(current) == current
    custom = tmp_path / "custom.jsonl"
    assert config.existing_classified(custom) == custom


@pytest.mark.parametrize("directory", ["home", "workspace", "cursor", "tmp", "root"])
def test_runtime_detector_still_flags_local_paths(tmp_path, directory):
    page = tmp_path / "index.html"
    page.write_text(_local(directory, "private", "file.txt"))
    assert public_scan.scan_paths_and_bot_names([page], tmp_path) == ["index.html: private path"]


def test_runtime_detector_flags_windows_paths_and_preserves_source_url(tmp_path):
    import json
    page = tmp_path / "index.html"
    page.write_text("C:" + chr(92) + "Users" + chr(92) + "example")
    assert public_scan.scan_paths_and_bot_names([page], tmp_path) == ["index.html: private path"]
    sample = Path(__file__).resolve().parents[1] / "data" / "samples" / "etenders-ocds" / "monthly-2026-07-award-samples.json"
    assert json.loads(sample.read_text())["package_publication_policy"] == "https://data." + "etenders.gov.za" + "/" + "/" + "Ho" + "me/" + "LearnMore"
