"""CHG-TW-027: the eTenders OCDS delta fetch. Every network call is mocked; names and numbers are invented."""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

import pytest

from tw import nightly, ocds_delta as od

API = "https://ocds-api.example.test/api/OCDSReleases"
ROBOTS = "https://ocds-api.example.test/robots.txt"
CFG = {
    "rfc": "CHG-TW-027", "env": "DEV", "api_url": API, "robots_url": ROBOTS,
    "learn_more": "https://example.test/learn", "licence": "test licence", "user_agent": "TestAgent/0",
    "window_start": "2026-09-20", "overlap_days": 7, "page_size": 100, "pause_seconds": 1.5,
    "split_sizes": [100, 50, 25, 5, 1], "max_requests": 500, "max_runtime_seconds": 600, "max_consecutive_failures": 150,
}
SAST = nightly.SAST
NOW = lambda: datetime(2026, 12, 9, 18, 0, tzinfo=SAST)  # noqa: E731


def release(i: int, *, date_s: str = "2026-12-01T00:00:00Z", award: bool = False, buyer: str = "Example Municipality",
            supplier: str = "Sample Trading (Pty) Ltd") -> dict:
    rel = {"ocid": f"ocds-test-{i}", "id": f"ocds-test-{i}-x", "date": date_s, "tag": ["compiled"],
           "tender": {"id": str(i), "title": f"Tender {i}", "procurementMethod": "open"},
           "buyer": {"id": "1", "name": buyer}, "parties": [
               {"name": buyer, "roles": ["buyer"],
                "contactPoint": {"name": "A Person", "email": "someone@example.test", "telephone": "000"}}],
           "awards": [], "contracts": []}
    if award:
        rel["awards"] = [{"id": f"a{i}", "value": {"amount": 1000, "currency": "ZAR"}, "suppliers": [{"id": "0", "name": supplier}]}]
    return rel


class FakeApi:
    """A fake eTenders API over a list of releases; ``bad`` offsets answer HTTP 500 for any page that includes them."""

    def __init__(self, releases: list[dict], *, bad: set[int] = frozenset(), robots=(404, b""), fail_all: bool = False):
        self.releases = releases
        self.bad = set(bad)
        self.robots = robots
        self.fail_all = fail_all
        self.urls: list[str] = []

    def __call__(self, url: str):
        self.urls.append(url)
        if url == ROBOTS:
            if isinstance(self.robots, Exception):
                raise self.robots
            return self.robots
        assert url.startswith(API + "?"), url
        q = dict(p.split("=") for p in url.split("?", 1)[1].split("&"))
        size, page = int(q["PageSize"]), int(q["PageNumber"])
        lo, hi = (page - 1) * size, page * size
        if self.fail_all or any(lo <= b < hi for b in self.bad):
            return 500, b""
        part = self.releases[lo:hi]
        links = {"next": "x"} if hi < len(self.releases) else {}
        return 200, json.dumps({"releases": part, "links": links}).encode()

    def api_calls(self) -> list[str]:
        return [u for u in self.urls if u != ROBOTS]


def fetch(tmp: Path, api: FakeApi, cfg: dict | None = None):
    sleeps: list[float] = []
    m = od.fetch_delta(cfg or CFG, date(2026, 9, 20), date(2026, 12, 9), tmp / "raw", http_get=api,
                       sleep=sleeps.append, now=NOW)
    return m, sleeps


def test_fetch_reads_all_pages_and_stops_at_a_short_page(tmp_path: Path):
    api = FakeApi([release(i) for i in range(230)])
    m, sleeps = fetch(tmp_path, api)
    assert m["complete"] is True and m["releases"] == 230 and [p["releases"] for p in m["pages"]] == [100, 100, 30]
    assert m["errors"] == [] and m["skipped_unreadable"] == 0
    assert len(api.api_calls()) == 3
    assert sleeps and all(s == CFG["pause_seconds"] for s in sleeps)  # one pause before every request after the first
    assert len(sleeps) == len(api.urls) - 1
    assert (tmp_path / "raw" / od.MANIFEST_NAME).is_file()


