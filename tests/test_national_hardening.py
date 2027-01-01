"""National eTenders reliability improvements: national eTenders reliability improvements tests.

Covers fail-closed national live build, KZN434 municipal geo alias, counts-only province coverage
in manifest.json and national index.html, and chunked resumable look-back in tw/ocds_delta.py.
100% deterministic, zero live network calls, synthetic suppliers only.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timezone, timedelta
from pathlib import Path

import pytest

from tw import geo, national, national_live, ocds_delta as od, site, site_build
from tw.public_scan import scan_pii

ROOT = Path(__file__).resolve().parents[1]
SAST = timezone(timedelta(hours=2))
NOW = lambda: datetime(2026, 12, 27, 15, 0, tzinfo=SAST)  # noqa: E731
API = "https://ocds-api.example.test/api/OCDSReleases"
ROBOTS = "https://ocds-api.example.test/robots.txt"
CFG = {
    "rfc": "incremental eTenders fetch", "env": "DEV", "api_url": API, "robots_url": ROBOTS,
    "learn_more": "https://example.test/learn", "licence": "test licence", "user_agent": "TestAgent/0",
    "window_start": "2026-10-01", "overlap_days": 2, "page_size": 100, "pause_seconds": 0.0,
    "split_sizes": [100, 50, 25, 5, 1], "max_requests": 50, "max_runtime_seconds": 600,
    "max_consecutive_failures": 10,
}


def _row(i: int, name: str, buyer: str = 'City of Cape Town', date_s: str = '2026-10-15') -> dict:
    return {
        "ocid": f"ocds-w3-{i}",
        "award_id": str(i),
        "buyer_name": buyer,
        "tender_title": f"Tender W3-{i}",
        "tender_id": f"W3-{i}",
        "supplier_name": name,
        "name_key": name.lower(),
        "classification_status": "confirmed_juristic",
        "classification_method": "ocds_suffix",
        "popia_hold": False,
        "queue_reason": None,
        "legal_sub_type": "company",
        "legal_form_link": "same_record",
        "legal_form_fact_label": "Confirmed",
        "award_date": date_s,
        "value_amount": 125000.0,
        "value_note": None,
        "city_matches": [],
    }


# --- 1. Municipal geo completeness (KZN434 alias) & province coverage --------

def test_ubuhlebezwe_joins_kzn434_as_reviewed_alias():
    joined = geo.join_buyers(["Ubuhlebezwe Local Municipality", "Qwertyville Local Municipality"])
    by_buyer = {b["buyer"]: b for b in joined["buyers"]}
    ub = by_buyer["Ubuhlebezwe Local Municipality"]
    assert (ub["mdb_code"], ub["mdb_vintage"]) == ("KZN434", "2021")
    assert ub["province_code"] == "KZN"
    assert ub["municipality_category"] == "B"
    assert ub["geo_status"] == geo.MATCHED and ub["geo_reason"] is None
    assert ub["match_basis"] == "reviewed_alias"
    qw = by_buyer["Qwertyville Local Municipality"]
    assert qw["mdb_code"] is None and qw["geo_status"] == geo.UNMATCHED_MUNICIPAL


def test_province_row_coverage_counts_and_unassigned():
    rows = [
        _row(1, "Alpha Pumps (Pty) Ltd", "City of Cape Town"),
        _row(2, "Beta Valves (Pty) Ltd", "City of Cape Town"),
        _row(3, "Gamma Pipes (Pty) Ltd", "Ubuhlebezwe Local Municipality"),
        _row(4, "Delta Cables (Pty) Ltd", "Western Cape - Qwerty Department"),
        _row(5, "Epsilon Meters (Pty) Ltd", "Department of Invented Affairs"),
    ]
    buyers = sorted({r["buyer_name"] for r in rows})
    joined = geo.join_buyers(buyers)
    cov = geo.province_row_coverage(rows, joined)
    by_code = {c["province_code"]: c for c in cov}
    assert [c["province_code"] for c in cov] == ["KZN", "WC", None]
    assert by_code["KZN"] == {"province_code": "KZN", "province_name": "KwaZulu-Natal", "buyers": 1, "municipal_buyers": 1, "rows": 1}
    assert by_code["WC"] == {"province_code": "WC", "province_name": "Western Cape", "buyers": 2, "municipal_buyers": 1, "rows": 3}
    assert by_code[None] == {"province_code": None, "province_name": "National / unassigned", "buyers": 1, "municipal_buyers": 0, "rows": 1}
    assert sum(c["rows"] for c in cov) == len(rows)


def test_province_row_coverage_rejects_bad_province_code():
    bad_joined = {"buyers": [{"buyer": "Bad Buyer", "province_code": "XX", "geo_status": geo.NOT_MUNICIPAL}]}
    with pytest.raises(geo.GeoError, match="non-canonical"):
        geo.province_row_coverage([_row(1, "Alpha (Pty) Ltd", "Bad Buyer")], bad_joined)


def test_city_only_build_omits_national_province_table_while_national_build_renders_it(tmp_path: Path):
    city_out = tmp_path / "city"
    city_manifest = site.build_site([_row(1, "Alpha Pumps (Pty) Ltd", "City of Cape Town")], city_out, etenders_retrieved="2026-10-19")
    city_html = (city_out / "index.html").read_text(encoding="utf-8")
    assert "National coverage by province" not in city_html
    assert city_manifest["province_coverage"] == [
        {"province_code": "WC", "province_name": "Western Cape", "buyers": 1, "municipal_buyers": 1, "rows": 1}
    ]

    nat_out = tmp_path / "nat"
    nat_rows = [
        _row(1, "Alpha Pumps (Pty) Ltd", "City of Cape Town"),
        _row(2, "Gamma Pipes (Pty) Ltd", "Ubuhlebezwe Local Municipality"),
        _row(3, "Epsilon Meters (Pty) Ltd", "Department of Invented Affairs"),
    ]
    nat_manifest = site.build_site(nat_rows, nat_out, etenders_retrieved="2026-12-27")
    nat_html = (nat_out / "index.html").read_text(encoding="utf-8")
    assert "<h2>National coverage by province</h2>" in nat_html
    assert "KwaZulu-Natal (KZN)" in nat_html
    assert "Western Cape (WC)" in nat_html
    assert "National / unassigned" in nat_html
    assert sum(c["rows"] for c in nat_manifest["province_coverage"]) == 3
    assert scan_pii([nat_out / "index.html", nat_out / "manifest.json"], nat_out) == []
    privacy_html = (nat_out / "privacy" / "index.html").read_text(encoding="utf-8")
    assert 'id="shared-privacy"' in privacy_html


# --- 2. Fail-closed national live build --------------------------------------

def test_validate_delta_state_fails_closed_on_missing_or_failed_delta(tmp_path: Path):
    rows_p = tmp_path / "rows.jsonl"
    rows_p.write_text("", encoding="utf-8")

    with pytest.raises(national_live.DeltaFetchFailed, match='summary missing'):
        national_live.validate_delta_state(None, rows_p)

    with pytest.raises(national_live.DeltaFetchFailed, match='robots refusal'):
        national_live.validate_delta_state({"outcome": "fail", "fail_reason": "robots refusal"}, rows_p)

    with pytest.raises(national_live.DeltaFetchFailed, match='not ok or amber'):
        national_live.validate_delta_state({"outcome": "unknown"}, rows_p)

    with pytest.raises(national_live.DeltaFetchFailed, match='require_complete'):
        national_live.validate_delta_state({"outcome": "amber", "complete": False}, rows_p, require_complete=True)

    missing = tmp_path / "does-not-exist.jsonl"
    with pytest.raises(national_live.DeltaFetchFailed, match='rows file missing'):
        national_live.validate_delta_state({"outcome": "ok", "complete": True}, missing)

    ok = national_live.validate_delta_state({"outcome": "ok", "complete": True}, rows_p, require_complete=True)
    assert ok == {"outcome": "ok", "complete": True, "require_complete": True}
    amber = national_live.validate_delta_state({"outcome": "amber", "complete": False}, rows_p, require_complete=False)
    assert amber == {"outcome": "amber", "complete": False, "require_complete": False}


def test_run_national_live_build_fails_closed_when_fetch_returns_fail(tmp_path: Path, monkeypatch):
    rows_p = tmp_path / "delta_rows.jsonl"
    summary_p = tmp_path / "delta_summary.json"
    rows_p.write_text("", encoding="utf-8")
    monkeypatch.setattr(od, "run_fetch", lambda **kw: {"outcome": "fail", "fail_reason": "HTTP 403", "complete": False})
    with pytest.raises(national_live.DeltaFetchFailed, match='HTTP 403'):
        national_live.run_national_live_build(
            out_dir=tmp_path / "out",
            fetch=True,
            delta_rows_path=rows_p,
            delta_summary_path=summary_p,
        )
    assert not (tmp_path / "out").exists()


def test_run_national_live_build_skip_fetch_fails_closed_when_staged_files_missing(tmp_path: Path):
    with pytest.raises(national_live.DeltaFetchFailed, match='summary missing'):
        national_live.run_national_live_build(
            out_dir=tmp_path / "out",
            fetch=False,
            delta_rows_path=tmp_path / "missing_rows.jsonl",
            delta_summary_path=tmp_path / "missing_summary.json",
        )

    summary_p = tmp_path / "summary.json"
    summary_p.write_text(json.dumps({"outcome": "ok", "complete": True}), encoding="utf-8")
    with pytest.raises(national_live.DeltaFetchFailed, match='rows file missing'):
        national_live.run_national_live_build(
            out_dir=tmp_path / "out",
            fetch=False,
            delta_rows_path=tmp_path / "missing_rows.jsonl",
            delta_summary_path=summary_p,
        )


def test_cli_exits_2_on_delta_fetch_failed(tmp_path: Path, monkeypatch):
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_national_live_cli", ROOT / "scripts" / "build_national_live.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "run_national_live_build", lambda **kw: (_ for _ in ()).throw(national_live.DeltaFetchFailed("staged delta missing")))
    rc = mod.main(["--skip-fetch", "--out", str(tmp_path / "out")])
    assert rc == 2


# --- 3. Chunked look-back & resume cursor in tw/ocds_delta.py ----------------

def test_plan_windows_partitions_inclusively_and_validates():
    assert od.plan_windows(date(2026, 10, 1), date(2026, 10, 10)) == [(date(2026, 10, 1), date(2026, 10, 10))]
    assert od.plan_windows(date(2026, 10, 1), date(2026, 10, 10), chunk_days=4) == [
        (date(2026, 10, 1), date(2026, 10, 4)),
        (date(2026, 10, 5), date(2026, 10, 8)),
        (date(2026, 10, 9), date(2026, 10, 10)),
    ]
    assert od.plan_windows(date(2026, 10, 1), date(2026, 10, 1), chunk_days=7) == [(date(2026, 10, 1), date(2026, 10, 1))]
    with pytest.raises(ValueError):
        od.plan_windows(date(2026, 10, 5), date(2026, 10, 1), chunk_days=3)
    with pytest.raises(ValueError):
        od.plan_windows(date(2026, 10, 1), date(2026, 10, 5), chunk_days=0)


def _rel(i: int, d: str) -> dict:
    return {
        "ocid": f"ocds-chunk-{i}", "id": f"ocds-chunk-{i}-1", "date": f"{d}T00:00:00Z",
        "tag": ["compiled"], "tender": {"id": str(i), "title": f"Works {i}", "procurementMethod": "open"},
        "buyer": {"id": "1", "name": "Ubuhlebezwe Local Municipality"},
        "parties": [{"name": "Ubuhlebezwe Local Municipality", "roles": ["buyer"]}],
        "awards": [{"id": f"a{i}", "value": {"amount": 50000, "currency": "ZAR"},
                    "suppliers": [{"id": "s1", "name": "Karoo Works (Pty) Ltd"}]}],
        "contracts": [],
    }


class _ChunkedApi:
    def __init__(self, by_window: dict[tuple[str, str], list[dict]], *, robots=(404, b'')):
        self.by_window = by_window
        self.robots = robots
        self.seen_windows: list[tuple[str, str]] = []

    def __call__(self, url: str):
        if url == ROBOTS:
            return self.robots
        q = dict(p.split("=") for p in url.split("?", 1)[1].split("&"))
        df, dt = q["dateFrom"], q["dateTo"]
        size, page = int(q["PageSize"]), int(q["PageNumber"])
        if page == 1:
            self.seen_windows.append((df, dt))
        rels = self.by_window.get((df, dt), [])
        lo, hi = (page - 1) * size, page * size
        part = rels[lo:hi]
        links = {"next": "x"} if hi < len(rels) else {}
        return 200, json.dumps({"releases": part, "links": links}).encode()


def test_chunked_fetch_advances_state_per_chunk_and_resumes_after_cap(tmp_path: Path):
    # Window 2026-10-01..2026-10-12 with chunk_days=4 -> 3 chunks:
    #   (10-01..10-04), (10-05..10-08), (10-09..10-12)
    # With max_requests=2, chunk 1 (1 page) completes and advances state to 2026-10-04;
    # chunk 2 needs 2 pages so hits the cap -> outcome amber, state stays at 2026-10-04.
    by_win = {
        ("2026-10-01", "2026-10-04"): [_rel(1, "2026-10-02")],
        ("2026-10-05", "2026-10-08"): [_rel(10 + i, "2026-10-06") for i in range(150)],
        ("2026-10-09", "2026-10-12"): [_rel(200, "2026-10-10")],
        # Resumed run starts at 2026-10-04 - overlap(2) = 2026-10-02 -> chunks (10-02..10-05), (10-06..10-09), (10-10..10-12)
        ("2026-10-02", "2026-10-05"): [_rel(1, "2026-10-02")],
        ("2026-10-06", "2026-10-09"): [_rel(2, "2026-10-07")],
        ("2026-10-10", "2026-10-12"): [_rel(3, "2026-10-11")],
    }
    api = _ChunkedApi(by_win)
    raw_root = tmp_path / "raw"
    rows_p = tmp_path / "rows.jsonl"
    summary_p = tmp_path / "summary.json"

    cfg1 = dict(CFG, max_requests=2)
    s1 = od.run_fetch(
        cfg=cfg1, today=date(2026, 10, 12), raw_root=raw_root, rows_path=rows_p,
        summary_path=summary_p, http_get=api, sleep=lambda _: None, now=NOW, chunk_days=4,
    )
    assert s1["outcome"] == "amber"
    assert s1["chunks_planned"] == 3
    assert s1["chunks_completed"] == 1
    assert od.read_state(raw_root) == {"last_complete_to": "2026-10-04"}

    # Second run with full budget resumes from 2026-10-02 (10-04 minus 2 overlap days) and completes.
    api2 = _ChunkedApi(by_win)
    s2 = od.run_fetch(
        cfg=dict(CFG, max_requests=20), today=date(2026, 10, 12), raw_root=raw_root, rows_path=rows_p,
        summary_path=summary_p, http_get=api2, sleep=lambda _: None, now=NOW, chunk_days=4,
    )
    assert s2["outcome"] == "ok" and s2["complete"] is True
    assert s2["chunks_completed"] == s2["chunks_planned"] == 3
    assert api2.seen_windows[0] == ("2026-10-02", "2026-10-05")
    assert od.read_state(raw_root) == {"last_complete_to": "2026-10-12"}


def test_resumed_chunked_run_never_moves_last_complete_to_backwards(tmp_path: Path):
    # the first assessor required corrections: overlap_days=7 (as in config/fetch.json) and chunk_days=5 (<= overlap_days).
    # Stored last_complete_to 2026-10-30; a resumed run starts at 2026-10-30 - 7 = 2026-10-23, so its chunks are
    # (10-23..10-27), (10-28..11-01), (11-02..11-06), (11-07..11-10). Chunk 1 ends 2026-10-27, before the stored date.
    by_win = {
        ("2026-10-23", "2026-10-27"): [_rel(1, "2026-10-24")],
        ("2026-10-28", "2026-11-01"): [_rel(10 + i, "2026-10-29") for i in range(150)],
        ("2026-11-02", "2026-11-06"): [_rel(200, "2026-11-03")],
        ("2026-11-07", "2026-11-10"): [_rel(300, "2026-11-08")],
    }
    raw_root = tmp_path / "raw"
    raw_root.mkdir(parents=True)
    (raw_root / od.STATE_NAME).write_text(json.dumps({"last_complete_to": "2026-10-30"}), encoding="utf-8")
    cfg = dict(CFG, overlap_days=7, window_start="2026-10-01", max_requests=2)

    # Resumed run, capped so that only chunk 1 completes.
    api = _ChunkedApi(by_win)
    s1 = od.run_fetch(
        cfg=cfg, today=date(2026, 11, 10), raw_root=raw_root, rows_path=tmp_path / "rows.jsonl",
        summary_path=tmp_path / "summary.json", http_get=api, sleep=lambda _: None, now=NOW, chunk_days=5,
    )
    assert api.seen_windows[0] == ("2026-10-23", "2026-10-27")
    assert s1["outcome"] == "amber"
    assert s1["chunks_planned"] == 4 and s1["chunks_completed"] == 1
    assert od.read_state(raw_root) == {"last_complete_to": "2026-10-30"}

    # A second capped resumed run must not walk the cursor back either.
    api2 = _ChunkedApi(by_win)
    od.run_fetch(
        cfg=cfg, today=date(2026, 11, 10), raw_root=raw_root, rows_path=tmp_path / "rows.jsonl",
        summary_path=tmp_path / "summary.json", http_get=api2, sleep=lambda _: None, now=NOW, chunk_days=5,
    )
    assert api2.seen_windows[0] == ("2026-10-23", "2026-10-27")
    assert od.read_state(raw_root) == {"last_complete_to": "2026-10-30"}

    # With a full budget the resumed run still moves forward past the stored date.
    by_win_full = dict(by_win)
    by_win_full[("2026-10-28", "2026-11-01")] = [_rel(2, "2026-10-29")]
    s3 = od.run_fetch(
        cfg=dict(cfg, max_requests=50), today=date(2026, 11, 10), raw_root=raw_root, rows_path=tmp_path / "rows.jsonl",
        summary_path=tmp_path / "summary.json", http_get=_ChunkedApi(by_win_full), sleep=lambda _: None, now=NOW,
        chunk_days=5,
    )
    assert s3["outcome"] == "ok" and s3["complete"] is True
    assert od.read_state(raw_root) == {"last_complete_to": "2026-11-10"}


def test_chunked_fetch_robots_refusal_fails_closed_without_advancing_state(tmp_path: Path):
    api = _ChunkedApi({}, robots=(200, b"User-agent: *\nDisallow: /\n"))
    raw_root = tmp_path / "raw"
    s = od.run_fetch(
        cfg=CFG, today=date(2026, 10, 12), raw_root=raw_root, rows_path=tmp_path / "rows.jsonl",
        summary_path=tmp_path / "summary.json", http_get=api, sleep=lambda _: None, now=NOW, chunk_days=4,
    )
    assert s["outcome"] == "fail"
    assert s["fail_reason"] == "robots refusal"
    assert od.read_state(raw_root) == {}


def test_no_local_paths_in_national_files():
    for rel in ("docs/rfc/national-etenders-reliability-improvements.md", "tw/national_live.py", "tw/geo.py", "tw/ocds_delta.py"):
        t = (ROOT / rel).read_text(encoding="utf-8")
        assert "/work" + "space/" not in t and (('/' + 'home') + '/') + "box/" not in t, rel
