"""National live eTenders feed: national live eTenders OCDS pipeline tests. Synthetic buyers and suppliers only."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tw import national, national_live, site, site_build

CITY = "City of Cape Town"
METRO = "Testville Metropolitan Municipality"
DEPT = "Department of Invented Affairs"


def _row(
    i: int,
    name: str,
    buyer: str,
    *,
    status: str = "confirmed_juristic",
    reason: str | None = None,
    hold: bool = False,
    date: str = "2026-10-01",
    key: str | None = None,
    title: str = "Water Meter Supply",
    tender_id: str = "T-2026-01",
) -> dict:
    return {
        "ocid": f"ocds-fx-{i}",
        "award_id": str(i),
        "buyer_name": buyer,
        "tender_title": title,
        "tender_id": tender_id,
        "supplier_name": name,
        "name_key": key or name.lower(),
        "classification_status": status,
        "classification_method": "ocds_suffix" if status == "confirmed_juristic" else None,
        "popia_hold": hold,
        "queue_reason": reason,
        "legal_sub_type": "company" if status == "confirmed_juristic" else None,
        "legal_form_link": "same_record" if status == "confirmed_juristic" else None,
        "legal_form_fact_label": "Confirmed" if status == "confirmed_juristic" else None,
        "award_date": date,
        "value_amount": 50000.0,
        "value_note": None,
        "city_matches": [],
    }


def test_load_live_config_is_dev_and_fail_closed(tmp_path: Path):
    cfg = national_live.load_live_config()
    assert cfg["env"] == "DEV"
    assert cfg["publish_enabled"] is False
    assert cfg["push_log"] is False
    assert cfg["indexing"] == "off"

    for bad_patch in (
        {"env": "PROD"},
        {"publish_enabled": True},
        {"push_log": True},
        {"indexing": "on"},
    ):
        bad = dict(cfg)
        bad.update(bad_patch)
        p = tmp_path / "bad.json"
        p.write_text(json.dumps(bad), encoding="utf-8")
        with pytest.raises(national_live.LiveConfigError):
            national_live.load_live_config(p)


def test_merge_preserves_city_supersedes_national_and_adds_new_delta():
    city = [_row(1, "Qwerty Pumps (Pty) Ltd", CITY, key="qwerty pumps", date="2026-08-01")]
    pinned = [
        _row(2, "Zorblax Civil Engineering (Pty) Ltd", METRO, key="zorblax civil", date="2026-08-15"),
        _row(3, "Apex Borehole Drilling (Pty) Ltd", DEPT, key="apex borehole", date="2026-09-01"),
    ]
    delta = [
        _row(1, "Qwerty Pumps (Pty) Ltd", CITY, key="qwerty pumps", date="2026-10-10"),
        _row(2, "Zorblax Civil Engineering (Pty) Ltd", METRO, key="zorblax civil", date="2026-10-12"),
        _row(4, "Karoo Solar Systems (Pty) Ltd", DEPT, key="karoo solar", date="2026-11-05"),
        _row(5, "Tablebay Logistics (Pty) Ltd", CITY, key="tablebay logistics", date="2026-11-20"),
    ]
    extra, stats = national_live.merge_national_live_rows(city, pinned, delta)
    assert stats["city_baseline_rows"] == 1
    assert stats["pinned_national_rows"] == 2
    assert stats["delta_skipped_city_overlap"] == 1
    assert stats["delta_updated_national"] == 1
    assert stats["delta_new_rows"] == 2
    assert stats["delta_new_city_rows"] == 1
    assert stats["extra_rows_total"] == 4
    assert stats["total_rows"] == 5

    by_ocid = {r["ocid"]: r for r in extra}
    assert "ocds-fx-1" not in by_ocid
    assert by_ocid["ocds-fx-2"]["award_date"] == "2026-10-12"
    assert by_ocid["ocds-fx-4"]["buyer_name"] == DEPT
    assert by_ocid["ocds-fx-5"]["buyer_name"] == CITY


def test_redact_id_like_blanks_phone_address_and_loaded_word_in_tender_fields():
    phone = "0" + "82" + " " + "555" + " " + "1234"
    rows = [
        _row(10, "Zorblax Engineering (Pty) Ltd", METRO, title=f"Call {phone} for specs", tender_id="12 Example Street"),
        _row(11, "Zorblax Engineering (Pty) Ltd", DEPT, title="Anti-Fraud Hotline", tender_id="T-11"),
    ]
    n = national.redact_id_like(rows)
    assert n == 3
    assert rows[0]["tender_title"] is None and rows[0]["tender_id"] is None
    assert rows[1]["tender_title"] is None and rows[1]["tender_id"] == "T-11"


def test_effective_retrieved_date():
    assert national_live.effective_retrieved_date(None, "2026-10-19") == "2026-10-19"
    assert national_live.effective_retrieved_date(
        {"fetched_at_sast": "2026-12-19 16:00 SAST", "releases_fetched_this_run": 0, "notices_distinct": 0},
        "2026-10-19",
    ) == "2026-10-19"
    assert national_live.effective_retrieved_date(
        {"fetched_at_sast": "2026-12-19 16:00 SAST", "releases_fetched_this_run": 77, "notices_distinct": 77},
        "2026-10-19",
    ) == "2026-12-19"


def test_national_live_synthetic_end_to_end_business_names_public_and_scans_clean(tmp_path: Path, monkeypatch):
    city_rows = [
        _row(1, "Qwerty Pumps (Pty) Ltd", CITY, key="qwerty pumps"),
        _row(2, "Harbour Lights CC", CITY, key="harbour lights"),
    ]
    extra_rows = [
        _row(3, "Zorblax Holdings (Pty) Ltd t/a Cape Civil Engineering", METRO, key="zorblax holdings"),
        _row(4, DEPT, METRO, status="check_queue", reason="no_suffix", key="dept invented"),
        _row(5, "Sipho Zorblax", DEPT, status="check_queue", reason="looks_like_personal_name", key="sipho zorblax"),
        _row(6, "Thandeka Qwertane Transport CC", METRO, key="thandeka qwertane"),
    ]
    wh = tmp_path / "wh"
    wh.mkdir()
    cls = wh / "classified.jsonl"
    cls.write_text("".join(json.dumps(r) + "\n" for r in city_rows), encoding="utf-8")
    holds = tmp_path / "holds.json"
    holds.write_text(json.dumps({"holds": [{
        "ocid": "ocds-fx-2", "award_id": "2", "basis": (('Owner' + ' ' + 'decision') + ': masked.'), "name_key": "harbour lights",
    }]}), encoding="utf-8")

    monkeypatch.setattr(site_build, "CLASSIFIED", cls)
    monkeypatch.setattr(site_build, "CITY", wh / "none.jsonl")
    monkeypatch.setattr(site_build, "LOOKUPS", tmp_path / "none.csv")
    monkeypatch.setattr(site_build, "HOLDS", holds)
    monkeypatch.setattr(site_build, "REVIEW_CANDIDATES", tmp_path / "cand.csv")
    monkeypatch.setattr(site_build, "MIN_HOLDS", 1)
    monkeypatch.setattr(site_build, "EXPECTED_ROWS", 2)

    out = tmp_path / "site"
    res = site_build.run_build(
        out,
        extra_rows=extra_rows,
        municipal_buyers={CITY, METRO},
        etenders_retrieved="2026-12-19",
    )
    assert res["scans_clean"], res["scan_findings"]
    assert res["rows_total"] == 6 and res["buyers"] == 3
    idx = (out / "index.html").read_text(encoding="utf-8")
    priv = (out / "privacy" / "index.html").read_text(encoding="utf-8")
    meth = (out / "method" / "index.html").read_text(encoding="utf-8")
    robots = (out / "robots.txt").read_text(encoding="utf-8")

    assert "Zorblax Holdings (Pty) Ltd t/a Cape Civil Engineering" in idx
    assert "Business and trading names of companies and juristic persons stay public." in priv
    assert "https://ocds-api.etenders.gov.za/api/OCDSReleases" in meth
    assert "2026-12-19" in idx
    assert '<meta name="robots" content="noindex, nofollow">' in idx
    assert "Disallow: /" in robots
    blob = "".join(p.read_text(encoding="utf-8") for p in out.rglob("*") if p.is_file()).upper()
    for hidden in ("SIPHO", "THANDEKA", "QWERTANE", "HARBOUR LIGHTS"):
        assert hidden not in blob, hidden