def test_every_request_is_https_and_on_the_configured_host(tmp_path: Path):
    api = FakeApi([release(i) for i in range(10)])
    fetch(tmp_path, api)
    assert all(u.startswith("https://ocds-api.example.test/") for u in api.urls)
    assert "PageSize=100" in api.api_calls()[0] and "dateFrom=2026-09-20" in api.api_calls()[0]
    with pytest.raises(RuntimeError):
        od.load_config(_write(tmp_path, {**CFG, "api_url": "http://ocds-api.example.test/x"}))
    with pytest.raises(RuntimeError):
        od.load_config(_write(tmp_path, {**CFG, "page_size": 500}))


def _write(tmp: Path, cfg: dict) -> Path:
    p = tmp / "cfg.json"
    p.write_text(json.dumps(cfg))
    return p


def test_committed_fetch_config_is_safe():
    cfg = od.load_config()
    assert cfg["env"] == "DEV" and cfg["page_size"] <= 100 and cfg["pause_seconds"] >= 1.0
    assert cfg["api_url"].startswith("https://ocds-api.etenders.gov.za/") and cfg["max_requests"] <= 5000


def test_robots_404_means_no_restriction_and_is_recorded(tmp_path: Path):
    m, _ = fetch(tmp_path, FakeApi([release(1)]))
    assert m["robots_status"] == 404 and "no restriction" in m["robots_rule"]


def test_robots_disallow_stops_before_any_api_request(tmp_path: Path):
    api = FakeApi([release(1)], robots=(200, b"User-agent: *\nDisallow: /api/\n"))
    m, _ = fetch(tmp_path, api)
    assert m["complete"] is False and m["pages"] == [] and any("disallows" in e for e in m["errors"])
    assert api.api_calls() == []


def test_robots_allow_file_is_honoured(tmp_path: Path):
    api = FakeApi([release(1)], robots=(200, b"User-agent: *\nDisallow:\n"))
    m, _ = fetch(tmp_path, api)
    assert m["complete"] is True and m["robots_status"] == 200


@pytest.mark.parametrize("robots", [(503, b""), ConnectionError("tls handshake failed")])
def test_robots_unreadable_fails_closed(tmp_path: Path, robots):
    api = FakeApi([release(1)], robots=robots)
    m, sleeps = fetch(tmp_path, api)
    assert m["complete"] is False and m["pages"] == [] and any("fail closed" in e for e in m["errors"])
    assert api.api_calls() == []
    assert api.urls.count(ROBOTS) == 2 and sleeps  # one patient retry, then closed


def test_an_unreadable_page_is_split_down_to_one_notice_and_the_rest_is_read(tmp_path: Path):
    api = FakeApi([release(i) for i in range(230)], bad={37})
    m, _ = fetch(tmp_path, api)
    assert m["complete"] is True and m["complete_with_skips"] is True
    assert m["skipped_unreadable"] == 1 and m["releases"] == 229 and m["splits"] >= 4
    ids = set()
    for p in (tmp_path / "raw").glob("page-*.json"):
        ids |= {r["ocid"] for r in json.loads(p.read_text())["releases"]}
    assert "ocds-test-37" not in ids and len(ids) == 229
    assert any("one notice unreadable" in e for e in m["errors"])


def test_a_dead_source_stops_after_repeated_failures_and_is_incomplete(tmp_path: Path):
    api = FakeApi([release(i) for i in range(5000)], fail_all=True)
    m, _ = fetch(tmp_path, api, {**CFG, "max_consecutive_failures": 12})
    assert m["complete"] is False and m["releases"] == 0
    assert any("source looks down" in e for e in m["errors"])
    assert len(api.api_calls()) < 60


def test_request_cap_stops_a_runaway_fetch(tmp_path: Path):
    api = FakeApi([release(i) for i in range(5000)])
    m, _ = fetch(tmp_path, api, {**CFG, "max_requests": 3})
    assert m["complete"] is False and any("max_requests" in e for e in m["errors"])
    assert len(api.urls) == 3  # robots plus two pages


def test_run_time_cap_stops_a_slow_fetch(tmp_path: Path):
    api = FakeApi([release(i) for i in range(5000)])
    m, _ = fetch(tmp_path, api, {**CFG, "max_runtime_seconds": -1})
    assert m["complete"] is False and m["pages"] == [] and any("max_runtime_seconds" in e for e in m["errors"])


