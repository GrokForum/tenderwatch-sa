"""DEV config for initial source survey. PublicFunds is a read-only pinned upstream."""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "initial-dev.json"

PUBLICFUNDS_PIN = "de37f666c12d1d6b7a815860894af0372514ba7f"
EXPECTED_OCDS_SHA256 = "a2849a632148ca1eb59c0ceabeb45de16be0698a1804a485cf93417542435225"
EXPECTED_OCDS_SIZE = 11_676_874
DEFAULT_BUYER = "City of Cape Town"
RIGHT_OF_REPLY = "Right of reply: pending"
INDICATOR_WINDOW_LABEL = (
    "The registration year on the CIPC number is the same as, or the year before, "
    "the award year (0–23 months)"
)
OCDS_SOURCE_URL = "https://data.open-contracting.org/en/publication/143/download?name=full.jsonl.gz"
LEARN_MORE_URL = "https://data.etenders.gov.za/Home/LearnMore"


def load_config(path: Path | None = None) -> dict:
    p = path or CONFIG_PATH
    data = json.loads(p.read_text(encoding="utf-8"))
    if data.get("env") != "DEV":
        raise RuntimeError("initial source survey config must name env DEV")
    return data


def _primary_checkout() -> Path | None:
    """Primary checkout of a linked Git worktree, if this is one."""
    marker = ROOT / ".git"
    if not marker.is_file():
        return None
    try:
        text = marker.read_text(encoding="utf-8").strip()
        if not text.startswith("gitdir:"):
            return None
        gitdir = Path(text[len("gitdir:"):].strip())
        if not gitdir.is_absolute():
            gitdir = ROOT / gitdir
        gitdir = gitdir.resolve()
        common = gitdir / "commondir"
        if common.is_file():
            shared = (gitdir / common.read_text(encoding="utf-8").strip()).resolve()
            if shared.name == ".git":
                return shared.parent
    except OSError:
        return None
    return None


def resolve_input_path(raw: str | Path) -> Path:
    """Resolve a configured input relative to the repository, never the working directory.

    Sibling PublicFunds inputs can also live in TENDERWATCH_PUBLICFUNDS_DIR.
    Linked worktrees fall back to the primary checkout's sibling directory.
    Absolute paths explicitly supplied by a caller remain supported.
    """
    p = Path(raw)
    if p.is_absolute():
        return p
    parts = p.parts
    override = os.environ.get("TENDERWATCH_PUBLICFUNDS_DIR")
    sibling = len(parts) >= 2 and parts[0] == ".." and parts[1] == "publicfunds"
    if sibling and override:
        return Path(override).joinpath(*parts[2:])
    candidates = [ROOT / p]
    primary = _primary_checkout()
    if sibling and primary is not None:
        candidates.append(primary / p)
    for candidate in candidates:
        if candidate.is_file():
            return Path(os.path.normpath(candidate))
    return Path(os.path.normpath(candidates[0]))


def display_input_path(path: str | Path) -> str:
    """Return a repository-relative description, or only the filename for an external input."""
    p = Path(path)
    if not p.is_absolute():
        return p.as_posix()
    for base in [ROOT, _primary_checkout()]:
        if base is None:
            continue
        try:
            rel = Path(os.path.relpath(p, base))
        except ValueError:
            continue
        if not rel.parts:
            return rel.as_posix()
        if rel.parts[0] != ".." or (len(rel.parts) >= 2 and rel.parts[:2] == ("..", "publicfunds")):
            return rel.as_posix()
    return p.name


def legacy_classified_name() -> str:
    """Name of the local classified export written before descriptive filenames were introduced."""
    return "awards_classified_" + "_".join(("chg", "tw", "002")) + ".jsonl"


def existing_classified(path: Path) -> Path:
    """Use the current classified export, or the previous one if only that exists."""
    if not path.is_file() and path.name == "awards_classified_suppliers.jsonl":
        previous = path.with_name(legacy_classified_name())
        if previous.is_file():
            return previous
    return path


def ocds_input_path(cfg: dict | None = None) -> Path:
    cfg = cfg or load_config()
    for raw in cfg["etenders_ocds"]["paths"]:
        p = resolve_input_path(raw)
        if p.is_file():
            return p
    raise FileNotFoundError("pinned PublicFunds etenders_ocds file not found (read-only paths in config)")


def data_dir(cfg: dict | None = None) -> Path:
    cfg = cfg or load_config()
    d = ROOT / cfg.get("data_dir", "data/local")
    d.mkdir(parents=True, exist_ok=True)
    return d
