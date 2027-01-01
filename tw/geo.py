"""Shared geography and site metadata: shared geography key for tender buyers (shared groundwork).

Pins the watch-directory geography reference (tag geo-v1.0.0) through geo-ref.lock.json and joins each
buyer to (mdb_code, mdb_vintage) against the vendored copy of sa_geo_municipalities.json.

Rules (shared groundwork plan, shared geography specification):
- mdb_code is the string exactly as published in the reference table; it is never built from a name.
- A buyer is municipal when its name matches the reference table (name_short or name_official, with or
  without "Local", "District" or "Metropolitan" and "Municipality"), when it is listed in the reviewed
  alias table (config/geo_buyer_aliases.json), or when its name reads as a municipality.
- A municipal buyer that cannot be matched gets mdb_code null and geo_reason "unmatched_municipal".
- A buyer that is not municipal gets mdb_code null and geo_reason "not_municipal".
- Province codes are normalised to {EC, FS, GP, KZN, LP, MP, NC, NW, WC}; an unknown province fails closed.
- Nothing is fetched: only the vendored copy is read, and its SHA-256 must match the lock.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Iterable, Mapping

ROOT = Path(__file__).resolve().parents[1]
LOCK_PATH = ROOT / "geo-ref.lock.json"
ALIASES_PATH = ROOT / "config" / "geo_buyer_aliases.json"

PINNED_TAG = "geo-v1.0.0"
PINNED_COMMIT = "5174759ec5e18638d671f523521a4ebffddc5503"
PINNED_VINTAGE = "2021"
GEO_FILE = "sa_geo_municipalities.json"

PROVINCE_CODES = ("EC", "FS", "GP", "KZN", "LP", "MP", "NC", "NW", "WC")

PROVINCE_NAMES = {
    "EC": "Eastern Cape",
    "FS": "Free State",
    "GP": "Gauteng",
    "KZN": "KwaZulu-Natal",
    "LP": "Limpopo",
    "MP": "Mpumalanga",
    "NC": "Northern Cape",
    "NW": "North West",
    "WC": "Western Cape",
}
UNASSIGNED_PROVINCE_LABEL = "National / unassigned"

MATCHED = "matched"
NOT_MUNICIPAL = "not_municipal"
UNMATCHED_MUNICIPAL = "unmatched_municipal"
GEO_REASONS = (None, NOT_MUNICIPAL, UNMATCHED_MUNICIPAL)

BUYERS_GEO_FILE = "buyers_geo.json"

# Reviewed province lookup: names, codes and known source variants.
_PROVINCE_LOOKUP = {
    "eastern cape": "EC", "ec": "EC",
    "free state": "FS", "fs": "FS",
    "gauteng": "GP", "gp": "GP", "gt": "GP",
    "kwazulu natal": "KZN", "kwa zulu natal": "KZN", "kzn": "KZN", "kz": "KZN",
    "limpopo": "LP", "lp": "LP", "lim": "LP",
    "mpumalanga": "MP", "mp": "MP",
    "northern cape": "NC", "nc": "NC",
    "north west": "NW", "northwest": "NW", "nw": "NW",
    "western cape": "WC", "wc": "WC",
}
# Values that mean "no province" (national sphere), mapped to null.
_NO_PROVINCE = {"", "national"}

# A buyer name that reads as a municipality (broader than the I1 financial-year pattern, so that
# source typos such as "Munucipality" are still treated as municipal and reported as unmatched).
# "Municipal" as an adjective (national bodies with "Municipal" in their name) does not count.
MUNICIPAL_NAME_RE = re.compile(
    r"(?i)(\bmunicipality\b|\bmunicipalities\b|\bmunucip\w*|\bmetropolitan\b|^city of )"
)

_SUFFIXES = (
    "",
    " municipality",
    " local municipality",
    " district municipality",
    " metropolitan municipality",
    " metro municipality",
)


class GeoError(AssertionError):
    """The geography pin, reference table or a province value is unusable; the build stops."""


def _norm(s: str | None) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    s = s.casefold().replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def normalise_province(value: str | None) -> str | None:
    """Canonical province code, or None for a missing value or the national sphere.

    Unknown strings raise GeoError (fail closed).
    """
    if value is None:
        return None
    key = _norm(value)
    if key in _NO_PROVINCE:
        return None
    if key in _PROVINCE_LOOKUP:
        return _PROVINCE_LOOKUP[key]
    raise GeoError(f"unknown province value ({len(str(value))} chars); not building")


def _province_from_buyer_prefix(buyer: str) -> str | None:
    """Provincial departments are published as "<Province> - <Department>"; use that prefix only."""
    m = re.match(r"^\s*([^\-\u2013:]+?)\s*[-\u2013:]\s*\S", buyer or "")
    if not m:
        return None
    key = _norm(m.group(1))
    return _PROVINCE_LOOKUP.get(key)


def load_lock(path: Path | None = None) -> dict:
    path = LOCK_PATH if path is None else Path(path)
    if not path.is_file():
        raise GeoError("geo-ref.lock.json missing; not building")
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise GeoError("geo-ref.lock.json unreadable; not building") from None
    if lock.get("tag") != PINNED_TAG or lock.get("commit_sha") != PINNED_COMMIT:
        raise GeoError("geo-ref.lock.json is not pinned to the expected tag and commit; not building")
    if lock.get("mdb_vintage") != PINNED_VINTAGE:
        raise GeoError("geo-ref.lock.json mdb_vintage is not the pinned vintage; not building")
    if tuple(lock.get("province_codes") or ()) != PROVINCE_CODES:
        raise GeoError("geo-ref.lock.json province_codes differ from the canonical nine; not building")
    entry = (lock.get("files") or {}).get(GEO_FILE) or {}
    if not re.fullmatch(r"[0-9a-f]{64}", str(entry.get("sha256") or "")):
        raise GeoError("geo-ref.lock.json has no sha256 for the municipalities table; not building")
    rel = entry.get("vendored_path")
    if not isinstance(rel, str) or rel.startswith("/") or ".." in Path(rel).parts:
        raise GeoError("geo-ref.lock.json vendored_path is not a relative path inside the repository")
    return lock


def load_reference(lock_path: Path | None = None, root: Path | None = None) -> list[dict]:
    """Load and verify the vendored municipalities table for the pinned vintage."""
    root = ROOT if root is None else Path(root)
    lock = load_lock(lock_path)
    entry = lock["files"][GEO_FILE]
    p = root / entry["vendored_path"]
    if not p.is_file():
        raise GeoError("vendored geography table missing; not building")
    data = p.read_bytes()
    if hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise GeoError("vendored geography table does not match geo-ref.lock.json sha256; not building")
    try:
        rows = json.loads(data.decode("utf-8"))
    except ValueError:
        raise GeoError("vendored geography table is not JSON; not building") from None
    out = []
    for r in rows:
        if r.get("mdb_vintage") != lock["mdb_vintage"]:
            continue
        if r.get("province_code") not in PROVINCE_CODES:
            raise GeoError("reference table has a non-canonical province code; not building")
        if not isinstance(r.get("mdb_code"), str) or not r["mdb_code"]:
            raise GeoError("reference table has an empty mdb_code; not building")
        out.append(r)
    if not out:
        raise GeoError("reference table has no rows for the pinned vintage; not building")
    return out


def _index(reference: Iterable[Mapping]) -> dict[str, set[str]]:
    idx: dict[str, set[str]] = {}
    for g in reference:
        keys = {g.get("name_official") or ""}
        short = g.get("name_short") or ""
        if short:
            keys |= {short + s for s in _SUFFIXES}
            if not _norm(short).startswith("city of "):
                keys.add("city of " + short)
        for k in keys:
            nk = _norm(k)
            if nk:
                idx.setdefault(nk, set()).add(g["mdb_code"])
    return idx


def load_aliases(path: Path | None = None, reference: Iterable[Mapping] | None = None) -> dict[str, str]:
    path = ALIASES_PATH if path is None else Path(path)
    if not path.is_file():
        raise GeoError("config/geo_buyer_aliases.json missing; not building")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise GeoError("config/geo_buyer_aliases.json unreadable; not building") from None
    if data.get("mdb_vintage") != PINNED_VINTAGE:
        raise GeoError("alias table vintage differs from the pinned vintage; not building")
    aliases = data.get("aliases")
    if not isinstance(aliases, dict):
        raise GeoError("alias table: 'aliases' must be an object; not building")
    if reference is not None:
        codes = {g["mdb_code"] for g in reference}
        bad = [k for k, v in aliases.items() if v not in codes]
        if bad:
            raise GeoError(f"alias table: {len(bad)} code(s) not in the pinned reference; not building")
    return dict(aliases)


def join_buyers(buyers: Iterable[str], *, lock_path: Path | None = None, root: Path | None = None,
                aliases_path: Path | None = None) -> dict:
    """Join buyers to the pinned geography key. Returns {"buyers": [...], "summary": {...}}."""
    reference = load_reference(lock_path, root)
    aliases = load_aliases(aliases_path, reference)
    idx = _index(reference)
    by_code = {g["mdb_code"]: g for g in reference}
    vintage = PINNED_VINTAGE
    out = []
    for buyer in sorted({b for b in buyers if b and b.strip()}):
        codes = idx.get(_norm(buyer), set())
        code = None
        basis = None
        if len(codes) == 1:
            code, basis = next(iter(codes)), "reference_name"
        elif buyer in aliases:
            code, basis = aliases[buyer], "reviewed_alias"
        if code is not None:
            g = by_code[code]
            out.append({
                "buyer": buyer, "mdb_code": code, "mdb_vintage": vintage,
                "province_code": normalise_province(g["province_code"]),
                "municipality_category": g.get("category"),
                "geo_status": MATCHED, "geo_reason": None, "match_basis": basis,
            })
            continue
        municipal = bool(MUNICIPAL_NAME_RE.search(buyer)) or buyer in aliases or len(codes) > 1
        out.append({
            "buyer": buyer, "mdb_code": None, "mdb_vintage": None,
            "province_code": None if municipal else _province_from_buyer_prefix(buyer),
            "municipality_category": None,
            "geo_status": UNMATCHED_MUNICIPAL if municipal else NOT_MUNICIPAL,
            "geo_reason": UNMATCHED_MUNICIPAL if municipal else NOT_MUNICIPAL,
            "match_basis": None,
        })
    return {"buyers": out, "summary": summarise(out)}


def summarise(joined: Iterable[Mapping]) -> dict:
    joined = list(joined)
    counts = {MATCHED: 0, UNMATCHED_MUNICIPAL: 0, NOT_MUNICIPAL: 0}
    provinces: dict[str, int] = {}
    for j in joined:
        counts[j["geo_status"]] = counts.get(j["geo_status"], 0) + 1
        pc = j.get("province_code")
        if pc is not None:
            if pc not in PROVINCE_CODES:
                raise GeoError("non-canonical province code in geo join; not building")
            provinces[pc] = provinces.get(pc, 0) + 1
    if sum(counts.values()) != len(joined):
        raise GeoError("geo join counts do not add up; not building")
    return {
        "buyers_total": len(joined),
        "matched": counts[MATCHED],
        "unmatched_municipal": counts[UNMATCHED_MUNICIPAL],
        "not_municipal": counts[NOT_MUNICIPAL],
        "provinces_covered": sorted(provinces),
        "buyers_by_province": dict(sorted(provinces.items())),
    }


def render_buyers_geo(joined: Mapping, lock: Mapping | None = None) -> str:
    lock = load_lock() if lock is None else lock
    doc = {
        "schema": "tenderwatch.buyers-geo/v1",
        "status": "DRAFT",
        "geo_ref": {
            "source_repo": lock["source_repo"],
            "tag": lock["tag"],
            "commit_sha": lock["commit_sha"],
            "mdb_vintage": lock["mdb_vintage"],
            "sha256": lock["files"][GEO_FILE]["sha256"],
        },
        "summary": joined["summary"],
        "buyers": joined["buyers"],
    }
    return json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

def province_row_coverage(rows: Iterable[Mapping], joined: Mapping) -> list[dict]:
    """National eTenders reliability improvements: counts-only award-row and buyer coverage by canonical province code.

    Uses the already-verified buyer geography join so every row is accounted for under one of the
    nine canonical province codes or under province_code null (national/unassigned buyers).
    Never emits supplier names. Fails closed if counts do not add up or a province code is invalid.
    """
    by_buyer: dict[str, tuple[str | None, str]] = {}
    for entry in joined.get("buyers") or []:
        pc = entry.get("province_code")
        if pc is not None and pc not in PROVINCE_CODES:
            raise GeoError("non-canonical province code in geo join; not building")
        by_buyer[entry["buyer"]] = (pc, entry["geo_status"])

    buckets: dict[str | None, dict] = {}
    total_rows = 0
    for r in rows:
        total_rows += 1
        buyer = (r.get("buyer_name") or "").strip()
        pc, status = by_buyer.get(buyer, (None, NOT_MUNICIPAL))
        if pc is not None and pc not in PROVINCE_CODES:
            raise GeoError("non-canonical province code in row coverage; not building")
        b = buckets.setdefault(pc, {"buyers": set(), "municipal_buyers": set(), "rows": 0})
        if buyer:
            b["buyers"].add(buyer)
            if status == MATCHED:
                b["municipal_buyers"].add(buyer)
        b["rows"] += 1

    ordered_keys: list[str | None] = [pc for pc in PROVINCE_CODES if pc in buckets]
    if None in buckets:
        ordered_keys.append(None)

    out = [
        {
            "province_code": pc,
            "province_name": PROVINCE_NAMES[pc] if pc is not None else UNASSIGNED_PROVINCE_LABEL,
            "buyers": len(buckets[pc]["buyers"]),
            "municipal_buyers": len(buckets[pc]["municipal_buyers"]),
            "rows": buckets[pc]["rows"],
        }
        for pc in ordered_keys
    ]
    if sum(e["rows"] for e in out) != total_rows:
        raise GeoError("province row coverage counts do not add up; not building")
    return out