def test_http_4xx_stops_and_is_reported(tmp_path: Path):
    api = lambda url: (404, b"") if url == ROBOTS else (400, b"dateFrom required")  # noqa: E731
    m, _ = fetch(tmp_path, api)
    assert m["complete"] is False and any("HTTP 400" in e for e in m["errors"])


def test_non_json_answer_is_not_treated_as_data(tmp_path: Path):
    api = lambda url: (404, b"") if url == ROBOTS else (200, b"<html>maintenance</html>")  # noqa: E731
    m, _ = fetch(tmp_path, api)
    assert m["complete"] is False and m["pages"] == [] and any("not an OCDS release package" in e for e in m["errors"])


def test_staged_pages_carry_no_contact_details_but_the_manifest_hashes_the_bytes(tmp_path: Path):
    api = FakeApi([release(1, award=True)])
    m, _ = fetch(tmp_path, api)
    text = (tmp_path / "raw" / m["pages"][0]["file"]).read_text()
    assert "someone@example.test" not in text and "@" not in text
    assert len(m["pages"][0]["sha256_received"]) == 64


# --- rows, classification, counts ----------------------------------------------------------------

def _run(tmp: Path, releases, *, today=date(2026, 12, 9), pinned_path=None, **kw):
    return od.run_fetch(cfg=CFG, today=today, raw_root=tmp / "raw", rows_path=tmp / "w" / "rows.jsonl",
                        summary_path=tmp / "w" / "summary.json", http_get=FakeApi(releases, **kw), sleep=lambda s: None,
                        pinned_path=pinned_path, now=NOW)


def test_award_rows_are_staged_classified_and_counted_without_names(tmp_path: Path):
    rels = [release(1), release(2, award=True, date_s="2026-12-02T00:00:00Z"),
            release(3, award=True, buyer="City of Cape Town", supplier="Other Works CC")]
    s = _run(tmp_path, rels)
    assert s["complete"] is True and s["notices_distinct"] == 3 and s["notices_with_awards"] == 2
    assert s["award_supplier_rows"] == 2 and s["city_of_cape_town_rows"] == 1
    assert s["award_date_range"] == ["2026-12-01", "2026-12-02"] or s["award_date_range"][1] == "2026-12-02"
    assert s["young_supplier_indicator"] == {"unknown": 2}  # no CIPC number in the feed: never derived
    rows = [json.loads(line) for line in (tmp_path / "w" / "rows.jsonl").read_text().splitlines()]
    assert {r["classification_status"] for r in rows} <= {"confirmed_juristic", "check_queue"}
    assert all(r["source_stage"] == "delta" and r["right_of_reply"] == "Right of reply: pending" for r in rows)
    assert "Sample Trading" not in (tmp_path / "w" / "summary.json").read_text()
    assert "someone@example.test" not in (tmp_path / "w" / "rows.jsonl").read_text()


def test_pinned_ocids_split_new_from_updated(tmp_path: Path):
    import gzip
    pin = tmp_path / "pin.jsonl.gz"
    with gzip.open(pin, "wt") as fh:
        fh.write(json.dumps({"ocid": "ocds-test-2"}) + "\n")
    s = _run(tmp_path, [release(1), release(2, award=True)], pinned_path=pin)
    assert s["notices_new_vs_pin"] == 1 and s["notices_updated_vs_pin"] == 1


def test_latest_release_per_notice_wins():
    old, new = release(5, date_s="2026-11-01T00:00:00Z"), release(5, date_s="2026-12-01T00:00:00Z", award=True)
    out = od.latest_per_ocid(iter([("a/p1", old), ("a/p2", new), ("b/p1", release(6))]))
    assert len(out) == 2 and [r for _, r in out if r["ocid"] == "ocds-test-5"][0]["awards"]


def test_state_advances_only_on_a_complete_window_and_next_window_overlaps(tmp_path: Path):
    s = _run(tmp_path, [release(1)])
    assert s["complete"] is True
    assert od.read_state(tmp_path / "raw") == {"last_complete_to": "2026-12-09"}
    assert od.window_for(CFG, date(2026, 12, 16), od.read_state(tmp_path / "raw")) == (date(2026, 12, 2), date(2026, 12, 16))
    # an incomplete later window leaves the state where it was, and the earlier window's rows are kept
    s2 = _run(tmp_path, [release(2, award=True)], today=date(2026, 12, 16), fail_all=True)
    assert s2["complete"] is False and od.read_state(tmp_path / "raw") == {"last_complete_to": "2026-12-09"}
    assert s2["notices_distinct"] == 1


