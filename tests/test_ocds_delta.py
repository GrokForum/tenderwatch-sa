"""Incremental eTenders fetch: the eTenders OCDS delta fetch. Every network call is mocked; names and numbers are invented."""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

import pytest

from tw import nightly, ocds_delta as od

API = "https://ocds-api.example.test/api/OCDSReleases"
ROBOTS = "https://ocds-api.example.test/robots.txt"
CFG = {
    "rfc": "incremental eTenders fetch", "env": "DEV", "api_url": API, "robots_url": ROBOTS,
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
    assert m["complete"] is False and m["complete_with_skips"] is True  # a window with skipped notices is not complete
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


def test_committed_nightly_config_keeps_fetch_publish_and_log_push_off():
    cfg = nightly.load_config()
    assert cfg["fetch_enabled"] is False and cfg["publish_enabled"] is False and cfg["push_log"] is False


def test_nightly_records_a_complete_fetch(tmp_path: Path):
    rec = _night(tmp_path, {**NCFG, "fetch_enabled": True}, lambda: {"complete": True, "notices_distinct": 3})
    assert rec["fetch"] == "PASS" and rec["steps"]["fetch"]["notices_distinct"] == 3 and rec["result"] == "PASS"


def test_nightly_records_amber_on_an_incomplete_fetch_but_still_builds(tmp_path: Path):
    rec = _night(tmp_path, {**NCFG, "fetch_enabled": True}, lambda: {"complete": False, "outcome": "amber", "pages": 1})
    assert rec["fetch"].startswith("AMBER") and rec["build"] == "PASS" and rec["result"] == "AMBER"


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


def test_fetch_date_is_never_wired_into_the_retrieval_stamp(tmp_path: Path, monkeypatch):
    """The build is never given a fetch date: no fetch result, complete or not, can move the site stamp."""
    seen = []
    import tw.classification_report as cr
    import tw.site_build as sb

    def fake_build(staging, **kw):
        seen.append(kw)
        return _build_ok(staging)
    monkeypatch.setattr(sb, "run_build", fake_build)
    monkeypatch.setattr(cr, "run", lambda **kw: {})
    when = "2026-12-09 18:25 SAST (Africa/Johannesburg)"
    for i, fetched in enumerate(({"complete": True, "outcome": "ok", "fetched_at_sast": when},
                                 {"complete": False, "outcome": "amber", "fetched_at_sast": when},
                                 {"complete": False, "complete_with_skips": True, "outcome": "amber",
                                  "fetched_at_sast": when})):
        nightly.run_nightly(cfg={**NCFG, "fetch_enabled": True}, run=FakeRun(), live=_live_pass, now=_now,
                            log_commit=False, nightly_dir=tmp_path / f"n{i}", staging=tmp_path / f"s{i}",
                            fetch=lambda f=fetched: f)
    assert seen == [{}, {}, {}]


# --- independent check follow-up: skipped notices are not complete; redirects and the host check --------------------

def test_a_window_with_skipped_notices_does_not_advance_the_state(tmp_path: Path):
    s = od.run_fetch(cfg=CFG, today=date(2026, 12, 9), raw_root=tmp_path / "raw", rows_path=tmp_path / "w" / "r.jsonl",
                     summary_path=tmp_path / "w" / "s.json", http_get=FakeApi([release(i) for i in range(230)], bad={37}),
                     sleep=lambda s: None, now=NOW)
    assert s["complete"] is False and s["complete_with_skips"] is True and s["outcome"] == "amber"
    assert od.read_state(tmp_path / "raw") == {}


def test_nightly_records_amber_for_a_window_with_skipped_notices(tmp_path: Path):
    rec = _night(tmp_path, {**NCFG, "fetch_enabled": True},
                 lambda: {"complete": False, "complete_with_skips": True, "outcome": "amber",
                          "releases_fetched_this_run": 229, "notices_unreadable_skipped": 1, "pages": 5})
    assert rec["fetch"] == "AMBER: the window has skipped notices (releases 229, skipped notices 1)"
    assert rec["result"] == "AMBER" and rec["build"] == "PASS"


def test_nightly_records_amber_for_an_incomplete_window_with_pages(tmp_path: Path):
    rec = _night(tmp_path, {**NCFG, "fetch_enabled": True},
                 lambda: {"complete": False, "outcome": "amber", "releases_fetched_this_run": 40, "pages": 2})
    assert rec["fetch"].startswith("AMBER: the window is incomplete") and rec["result"] == "AMBER"


@pytest.mark.parametrize("fetched,reason", [
    ({"complete": False, "outcome": "fail", "fail_reason": "robots refusal"}, "robots refusal"),
    ({"complete": False, "outcome": "fail", "fail_reason": "HTTP 400"}, "HTTP 400"),
    ({"complete": False, "outcome": "fail", "fail_reason": "zero pages read"}, "zero pages read"),
])
def test_nightly_fails_the_night_on_a_hard_fetch_failure(tmp_path: Path, fetched, reason):
    rec = _night(tmp_path, {**NCFG, "fetch_enabled": True}, lambda: fetched)
    assert rec["fetch"] == f"FAIL: {reason}" and rec["result"] == "FAIL"


@pytest.mark.parametrize("newurl", ["https://other.example.test/x", "http://ocds-api.example.test/x",
                                    "https://ocds-api.example.test.evil.test/x"])
def test_redirect_to_another_host_or_to_http_is_refused(newurl):
    import urllib.request
    h = od._SameHostRedirects("ocds-api.example.test")
    req = urllib.request.Request("https://ocds-api.example.test/api")
    with pytest.raises(od.RedirectRefused):
        h.redirect_request(req, None, 302, "Found", {}, newurl)


def test_redirect_on_the_same_https_host_is_allowed():
    import urllib.request
    h = od._SameHostRedirects("ocds-api.example.test")
    req = urllib.request.Request("https://ocds-api.example.test/api")
    out = h.redirect_request(req, None, 302, "Found", {}, "https://ocds-api.example.test/api2")
    assert out.full_url == "https://ocds-api.example.test/api2"


@pytest.mark.parametrize("api", ["https://ocds-api.example.test@evil.example.test/api/OCDSReleases",
                                 "http://ocds-api.example.test/api/OCDSReleases"])
def test_config_with_another_host_or_userinfo_or_http_is_refused(tmp_path: Path, api):
    robots = api.split("/api/")[0] + "/robots.txt"
    with pytest.raises(RuntimeError):
        od.load_config(_write(tmp_path, {**CFG, "api_url": api, "robots_url": robots}))


def test_config_whose_robots_is_on_another_host_is_refused(tmp_path: Path):
    with pytest.raises(RuntimeError):
        od.load_config(_write(tmp_path, {**CFG, "robots_url": "https://evil.example.test/robots.txt"}))


def test_committed_fetch_config_hosts_agree():
    from urllib.parse import urlsplit
    cfg = od.load_config()
    assert urlsplit(cfg["robots_url"]).hostname == urlsplit(cfg["api_url"]).hostname


# --- additional checks -------------------------------------------------------------------------------------------

class ShortWithNext(FakeApi):
    """Page 1 comes back short but still carries links.next; later pages serve the rest."""

    def __call__(self, url: str):
        if url != ROBOTS and "PageNumber=1&" in url:
            self.urls.append(url)
            q = dict(p.split("=") for p in url.split("?", 1)[1].split("&"))
            size = int(q["PageSize"])
            return 200, json.dumps({"releases": self.releases[:size - 1], "links": {"next": "x"}}).encode()
        return super().__call__(url)


def _staged_ocids(tmp: Path) -> set:
    ids = set()
    for p in (tmp / "raw").rglob("page-*.json"):
        ids |= {r["ocid"] for r in json.loads(p.read_text())["releases"]}
    return ids


def test_a_short_200_page_that_has_links_next_marks_the_window_incomplete(tmp_path: Path):
    api = ShortWithNext([release(i) for i in range(150)])
    m, _ = fetch(tmp_path, api)
    assert m["complete"] is False and m["outcome"] == "amber"
    assert any("short page with links.next" in e for e in m["errors"])
    assert not any("PageNumber=2&" in u for u in api.api_calls())  # it does not page on by page number
    assert len(_staged_ocids(tmp_path)) == 99  # what was served on that page, and nothing is claimed beyond it


class FullWithoutNext(FakeApi):
    """Every page is full but never carries links.next."""

    def __call__(self, url: str):
        status, body = super().__call__(url)
        if url != ROBOTS and status == 200:
            data = json.loads(body)
            data["links"] = {}
            return 200, json.dumps(data).encode()
        return status, body


def test_a_full_page_without_links_next_is_not_treated_as_the_end(tmp_path: Path):
    api = FullWithoutNext([release(i) for i in range(250)])
    m, _ = fetch(tmp_path, api)
    assert m["complete"] is False and m["outcome"] == "amber"
    assert any("the probe found more notices" in e for e in m["errors"])


def test_distinct_notices_staged_equal_the_notices_served(tmp_path: Path):
    served = [release(i) for i in range(230)]
    m, _ = fetch(tmp_path, FakeApi(served))
    assert m["complete"] is True
    assert _staged_ocids(tmp_path) == {r["ocid"] for r in served}


def test_distinct_notices_with_an_unreadable_notice_equal_served_minus_skipped(tmp_path: Path):
    served = [release(i) for i in range(230)]
    m, _ = fetch(tmp_path, FakeApi(served, bad={37}))
    assert m["skipped_unreadable"] == 1
    assert _staged_ocids(tmp_path) == {r["ocid"] for r in served} - {"ocds-test-37"}


def test_less_than_one_second_left_stops_before_a_request(tmp_path: Path):
    api = FakeApi([release(i) for i in range(10)])
    m, _ = fetch(tmp_path, api, {**CFG, "max_runtime_seconds": 0.5})
    assert api.api_calls() == [] and m["complete"] is False
    assert any("max_runtime_seconds" in e for e in m["errors"])


class FlakyOnce(FakeApi):
    """The first answer for page 1 is HTTP 500; the retry succeeds."""

    def __init__(self, releases):
        super().__init__(releases)
        self.first = True

    def __call__(self, url: str):
        if url != ROBOTS and self.first:
            self.first = False
            self.urls.append(url)
            return 500, b""
        return super().__call__(url)


def test_a_5xx_is_retried_with_backoff_before_splitting_or_skipping(tmp_path: Path):
    api = FlakyOnce([release(i) for i in range(30)])
    m, sleeps = fetch(tmp_path, api)
    assert m["complete"] is True and m["releases"] == 30 and m["skipped_unreadable"] == 0 and m["splits"] == 0
    assert m["retries"] == 1 and any(s > CFG["pause_seconds"] for s in sleeps)  # a back-off longer than the pause


def test_the_request_timeout_shrinks_to_the_remaining_runtime(tmp_path: Path):
    seen = []

    class Timed(FakeApi):
        def __call__(self, url: str, timeout: float = 90):
            seen.append(timeout)
            return super().__call__(url)
    fetch(tmp_path, Timed([release(i) for i in range(10)]), {**CFG, "max_runtime_seconds": 30, "request_timeout_seconds": 90})
    assert seen and all(t <= 30 for t in seen)


def test_the_request_carries_the_date_to_bound(tmp_path: Path):
    api = FakeApi([release(1)])
    fetch(tmp_path, api)
    assert all("dateTo=2026-12-09" in u and "dateFrom=2026-09-20" in u for u in api.api_calls())


def _staged(tmp: Path, releases, **kw):
    return od.run_fetch(cfg=CFG, today=date(2026, 12, 9), raw_root=tmp / "raw", rows_path=tmp / "w" / "r.jsonl",
                        summary_path=tmp / "w" / "s.json", http_get=FakeApi(releases, **kw), sleep=lambda s: None, now=NOW)


def test_a_failed_rerun_keeps_the_good_pages_of_the_earlier_run(tmp_path: Path):
    first = _staged(tmp_path, [release(i, award=True) for i in range(20)])
    assert first["complete"] is True
    pages_before = sorted(p.name for p in (tmp_path / "raw").rglob("page-*.json"))
    assert pages_before
    (tmp_path / "raw" / od.STATE_NAME).unlink()  # the same window again (a complete run would move the window on)
    second = _staged(tmp_path, [release(i) for i in range(20)], fail_all=True)
    assert second["kept_previous_pages"] is True and second["outcome"] == "fail"
    assert sorted(p.name for p in (tmp_path / "raw").rglob("page-*.json")) == pages_before
    assert second["award_supplier_rows"] == 20  # the earlier staged awards are still there
    assert not list((tmp_path / "raw").glob(".tmp-*")) and not list((tmp_path / "raw").glob(".old-*"))


def test_a_better_rerun_replaces_the_earlier_pages(tmp_path: Path):
    _staged(tmp_path, [release(i) for i in range(5)])
    (tmp_path / "raw" / od.STATE_NAME).unlink()
    again = _staged(tmp_path, [release(i) for i in range(40)])
    assert again["kept_previous_pages"] is False and again["notices_distinct"] == 40


def test_state_advances_only_when_the_run_was_swapped_in_and_is_complete(tmp_path: Path):
    first = _staged(tmp_path, [release(i) for i in range(20)])
    assert first["swapped_in"] is True and od.read_state(tmp_path / "raw") == {"last_complete_to": "2026-12-09"}
    (tmp_path / "raw" / od.STATE_NAME).unlink()
    # a complete run that is not swapped in (fewer releases than already staged) must not advance the state
    second = _staged(tmp_path, [release(i) for i in range(3)])
    assert second["complete"] is True and second["swapped_in"] is False and second["kept_previous_pages"] is True
    assert od.read_state(tmp_path / "raw") == {}


def test_amber_night_record_shows_the_gap_date(tmp_path: Path):
    rec = _night(tmp_path, {**NCFG, "fetch_enabled": True},
                 lambda: {"complete": False, "outcome": "amber", "pages": 2, "releases_fetched_this_run": 40,
                          "gap_unknown_before": "2026-11-17"})
    assert "earliest notice read 2026-11-17" in rec["fetch"]


def test_amber_exits_1_from_the_nightly_script(monkeypatch, capsys):
    """Pins the current behaviour: anything that is not PASS, AMBER included, exits 1. Changing it is a recorded decision."""
    import scripts.nightly as cli
    monkeypatch.setattr(cli, "run_nightly", lambda **kw: {
        "result": "AMBER", "date_sast": "2026-12-09", "trigger": "manual", "branch": "x", "repo_head": "0" * 40,
        "refresh": "PASS", "build": "PASS", "gate": "PASS", "tracked_clean": "PASS", "publish": "dry-run",
        "check_live": "PASS", "check_live_failed": "",  "content_sha256": "", "steps": {}})
    assert cli.main(["--manual"]) == 1


# --- last independent check follow-up ------------------------------------------------------------------------------------

class LastFullPageHasNoNext(FakeApi):
    """Links.next is present while more notices follow, and absent on the page that ends exactly on a full page."""

    def __call__(self, url: str):
        status, body = super().__call__(url)
        if url != ROBOTS and status == 200:
            data = json.loads(body)
            q = dict(p.split("=") for p in url.split("?", 1)[1].split("&"))
            end = int(q["PageNumber"]) * int(q["PageSize"])
            if end == len(self.releases):
                data["links"] = {}
            return 200, json.dumps(data).encode()
        return status, body


@pytest.mark.parametrize("n", [200, 300])
def test_a_window_of_exactly_n_notices_ending_on_a_full_page_is_complete_after_an_empty_probe(tmp_path: Path, n):
    served = [release(i) for i in range(n)]
    api = LastFullPageHasNoNext(served)  # earlier pages carry links.next; the last full page does not
    m, _ = fetch(tmp_path, api)
    assert m["complete"] is True and m["outcome"] == "ok"
    assert _staged_ocids(tmp_path) == {r["ocid"] for r in served}
    assert len(api.api_calls()) == n // 100 + 1  # the pages plus one probe


def test_a_full_page_without_next_whose_probe_finds_more_notices_is_amber(tmp_path: Path):
    api = FullWithoutNext([release(i) for i in range(250)])
    m, _ = fetch(tmp_path, api)
    assert m["complete"] is False and m["outcome"] == "amber"


class ClockOut:
    """A fake clock: each call to monotonic advances by ``step`` seconds."""

    def __init__(self, step):
        self.t = 0.0
        self.step = step

    def __call__(self):
        self.t += self.step
        return self.t


def test_under_one_second_left_stops_before_the_robots_request(tmp_path: Path, monkeypatch):
    api = FakeApi([release(1)])
    monkeypatch.setattr(od.time, "monotonic", ClockOut(5.0))
    m, _ = fetch(tmp_path, api, {**CFG, "max_runtime_seconds": 3})
    assert api.urls == [] and m["outcome"] == "amber" and not m.get("robots_refused")
    assert m.get("time_budget_stop") is True


class ManualClock:
    """A clock the test moves by hand (monotonic only)."""

    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_under_one_second_left_stops_before_a_5xx_retry(tmp_path: Path, monkeypatch):
    """The first request has time; the back-off sleep uses up the budget, so the retry check after the sleep
    (under 1 s left) stops the retry."""
    clock = ManualClock()
    monkeypatch.setattr(od.time, "monotonic", clock)

    class Fail500(FakeApi):
        def __call__(self, url: str):
            if url != ROBOTS:
                self.urls.append(url)
                return 500, b""
            return super().__call__(url)

    api = Fail500([release(i) for i in range(10)])

    def sleep_that_uses_the_budget(seconds):
        clock.t += 10.0

    m = od.fetch_delta({**CFG, "max_runtime_seconds": 10.5, "pause_seconds": 0.1}, date(2026, 9, 20), date(2026, 12, 9),
                       tmp_path / "raw", http_get=api, sleep=sleep_that_uses_the_budget, now=NOW)
    assert m["complete"] is False
    assert len(api.api_calls()) == 1  # the first request only; no retry was started
    assert m.get("retries", 0) == 0



class EmptyProbeWithNext(LastFullPageHasNoNext):
    """The probe page (the page after the last full page) is empty but carries links.next."""

    def __call__(self, url: str):
        status, body = super().__call__(url)
        if url != ROBOTS and status == 200:
            q = dict(p.split("=") for p in url.split("?", 1)[1].split("&"))
            if (int(q["PageNumber"]) - 1) * int(q["PageSize"]) >= len(self.releases):
                return 200, json.dumps({"releases": [], "links": {"next": "x"}}).encode()
        return status, body


def test_an_empty_probe_page_that_carries_links_next_is_amber(tmp_path: Path):
    m, _ = fetch(tmp_path, EmptyProbeWithNext([release(i) for i in range(200)]))
    assert m["complete"] is False and m["outcome"] == "amber"


def test_the_nightly_records_amber_for_a_time_budget_stop_before_robots(tmp_path: Path):
    rec = _night(tmp_path, {**NCFG, "fetch_enabled": True}, lambda: {"complete": False, "outcome": "amber",
                                                                     "time_budget_stop": True, "pages": 0})
    assert rec["fetch"].startswith("AMBER") and rec["result"] == "AMBER"


class ProbeBehaviour(LastFullPageHasNoNext):
    """Window of exactly 200 notices: the probe (page 3 at size 100) answers as ``mode`` says."""

    def __init__(self, releases, mode):
        super().__init__(releases)
        self.mode = mode

    def __call__(self, url: str):
        if url != ROBOTS:
            q = dict(p.split("=") for p in url.split("?", 1)[1].split("&"))
            if (int(q["PageNumber"]) - 1) * int(q["PageSize"]) >= len(self.releases):
                self.urls.append(url)
                if self.mode == "500":
                    return 500, b""
                if self.mode == "timeout":
                    raise TimeoutError("timed out")
        return super().__call__(url)


@pytest.mark.parametrize("mode", ["500", "timeout"])
def test_a_failed_probe_is_amber(tmp_path: Path, mode):
    m, _ = fetch(tmp_path, ProbeBehaviour([release(i) for i in range(200)], mode))
    assert m["complete"] is False and m["outcome"] == "amber"
    assert any("probe of the next page failed" in e for e in m["errors"])


def test_the_probe_is_stopped_by_max_requests_and_the_window_is_amber(tmp_path: Path):
    # robots + page 1 + page 2 = 3 requests; no request is left for the probe
    api = LastFullPageHasNoNext([release(i) for i in range(200)])
    m, _ = fetch(tmp_path, api, {**CFG, "max_requests": 3})
    assert m["complete"] is False and m["outcome"] == "amber"
    assert any("no time or requests left to probe" in e for e in m["errors"])


class ClockMovesOnProbeWindow(LastFullPageHasNoNext):
    def __init__(self, releases, clock):
        super().__init__(releases)
        self.clock = clock

    def __call__(self, url: str):
        out = super().__call__(url)
        if url != ROBOTS:
            q = dict(p.split("=") for p in url.split("?", 1)[1].split("&"))
            if int(q["PageNumber"]) == 2:
                self.clock.t = 100.0  # the budget runs out just after the last full page, before the probe
        return out


def test_the_probe_is_stopped_by_the_clock_and_the_window_is_amber(tmp_path: Path, monkeypatch):
    clock = ManualClock()
    monkeypatch.setattr(od.time, "monotonic", clock)
    api = ClockMovesOnProbeWindow([release(i) for i in range(200)], clock)
    m, _ = fetch(tmp_path, api, {**CFG, "max_runtime_seconds": 50})
    assert m["complete"] is False and m["outcome"] == "amber"
    assert any("no time or requests left to probe" in e for e in m["errors"])
