"""Shared geography and site metadata: shared groundwork (geography key, sitemap.xml, llms.txt, manifest, guardrails).

Invented buyer names only, apart from public-body municipality names taken from the pinned reference table.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from tw import geo, site
from tw.public_scan import scan_pii

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://tenderwatch.grokforum.site"
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def _row(i, name, buyer="City of Cape Town", date="2025-08-01"):
    return {
        "ocid": f"ocds-fx-{i}", "award_id": str(i), "buyer_name": buyer, "tender_title": f"{i}Q/2025/26",
        "supplier_name": name, "name_key": name.lower(), "classification_status": "confirmed_juristic",
        "popia_hold": False, "queue_reason": None, "legal_sub_type": "company",
        "legal_form_link": "tender_ref", "legal_form_fact_label": "Confirmed",
        "award_date": date, "value_amount": 1000000.0, "value_note": None, "city_matches": [],
    }


def _rows():
    return [
        _row(1, "Northriver Widgets (Pty) Ltd"),
        _row(2, "Harbour Lights CC", buyer="Ethekwini Metropolitan Municipality"),
        _row(3, "Northriver Widgets (Pty) Ltd", buyer="Department of Qwerty Affairs"),
    ]


@pytest.fixture
def built(tmp_path):
    out = tmp_path / "site"
    manifest = site.build_site(_rows(), out, etenders_retrieved="2026-10-19")
    return out, manifest


# --- geo-ref.lock.json -------------------------------------------------------

def test_lock_pins_tag_commit_vintage_and_checksum():
    lock = json.loads((ROOT / "geo-ref.lock.json").read_text(encoding="utf-8"))
    assert lock["tag"] == "geo-v1.0.0"
    assert lock["commit_sha"] == "5174759ec5e18638d671f523521a4ebffddc5503"
    assert re.fullmatch(r"[0-9a-f]{40}", lock["commit_sha"])
    assert lock["mdb_vintage"] == "2021"
    assert lock["province_codes"] == ["EC", "FS", "GP", "KZN", "LP", "MP", "NC", "NW", "WC"]
    entry = lock["files"]["sa_geo_municipalities.json"]
    data = (ROOT / entry["vendored_path"]).read_bytes()
    assert hashlib.sha256(data).hexdigest() == entry["sha256"]
    assert entry["sha256"] == "894b02c625438898dac9c7cf544f0425cd8fd76c7ae383a7c9ad88269cd12a7b"
    ref = geo.load_reference()
    assert len(ref) == 257
    assert sum(1 for g in ref if g["category"] == "A") == 8


def _copy_pin(tmp_path, mutate_lock=None, mutate_table=None):
    root = tmp_path / "pin"
    (root / "data" / "geo").mkdir(parents=True)
    shutil.copy(ROOT / "data" / "geo" / "sa_geo_municipalities.json", root / "data" / "geo")
    lock = json.loads((ROOT / "geo-ref.lock.json").read_text(encoding="utf-8"))
    if mutate_lock:
        mutate_lock(lock)
    (root / "geo-ref.lock.json").write_text(json.dumps(lock), encoding="utf-8")
    if mutate_table:
        p = root / "data" / "geo" / "sa_geo_municipalities.json"
        p.write_bytes(mutate_table(p.read_bytes()))
    return root


def test_tampered_reference_fails_closed(tmp_path):
    root = _copy_pin(tmp_path, mutate_table=lambda b: b.replace(b'"CPT"', b'"CPX"', 1))
    with pytest.raises(geo.GeoError, match="sha256"):
        geo.load_reference(root / "geo-ref.lock.json", root)


def test_missing_reference_or_lock_fails_closed(tmp_path):
    root = _copy_pin(tmp_path)
    (root / "data" / "geo" / "sa_geo_municipalities.json").unlink()
    with pytest.raises(geo.GeoError, match="missing"):
        geo.load_reference(root / "geo-ref.lock.json", root)
    with pytest.raises(geo.GeoError, match="missing"):
        geo.load_reference(tmp_path / "nope.json", root)


@pytest.mark.parametrize("mutate", [
    lambda l: l.update(commit_sha="0" * 40),
    lambda l: l.update(tag="geo-v9.9.9"),
    lambda l: l.update(mdb_vintage="2026"),
    lambda l: l.update(province_codes=["EC"]),
    lambda l: l["files"]["sa_geo_municipalities.json"].update(vendored_path="../outside.json"),
])
def test_wrong_pin_fails_closed(tmp_path, mutate):
    root = _copy_pin(tmp_path, mutate_lock=mutate)
    with pytest.raises(geo.GeoError):
        geo.load_reference(root / "geo-ref.lock.json", root)


def test_alias_table_codes_must_exist_in_reference(tmp_path):
    p = tmp_path / "aliases.json"
    p.write_text(json.dumps({"mdb_vintage": "2021", "aliases": {"Some Buyer": "ZZZ999"}}), encoding="utf-8")
    with pytest.raises(geo.GeoError, match="alias"):
        geo.join_buyers(["Some Buyer"], aliases_path=p)
    p.write_text(json.dumps({"mdb_vintage": "2026", "aliases": {}}), encoding="utf-8")
    with pytest.raises(geo.GeoError, match="vintage"):
        geo.join_buyers(["Some Buyer"], aliases_path=p)


# --- buyer join --------------------------------------------------------------

def _by_buyer(joined):
    return {b["buyer"]: b for b in joined["buyers"]}


def test_municipal_buyers_join_on_code_and_vintage():
    j = geo.join_buyers(["City of Cape Town", "ethekwini metropolitan municipality", "Mangaung Metropolitan Municipality",
                         "Bergrivier - WC Local Municipality", "Ugu Disctrict Munucipality"])
    b = _by_buyer(j)
    assert (b["City of Cape Town"]["mdb_code"], b["City of Cape Town"]["mdb_vintage"]) == ("CPT", "2021")
    assert b["City of Cape Town"]["province_code"] == "WC" and b["City of Cape Town"]["municipality_category"] == "A"
    assert b["ethekwini metropolitan municipality"]["mdb_code"] == "ETH"
    assert b["Mangaung Metropolitan Municipality"]["mdb_code"] == "MAN"
    assert b["Bergrivier - WC Local Municipality"]["mdb_code"] == "WC013"
    assert b["Bergrivier - WC Local Municipality"]["match_basis"] == "reviewed_alias"
    assert b["Ugu Disctrict Munucipality"]["mdb_code"] == "DC21"
    for x in b.values():
        assert x["geo_status"] == "matched" and x["geo_reason"] is None
    ref = {(g["mdb_code"], g["mdb_vintage"]) for g in geo.load_reference()}
    for x in b.values():
        assert (x["mdb_code"], x["mdb_vintage"]) in ref


def test_non_municipal_buyers_are_null_with_not_municipal():
    j = geo.join_buyers(["Department of Qwerty Affairs", "Western Cape - Qwerty Department",
                         "Municipal Demarcation Board", "Qwerty Water Board"])
    for x in j["buyers"]:
        assert x["mdb_code"] is None and x["mdb_vintage"] is None
        assert x["geo_status"] == "not_municipal" and x["geo_reason"] == "not_municipal"
    b = _by_buyer(j)
    assert b["Western Cape - Qwerty Department"]["province_code"] == "WC"
    assert b["Department of Qwerty Affairs"]["province_code"] is None
    assert j["summary"] == {"buyers_total": 4, "matched": 0, "unmatched_municipal": 0, "not_municipal": 4,
                            "provinces_covered": ["WC"], "buyers_by_province": {"WC": 1}}


def test_municipal_looking_buyer_without_match_is_unmatched_not_guessed():
    j = geo.join_buyers(["Qwertyville Local Municipality", "Zorblax District Municipality"])
    for x in j["buyers"]:
        assert x["mdb_code"] is None
        assert x["geo_status"] == "unmatched_municipal" and x["geo_reason"] == "unmatched_municipal"
    s = j["summary"]
    assert s["matched"] + s["unmatched_municipal"] + s["not_municipal"] == s["buyers_total"] == 2


def test_blank_and_duplicate_buyers_are_ignored():
    j = geo.join_buyers(["City of Cape Town", "City of Cape Town", "", None, "  "])
    assert [b["buyer"] for b in j["buyers"]] == ["City of Cape Town"]


@pytest.mark.parametrize("value,want", [
    ("Eastern Cape", "EC"), ("Free State", "FS"), ("Gauteng", "GP"), ("GT", "GP"), ("KwaZulu-Natal", "KZN"),
    ("KZ", "KZN"), ("Limpopo", "LP"), ("LIM", "LP"), ("Mpumalanga", "MP"), ("Northern Cape", "NC"),
    ("North West", "NW"), ("Western Cape", "WC"), ("wc", "WC"), ("National", None), ("", None), (None, None),
])
def test_province_normalisation(value, want):
    assert geo.normalise_province(value) == want


@pytest.mark.parametrize("value", ["Atlantis", "XX", "GPX", "unknown"])
def test_unknown_province_fails_closed(value):
    with pytest.raises(geo.GeoError):
        geo.normalise_province(value)


def test_every_reference_province_is_canonical():
    assert {g["province_code"] for g in geo.load_reference()} <= set(geo.PROVINCE_CODES)


# --- sitemap.xml -------------------------------------------------------------

def test_sitemap_lists_public_pages_only(built):
    out, _ = built
    root = ET.parse(out / "sitemap.xml").getroot()
    assert root.tag == "{http://www.sitemaps.org/schemas/sitemap/0.9}urlset"
    locs = [u.find("sm:loc", NS).text for u in root.findall("sm:url", NS)]
    assert locs == [BASE + "/", BASE + "/method/", BASE + "/method/registration-numbers/", BASE + "/privacy/"]
    for u in root.findall("sm:url", NS):
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", u.find("sm:lastmod", NS).text)
        assert u.find("sm:lastmod", NS).text == "2026-10-19"
    text = (out / "sitemap.xml").read_text(encoding="utf-8")
    for bad in ("404", "changes", "register.csv", "manifest.json", "buyers_geo.json", "data/"):
        assert bad not in text


def test_sitemap_needs_a_date(tmp_path):
    with pytest.raises(site.UnsafeBuild):
        site.render_sitemap({"index.html": ""}, "")


# --- llms.txt ----------------------------------------------------------------

def test_llms_txt_required_lines_and_links(built):
    out, _ = built
    t = (out / "llms.txt").read_text(encoding="utf-8")
    assert t.startswith("# TenderWatch SA\n")
    assert "\n> " in t
    assert "Status: DRAFT (not indexed; robots.txt Disallow: /; noindex, nofollow)" in t
    assert "Software: AGPL-3.0. Data and text: CC BY-SA 4.0." in t
    assert "Contact: privacy@grokforum.site" in t
    for link in ("/method/", "/privacy/", "/sitemap.xml", "/register.csv", "/manifest.json"):
        assert BASE + link in t, link
    emails = set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", t))
    assert emails == {"privacy@grokforum.site"}
    assert not re.search(r"(?i)\bindexed\b(?!.*not)", t.replace("not indexed", ""))


# --- manifest.json -----------------------------------------------------------

def test_manifest_catalogue_keys_and_existing_fields(built):
    out, manifest = built
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert m == manifest
    assert m["site_id"] == "tenderwatch"
    assert m["data_as_of"] == m["etenders_retrieved"] == "2026-10-19"
    assert m["cadence_days"] == 7
    assert m["indexable"] is False
    assert m["methodology_url"] == BASE + "/method/"
    assert m["status"] == "DRAFT"
    for k in ("site", "content_sha256", "files", "rows_total", "group_counts", "year_counts", "contact"):
        assert k in m
    assert set(m["files"]) == set(site.MANAGED_FILES) - {"manifest.json"}
    for rel in ("sitemap.xml", "llms.txt", "buyers_geo.json"):
        assert m["files"][rel] == hashlib.sha256((out / rel).read_bytes()).hexdigest()
    g = json.loads((out / "buyers_geo.json").read_text(encoding="utf-8"))
    assert m["geo_join"] == g["summary"]
    assert m["geo_ref"]["commit_sha"] == "5174759ec5e18638d671f523521a4ebffddc5503"
    assert g["geo_ref"]["mdb_vintage"] == "2021"
    assert g["summary"]["buyers_total"] == 3 and g["summary"]["matched"] == 2 and g["summary"]["not_municipal"] == 1


def test_build_fails_closed_when_geo_pin_is_broken(tmp_path, monkeypatch):
    root = _copy_pin(tmp_path, mutate_table=lambda b: b + b" ")
    monkeypatch.setattr(geo, "ROOT", root)
    monkeypatch.setattr(geo, "LOCK_PATH", root / "geo-ref.lock.json")
    with pytest.raises(geo.GeoError):
        site.build_site(_rows(), tmp_path / "site", etenders_retrieved="2026-10-19")


# --- guardrails --------------------------------------------------------------

def test_guardrails_stay_on(built):
    out, _ = built
    assert (out / "robots.txt").read_text(encoding="utf-8") == "User-agent: *\nDisallow: /\n"
    pages = list(out.rglob("*.html"))
    assert len(pages) == 5
    for p in pages:
        t = p.read_text(encoding="utf-8")
        assert '<meta name="robots" content="noindex, nofollow">' in t, p
        assert "<strong>DRAFT.</strong>" in t, p
    privacy = (out / "privacy" / "index.html").read_text(encoding="utf-8")
    assert 'id="shared-privacy"' in privacy
    assert privacy.count("<li>") >= 10
    assert "Business and trading names of companies and juristic persons stay public." in privacy
    for rel in ("sitemap.xml", "llms.txt", "buyers_geo.json", "manifest.json"):
        assert scan_pii([out / rel], out) == []


def test_no_box_paths_in_new_tracked_files():
    for rel in ("geo-ref.lock.json", "config/geo_buyer_aliases.json", "tw/geo.py", "docs/rfc/shared-geography-and-site-metadata.md"):
        t = (ROOT / rel).read_text(encoding="utf-8")
        assert "/work" + "space/" not in t and (('/' + 'home') + '/') + "box/" not in t, rel


# --- phone scan and SHA-256 digests -----------------------------------------

def test_phone_shape_inside_sha256_is_ignored_but_real_phone_is_not(tmp_path):
    digest = "128ad0695723398eea0e3685d" + "0" * 39
    assert len(digest) == 64
    a = tmp_path / "a.json"
    a.write_text(json.dumps({"content_sha256": digest}), encoding="utf-8")
    assert scan_pii([a], tmp_path) == []
    phone = "0" + "82" + "555" + "1234"
    b = tmp_path / "b.json"
    b.write_text(json.dumps({"content_sha256": digest, "note": "call " + phone}), encoding="utf-8")
    assert scan_pii([b], tmp_path) == ["b.json: SA phone number shape"]
    c = tmp_path / "c.txt"
    c.write_text("ff" + digest + phone, encoding="utf-8")  # longer hex run is not a digest
    assert scan_pii([c], tmp_path) == ["c.txt: SA phone number shape"]