def test_window_never_starts_before_the_pin_date():
    assert od.window_for(CFG, date(2026, 9, 21), {"last_complete_to": "2026-09-22"})[0] == date(2026, 9, 20)
    assert od.window_for(CFG, date(2026, 12, 9), None) == (date(2026, 9, 20), date(2026, 12, 9))


# --- nightly wiring ------------------------------------------------------------------------------

from tests.test_nightly import CFG as NCFG, FakeRun, _build_ok, _live_pass, _now  # noqa: E402


def _night(tmp: Path, cfg, fetch_fn=None, **kw):
    return nightly.run_nightly(cfg=cfg, run=FakeRun(), live=_live_pass, refresh=lambda: None, build=_build_ok, now=_now,
                               log_commit=False, nightly_dir=tmp / "n", staging=tmp / "s", fetch=fetch_fn, **kw)


def test_nightly_fetch_is_off_unless_enabled(tmp_path: Path):
    def boom():
        raise AssertionError("fetch must not run")
    rec = _night(tmp_path, NCFG, boom)
    assert rec["fetch"].startswith("not run") and rec["result"] == "PASS"


def test_committed_nightly_config_enables_fetch_and_keeps_publish_off():
    cfg = nightly.load_config()
    assert cfg["fetch_enabled"] is True and cfg["publish_enabled"] is False and cfg["push_log"] is False


def test_nightly_records_a_complete_fetch(tmp_path: Path):
    rec = _night(tmp_path, {**NCFG, "fetch_enabled": True}, lambda: {"complete": True, "notices_distinct": 3})
    assert rec["fetch"] == "PASS" and rec["steps"]["fetch"]["notices_distinct"] == 3 and rec["result"] == "PASS"


def test_nightly_fails_the_night_on_an_incomplete_fetch_but_still_builds(tmp_path: Path):
    rec = _night(tmp_path, {**NCFG, "fetch_enabled": True}, lambda: {"complete": False})
    assert rec["fetch"].startswith("FAIL") and rec["build"] == "PASS" and rec["result"] == "FAIL"


def test_nightly_fails_the_night_when_the_fetch_crashes(tmp_path: Path):
    def crash():
        raise RuntimeError("boom")
    rec = _night(tmp_path, {**NCFG, "fetch_enabled": True}, crash)
    assert rec["fetch"] == "FAIL: RuntimeError" and rec["result"] == "FAIL"


def test_fetching_never_turns_publishing_on(tmp_path: Path):
    run = FakeRun()
    rec = nightly.run_nightly(publish_flag=True, cfg={**NCFG, "fetch_enabled": True}, run=run, live=_live_pass,
                              refresh=lambda: None, build=_build_ok, now=_now, log_commit=False,
                              nightly_dir=tmp_path / "n", staging=tmp_path / "s", fetch=lambda: {"complete": True})
    assert rec["publish"] == "dry-run (publish not enabled)" and not run.pushed()


def test_build_stamp_comes_from_a_complete_fetch(tmp_path: Path, monkeypatch):
    seen = {}
    import tw.classification_report as cr
    import tw.site_build as sb

    def fake_build(staging, **kw):
        seen.update(kw)
        return _build_ok(staging)
    monkeypatch.setattr(sb, "run_build", fake_build)
    monkeypatch.setattr(cr, "run", lambda **kw: {})
    fetched = {"complete": True, "fetched_at_sast": "2026-12-09 18:25 SAST (Africa/Johannesburg)"}
    nightly.run_nightly(cfg={**NCFG, "fetch_enabled": True}, run=FakeRun(), live=_live_pass, now=_now, log_commit=False,
                        nightly_dir=tmp_path / "n", staging=tmp_path / "s", fetch=lambda: fetched)
    assert seen == {"etenders_retrieved": "2026-12-09"}
    seen.clear()
    nightly.run_nightly(cfg={**NCFG, "fetch_enabled": True}, run=FakeRun(), live=_live_pass, now=_now, log_commit=False,
                        nightly_dir=tmp_path / "n2", staging=tmp_path / "s2", fetch=lambda: {"complete": False})
    assert seen == {"etenders_retrieved": None}  # an incomplete fetch never moves the stamp
