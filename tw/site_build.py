"""Draft register site: load the DEV inputs, build the site and run the public-file scans."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from tw.classification_report import withheld_names
from tw.config import load_config, existing_classified
from tw.popia_names import apply_auto_holds, one_person_reason, write_review_candidates
from tw.public_scan import run_all
from tw.site import UnsafeBuild, build_rows, build_site, load_lookups, shown_names

ROOT = Path(__file__).resolve().parents[1]
WAREHOUSE = ROOT / "data" / "local" / "warehouse"
CLASSIFIED = WAREHOUSE / "awards_classified_suppliers.jsonl"
CITY = WAREHOUSE / "city_register.jsonl"
LOOKUPS = ROOT / "data" / "local" / "lookups.csv"
HOLDS = ROOT / "data" / "local" / "popia_holds.json"  # git-ignored; never committed (local privacy holds)
REVIEW_CANDIDATES = ROOT / "data" / "local" / "popia_review_candidates.csv"  # git-ignored (one-person business-name masking)
HOLD_KEYS = {"ocid", "award_id", "basis", "name_key"}
# Words too common to count as a name in the basis check (legal forms and trade words).
# Tracked config, fail closed if missing (privacy and wording maintenance). A word from this list is not
# exempted when it also occurs in the held supplier's own name.
GENERIC_WORDS_PATH = ROOT / "config" / "generic_words.txt"


def load_generic_words(path: Path | None = None) -> frozenset[str]:
    """Load the tracked generic-words list. A missing, unreadable or empty file stops the build."""
    path = GENERIC_WORDS_PATH if path is None else path
    if not path.is_file():
        raise UnsafeBuild("generic words file missing: config/generic_words.txt; not building")
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as e:
        raise UnsafeBuild(f"generic words file unreadable: {e.__class__.__name__}") from None
    words: set[str] = set()
    for line in raw.splitlines():
        s = line.strip().lower()
        if not s or s.startswith("#"):
            continue
        if not s.isalpha():
            raise UnsafeBuild("generic words file: a word must be letters only")
        words.add(s)
    if not words:
        raise UnsafeBuild("generic words file is empty; not building")
    return frozenset(words)


MIN_HOLDS = 3  # holds decided so far (owner, 19 Nov 2026); a shorter local file stops the build
EXPECTED_ROWS = 291


def _jsonl(p: Path) -> list[dict]:
    with p.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _date_only(s: str | None) -> str | None:
    return s[:10] if s and len(s) >= 10 and s[4] == "-" and s[7] == "-" else None


def load_holds(path: Path | None = None) -> list[dict]:
    """Local privacy holds: POPIA holds from the git-ignored local file, keyed by award record (ocid and award_id).

    The file is never committed (the repository is to be open-sourced, and a record id next to a hold basis
    would let anyone look the name up in the public eTenders data). It is seeded once into each checkout,
    the nightly clone included. A missing, unreadable or short file stops the build (fail closed).
    """
    path = HOLDS if path is None else path
    if not path.is_file():
        raise UnsafeBuild("holds file missing: seed data/local/popia_holds.json (local privacy holds); not building")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise UnsafeBuild(f"holds file unreadable: {e.__class__.__name__}") from None
    holds = data.get("holds") if isinstance(data, dict) else None
    if not isinstance(holds, list):
        raise UnsafeBuild("holds file: 'holds' must be a list")
    seen = set()
    out = []
    for i, h in enumerate(holds):
        if not isinstance(h, dict):
            raise UnsafeBuild(f"holds file entry {i}: not an object")
        extra = set(h) - HOLD_KEYS
        if extra:
            raise UnsafeBuild(f"holds file entry {i}: unexpected keys {sorted(extra)}")
        ocid = h.get("ocid")
        award = h.get("award_id")
        basis = h.get("basis")
        if not isinstance(ocid, str) or not re.fullmatch(r"ocds-[a-z0-9]+-[0-9]+", ocid.strip(), flags=re.ASCII):
            raise UnsafeBuild(f"holds file entry {i}: ocid missing or malformed")
        award = str(award).strip() if isinstance(award, (str, int)) and not isinstance(award, bool) else ""
        if not re.fullmatch(r"[1-9][0-9]*", award, flags=re.ASCII):
            raise UnsafeBuild(f"holds file entry {i}: award_id must be a positive whole number")
        if not isinstance(basis, str) or not basis.strip():
            raise UnsafeBuild(f"holds file entry {i}: basis is required")
        name_key = h.get("name_key")
        if not isinstance(name_key, str) or not name_key.strip():
            raise UnsafeBuild(f"holds file entry {i}: name_key is required (second detail, local privacy holds rev 3)")
        key = (ocid.strip(), award)
        if key in seen:
            raise UnsafeBuild(f"holds file entry {i}: duplicate award record")
        seen.add(key)
        out.append({"ocid": key[0], "award_id": key[1], "basis": basis.strip(), "name_key": name_key.strip()})
    if len(out) < MIN_HOLDS:
        raise UnsafeBuild(f"holds file has {len(out)} holds, fewer than the {MIN_HOLDS} decided; not building")
    return out


def _names_of(row: dict) -> set[str]:
    names = {row.get("supplier_name"), row.get("legal_name"), row.get("name_key")}
    names.update((row.get("city_names_linked") or "").split(";"))
    return {n.strip().lower() for n in names if isinstance(n, str) and len(n.strip()) >= 4}


def _name_words(row: dict) -> set[str]:
    """Words of four or more letters in a row's names (for example a surname).

    Generic trade words that occur in this row's names stay in the set: they are not
    exempted for that supplier (privacy and wording maintenance).
    """
    words: set[str] = set()
    for n in _names_of(row):
        words.update(re.findall(r"[^\W\d_]{4,}", n))
    return words


def apply_holds(rows: list[dict], holds: list[dict]) -> int:
    """Set popia_hold on every listed award record.

    Stops the build when a listed record is missing from the input, when it is not a Confirmed row (a hold
    must never move a check-queue or withheld row into a shown group), when the record's name key does not
    match the hold's (second detail), or when a basis carries any supplier name from the input or any
    four-letter-plus word of the held supplier's own name (for example a surname).
    """
    generic = load_generic_words()
    index: dict[tuple[str, str], list[dict]] = {}
    every_name: set[str] = set()
    for r in rows:
        index.setdefault((str(r.get("ocid") or ""), str(r.get("award_id") or "")), []).append(r)
        every_name |= _names_of(r)
    n = 0
    for h in holds:
        basis = h["basis"].lower()
        if any(name in basis for name in every_name):
            raise UnsafeBuild("a hold basis contains a supplier name")
        hits = index.get((h["ocid"], h["award_id"]))
        if not hits:
            raise UnsafeBuild("a hold names an award record that is not in the input")
        for r in hits:
            if r.get("classification_status") != "confirmed_juristic":
                raise UnsafeBuild("a hold names a row that is not Confirmed; check-queue rows keep their own group")
            # Second detail (two-detail rule): the record id and the name key must both agree, so a hold on the
            # wrong record stops the build instead of masking one firm and leaving the intended one shown.
            if (r.get("name_key") or "").strip().lower() != h["name_key"].lower():
                raise UnsafeBuild("a hold's record id and name key do not agree")
            basis_words = set(re.findall(r"[^\W\d_]{4,}", basis))
            held_words = _name_words(r)
            # A generic trade word may appear in a basis only when it is not also a
            # word of this held supplier's name (generic - held_words).
            exempt = generic - held_words
            if (basis_words - exempt) & held_words:
                raise UnsafeBuild("a hold basis contains a word of the held supplier's name")
            r["popia_hold"] = True
            n += 1
    return n


def pending_names_shown_elsewhere(
    rows: list[dict],
    withheld: set[str],
    allowed: set[str],
    *,
    public_buyers: set[str] | None = None,
    static_text_up: str = "",
) -> set[str]:
    """Additional buyers / national live eTenders feed: plain-pending (no_suffix) names that are already public elsewhere.

    Exempts a no_suffix (non-personal, non-held) name only when it is:
      1. Already shown unmasked on another Confirmed row (allowed), OR
      2. A public buyer name in the register (or a single-word token appearing inside a public buyer name), OR
      3. An ultra-short (<= 2 char) token or a single-word token appearing in the site static boilerplate pages.
    A name tied to any held, personal-looking or withheld row is NEVER exempted, and every exemption is counted.
    """
    allowed_up = {a.strip().upper() for a in allowed if a and a.strip()}
    buyers_up = {b.strip().upper() for b in (public_buyers or set()) if b and b.strip()}
    buyer_tokens: set[str] = set()
    for b in buyers_up:
        buyer_tokens.update(re.findall(r"[A-Z0-9]+", b))
    static_tokens = set(re.findall(r"[A-Z0-9]+", static_text_up)) if static_text_up else set()
    blocked: set[str] = set()
    for r in rows:
        if r.get("classification_status") == "confirmed_juristic" and not r.get("popia_hold"):
            continue
        plain_pending = (r.get("classification_status") == "check_queue" and r.get("queue_reason") == "no_suffix"
                         and not r.get("popia_hold"))
        if not plain_pending:
            names = {r.get("supplier_name"), r.get("legal_name"), *(r.get("city_names_linked") or "").split(";")}
            blocked |= {n.strip().upper() for n in names if isinstance(n, str) and n.strip()}
    exempt: set[str] = set()
    for w in withheld:
        wu = w.strip().upper()
        if not wu or wu in blocked:
            continue
        if wu in allowed_up or wu in buyers_up:
            exempt.add(w)
        elif public_buyers is not None and len(wu) <= 2:
            exempt.add(w)
        elif " " not in wu and (wu in buyer_tokens or wu in static_tokens):
            exempt.add(w)
    return exempt


def load_inputs(extra_rows: list[dict] | None = None, *, etenders_retrieved: str | None = None) -> dict:
    """The City DEV export (exactly EXPECTED_ROWS rows), plus additional buyers national rows when given."""
    classified = existing_classified(CLASSIFIED)
    if not classified.is_file():
        raise FileNotFoundError("DEV export missing: run scripts/run_supplier_classification.py first")
    rows = _jsonl(classified)
    if len(rows) != EXPECTED_ROWS:
        raise ValueError(f"expected {EXPECTED_ROWS} rows in the DEV export, got {len(rows)}")
    if extra_rows:
        city_keys = {(r.get("ocid"), r.get("award_id"), r.get("name_key")) for r in rows}
        if any((r.get("ocid"), r.get("award_id"), r.get("name_key")) in city_keys for r in extra_rows):
            raise UnsafeBuild("a national row repeats a City row; not building")
        rows = rows + [dict(r) for r in extra_rows]
    holds_applied = apply_holds(rows, load_holds())  # before withheld_names, so the scans also look for held names
    auto_holds = apply_auto_holds(rows)  # one-person business names, also before withheld_names
    write_review_candidates(rows, REVIEW_CANDIDATES)
    city = _jsonl(CITY) if CITY.is_file() else []
    city_meta = {}
    for c in city:
        if c.get("source_url"):
            city_meta.setdefault(c["source_url"], {"retrieved": _date_only(c.get("retrieved_at"))})
    cfg = load_config()
    retrieved = _date_only(etenders_retrieved) or _date_only(cfg["etenders_ocds"].get("publicfunds_fetched_at_sast")) or ""
    digest = hashlib.sha256(classified.read_bytes()).hexdigest()
    all_names = {r.get("supplier_name") for r in rows} | {c.get("supplier_name") for c in city}
    all_names = {n.strip() for n in all_names if n and n.strip()}
    return {"rows": rows, "city_meta": city_meta, "etenders_retrieved": retrieved, "input_sha256": digest,
            "withheld": withheld_names(rows), "all_names": all_names, "lookups": load_lookups(LOOKUPS),
            "holds_applied": holds_applied, "auto_holds": auto_holds}


def _replace_dir(tmp_dir: Path, out_dir: Path) -> None:
    if not out_dir.exists():
        os.replace(tmp_dir, out_dir)
        return
    backup = Path(tempfile.mkdtemp(prefix=f".{out_dir.name or 'site'}.old-", dir=out_dir.parent))
    backup.rmdir()
    os.replace(out_dir, backup)
    try:
        os.replace(tmp_dir, out_dir)
    except BaseException:
        if not out_dir.exists() and backup.exists():
            os.replace(backup, out_dir)
        raise
    shutil.rmtree(backup, ignore_errors=True)


def run_build(out_dir: Path, *, extra_rows: list[dict] | None = None,
              municipal_buyers: set[str] | None = None,
              etenders_retrieved: str | None = None) -> dict:
    inp = load_inputs(extra_rows, etenders_retrieved=etenders_retrieved)
    if extra_rows:  # the input hash covers the national rows too
        h = hashlib.sha256(inp["input_sha256"].encode())
        for r in extra_rows:
            h.update(json.dumps(r, sort_keys=True).encode("utf-8"))
        inp["input_sha256"] = h.hexdigest()
    target = Path(out_dir).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix=f".{target.name or 'site'}.tmp-", dir=target.parent))
    try:
        manifest = build_site(inp["rows"], tmp_dir, lookups=inp["lookups"], city_meta=inp["city_meta"],
                              etenders_retrieved=inp["etenders_retrieved"], input_sha256=inp["input_sha256"],
                              municipal_buyers=municipal_buyers)
        model = build_rows(inp["rows"], lookups=inp["lookups"], city_meta=inp["city_meta"],
                           etenders_retrieved=inp["etenders_retrieved"], municipal_buyers=municipal_buyers)
        allowed = shown_names(model["rows"])
        # One-person business-name masking gate: no shown name may read as a person's name (defence in depth behind apply_auto_holds).
        if any(one_person_reason(n) == "personal_stem" for n in allowed):
            raise UnsafeBuild("a shown supplier name reads as a person's name (one-person business-name masking); not building")
        static_up = ""
        if extra_rows:
            for rel in ("404.html", "method/index.html", "method/registration-numbers/index.html", "privacy/index.html"):
                sp = tmp_dir / rel
                if sp.is_file():
                    static_up += " " + sp.read_text(encoding="utf-8", errors="replace").upper()
        exempt = (
            pending_names_shown_elsewhere(
                inp["rows"],
                inp["withheld"],
                allowed,
                public_buyers=set(model["buyers"]),
                static_text_up=static_up,
            )
            if extra_rows
            else set()
        )
        scans = run_all(
            tmp_dir,
            withheld=inp["withheld"] - exempt,
            all_names=inp["all_names"] - exempt,
            allowed=allowed,
            public_buyers=set(model["buyers"]) if extra_rows else (),
        )
        _replace_dir(tmp_dir, target)
    finally:
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir, ignore_errors=True)
    return {
        "build": "OK",
        "rows_total": manifest["rows_total"],
        "buyers": len(model["buyers"]),
        "group_counts": manifest["group_counts"],
        "year_counts": manifest["year_counts"],
        "content_sha256": manifest["content_sha256"],
        "input_sha256": manifest["input_sha256"],
        "lookups_loaded": len(inp["lookups"]),
        "holds_applied": inp["holds_applied"],
        "auto_holds": inp["auto_holds"],
        "names_scanned": {"withheld": len(inp["withheld"]) - len(exempt), "all": len(inp["all_names"]),
                          "shown_unmasked": len(allowed), "pending_names_shown_elsewhere": len(exempt)},
        "scans": {k: len(v) for k, v in scans.items()},
        "scan_findings": scans,
        "scans_clean": not any(scans.values()),
    }
