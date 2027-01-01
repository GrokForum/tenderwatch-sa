"""Incremental eTenders fetch: fetch the recent eTenders OCDS releases (the delta since the pinned OCP file) and stage award rows.

Source: the National Treasury eTenders OCDS public API (free, no login, no key):
``https://ocds-api.etenders.gov.za/api/OCDSReleases`` (swagger: ``/swagger/v1/swagger.json``). Terms: the
publisher's "Learn more" page (``config/initial-dev.json`` -> ``learn_more``) licenses use, publication and
re-publication provided a link to the original source stays intact; the OCDS licence is PDDL.

Rules built in (config/fetch.json):
* robots.txt is read first. A 404 (no robots file) means no restriction (RFC 9309); a 5xx or a network
  failure fails closed (nothing else is requested); a file that disallows the path stops the fetch.
* one request at a time, a pause between requests, a request cap, a run-time cap, and a stop after repeated failures. A page the
  API cannot serve (it answers HTTP 500 for some pages) is split into smaller pages, down to one notice; a notice
  that still cannot be read is skipped and counted, never hidden.
* TLS verification is never switched off.
* only http(s) URLs on the configured API host are requested; a ``links.next`` pointing elsewhere is ignored.
* personal-information keys are stripped from each page before it is written (``tw.popia.strip_forbidden``);
  the manifest keeps the SHA-256 of the bytes received.
* every request is recorded in a ``FetchLog`` (fetch-error recording) and errors are classified, never silent.

Nothing here publishes anything. Output goes to the git-ignored ``data/local/`` tree.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import inspect
import json
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterator
from urllib.parse import urlencode, urlsplit
from urllib.robotparser import RobotFileParser

from tw.fetch_log import FetchLog, classify_error, scrub_text, scrub_url
from tw.ocds import award_rows_from_release
from tw.popia import strip_forbidden

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "fetch.json"
SAST = timezone(timedelta(hours=2), "SAST")
SOURCE_ID = "etenders_ocds_api"
RAW_DIR = ROOT / "data" / "local" / "raw" / "etenders-delta"
WAREHOUSE = ROOT / "data" / "local" / "warehouse"
DELTA_ROWS = WAREHOUSE / "delta_awards.jsonl"
DELTA_SUMMARY = WAREHOUSE / "delta-summary.json"
MANIFEST_NAME = "manifest.json"
STATE_NAME = "state.json"

HttpGet = Callable[..., tuple[int, bytes]]


class FetchRefused(RuntimeError):
    """Robots.txt is unreadable (5xx / network) or disallows the API path: nothing is fetched."""


def load_config(path: Path = CONFIG) -> dict:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    if cfg.get("env") != "DEV":
        raise RuntimeError("incremental eTenders fetch config must name env DEV")
    for key in ("api_url", "robots_url"):
        parts = urlsplit(cfg[key])
        if parts.scheme != "https":
            raise RuntimeError("incremental eTenders fetch fetch URLs must be https")
        if parts.username or parts.password or "@" in parts.netloc:
            raise RuntimeError("incremental eTenders fetch fetch URLs must not carry user information")
    if urlsplit(cfg["robots_url"]).hostname != urlsplit(cfg["api_url"]).hostname:
        raise RuntimeError("incremental eTenders fetch robots.txt must be on the API host")
    if int(cfg["page_size"]) > 100:
        raise RuntimeError("page_size above 100 is refused by the API (HTTP 500)")
    return cfg


class RedirectRefused(RuntimeError):
    """The server redirected to another host (or to http); not followed."""


class _SameHostRedirects(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only to the same host over https; anything else is refused."""

    def __init__(self, host: str):
        self.host = host

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parts = urlsplit(newurl)
        if parts.scheme != "https" or parts.netloc != self.host:
            raise RedirectRefused("redirect to another host refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _http_get(url: str, *, user_agent: str, timeout: float = 90) -> tuple[int, bytes]:
    """GET once; returns (status, body) for any HTTP status. Network errors raise. TLS is always verified.
    A redirect is followed only to the same host over https; a redirect elsewhere raises RedirectRefused."""
    opener = urllib.request.build_opener(_SameHostRedirects(urlsplit(url).netloc))
    req = urllib.request.Request(url, headers={"User-Agent": user_agent, "Accept": "application/json, */*"})
    try:
        with opener.open(req, timeout=timeout) as resp:  # noqa: S310 (https only, checked by caller)
            if urlsplit(resp.geturl()).netloc != urlsplit(url).netloc:  # belt and braces after any redirect
                raise RedirectRefused("answer came from another host")
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def robots_check(cfg: dict, get: HttpGet, sleep: Callable[[float], None] = time.sleep) -> dict:
    """The robots.txt decision for the API path. One retry after a pause for a transient failure; then fail closed."""
    url = cfg["robots_url"]
    status, body, last = 0, b"", ""
    for attempt in range(2):
        if attempt:
            sleep(float(cfg["pause_seconds"]) * 4)
        try:
            status, body = get(url)
        except Exception as e:  # noqa: BLE001
            last = f"unreadable ({classify_error(e)[0]})"
            continue
        last = ""
        if not 500 <= status < 600:
            break
    if last:
        raise FetchRefused(f"robots.txt {last}; fail closed")
    if 500 <= status < 600:
        raise FetchRefused(f"robots.txt answered HTTP {status}; fail closed")
    if 400 <= status < 500:
        return {"robots_url": url, "robots_status": status, "robots_rule": "no robots file: no restriction (RFC 9309)"}
    if status != 200:
        raise FetchRefused(f"robots.txt answered HTTP {status}; fail closed")
    rp = RobotFileParser()
    rp.parse(body.decode("utf-8", errors="replace").splitlines())
    if not rp.can_fetch(cfg["user_agent"], cfg["api_url"]):
        raise FetchRefused("robots.txt disallows the API path; not fetched")
    return {"robots_url": url, "robots_status": 200, "robots_rule": "robots.txt allows the API path"}


def window_for(cfg: dict, today: date, state: dict | None = None) -> tuple[date, date]:
    """From the pinned OCP file's last-retrieved date (first run) or the last complete fetch minus an overlap, to today."""
    start = date.fromisoformat(cfg["window_start"])
    last = (state or {}).get("last_complete_to")
    if last:
        start = max(start, date.fromisoformat(last) - timedelta(days=int(cfg["overlap_days"])))
    return start, today


def plan_windows(date_from: date, date_to: date, *, chunk_days: int | None = None) -> list[tuple[date, date]]:
    """National eTenders reliability improvements: split [date_from, date_to] into consecutive inclusive chunks for resumable look-back."""
    if date_from > date_to:
        raise ValueError("date_from must not be after date_to")
    if chunk_days is None:
        return [(date_from, date_to)]
    if chunk_days <= 0:
        raise ValueError("chunk_days must be a positive integer")
    out: list[tuple[date, date]] = []
    cur = date_from
    step = timedelta(days=chunk_days - 1)
    while cur <= date_to:
        end = min(cur + step, date_to)
        out.append((cur, end))
        cur = end + timedelta(days=1)
    return out


def fetch_delta(cfg: dict, date_from: date, date_to: date, raw_dir: Path, *,
                http_get: HttpGet | None = None, sleep: Callable[[float], None] = time.sleep,
                now: Callable[[], datetime] | None = None) -> dict:
    """Fetch the release pages for [date_from, date_to] into ``raw_dir``; returns the manifest (also written)."""
    now = now or (lambda: datetime.now(SAST))
    get = http_get or (lambda url: _http_get(url, user_agent=cfg["user_agent"]))
    pause = float(cfg["pause_seconds"])
    log = FetchLog(SOURCE_ID)
    api_host = urlsplit(cfg["api_url"]).netloc
    takes_timeout = "timeout" in inspect.signature(get).parameters
    manifest: dict = {
        "rfc": "incremental eTenders fetch", "source_id": SOURCE_ID, "api_url": cfg["api_url"], "licence": cfg["licence"],
        "learn_more": cfg["learn_more"], "date_from": date_from.isoformat(), "date_to": date_to.isoformat(),
        "started_sast": now().isoformat(timespec="seconds"), "page_size": int(cfg["page_size"]),
        "pages": [], "releases": 0, "complete": False, "skipped_unreadable": 0, "errors": [],
    }
    raw_dir.mkdir(parents=True, exist_ok=True)
    requests_made = 0
    started_mono = time.monotonic()

    def time_left() -> float:
        return float(cfg["max_runtime_seconds"]) - (time.monotonic() - started_mono)

    def polite(url: str, ok_statuses: tuple[int, ...] = (200,)) -> tuple[int, bytes]:
        """One request after a pause; every request is logged, and an HTTP error status is an error event."""
        nonlocal requests_made
        if requests_made:
            sleep(pause)
        requests_made += 1
        try:
            left = time_left()
            status, content = get(url, **({"timeout": max(0.1, min(float(cfg.get("request_timeout_seconds", 90)), left))}
                                         if takes_timeout else {}))
        except Exception as e:  # noqa: BLE001
            log.error(url, e)
            raise
        if status in ok_statuses:
            log.ok(url, nbytes=len(content))
        else:
            log.error(url, urllib.error.HTTPError(url, status, "HTTP error", None, None))
        return status, content

    if time_left() < 1.0:  # less than 1 s left: do not start the robots request; fail closed
        manifest["errors"].append(f"stopped at max_runtime_seconds={cfg['max_runtime_seconds']} before robots.txt; nothing fetched")
        manifest["time_budget_stop"] = True
        manifest["outcome"] = "amber"
        manifest["finished_sast"] = now().isoformat(timespec="seconds")
        manifest["fetch_log"] = log.summary()
        _write_manifest(raw_dir, manifest)
        return manifest
    try:
        manifest.update(robots_check(cfg, lambda u: polite(u, (200, 404)), sleep))
    except FetchRefused as e:
        manifest["errors"].append(str(e))
        manifest["robots_refused"] = True
        manifest["outcome"] = "fail"
        manifest["finished_sast"] = now().isoformat(timespec="seconds")
        manifest["fetch_log"] = log.summary()
        _write_manifest(raw_dir, manifest)
        return manifest
    state = {"end": False, "consecutive_leaf_failures": 0, "hard_fail": None}
    manifest["retries"] = 0
    sizes = [int(x) for x in cfg["split_sizes"]]  # e.g. [100, 50, 25, 5, 1]; each divides the one before
    manifest["skipped_unreadable"] = 0
    manifest["splits"] = 0

    def page_url(offset: int, size: int) -> str:
        url = cfg["api_url"] + "?" + urlencode({"PageNumber": offset // size + 1, "PageSize": size,
                                                "dateFrom": date_from.isoformat(), "dateTo": date_to.isoformat()})
        parts = urlsplit(url)
        if parts.scheme != "https" or parts.netloc != api_host or parts.username:  # only the configured API host
            raise FetchRefused("request outside the configured API host")
        return url

    def read_range(offset: int, size: int, level: int) -> bool:
        """Fetch releases [offset, offset+size). A page the API cannot serve (HTTP 5xx, timeout) is split into
        smaller pages so one unreadable notice costs one notice, not a whole page. Returns False to stop."""
        if time_left() < 1.0:  # less than 1 s left: do not start a request
            manifest["errors"].append(f"stopped at max_runtime_seconds={cfg['max_runtime_seconds']}; the window is incomplete")
            return False
        if requests_made >= int(cfg["max_requests"]):
            manifest["errors"].append(f"stopped at max_requests={cfg['max_requests']}; the window is incomplete")
            return False
        # A 5xx or a network error is retried with back-off (bounded) before the page is split or a notice is skipped.
        status, content, err = None, b"", None
        for attempt in range(int(cfg.get("retries_5xx", 2)) + 1):
            if attempt:
                if time_left() <= pause * (2 ** attempt):
                    break
                sleep(pause * (2 ** attempt))
                if time_left() < 1.0:  # less than 1 s left after the back-off: do not start the retry
                    break
                manifest["retries"] = manifest.get("retries", 0) + 1
            status, content, err = None, b"", None
            try:
                status, content = polite(page_url(offset, size))
            except RedirectRefused as e:
                manifest["errors"].append(f"offset {offset} size {size}: {e}")
                state["hard_fail"] = "redirect to another host refused"
                return False
            except Exception as e:  # noqa: BLE001 - logged by polite
                err = classify_error(e)[0]
                continue
            if status == 200 or (status is not None and 400 <= status < 500):
                break
        if status == 200:
            try:
                data = json.loads(content)
                releases = data.get("releases") or []
                if not isinstance(releases, list):
                    raise ValueError
            except (ValueError, AttributeError):
                manifest["errors"].append(f"offset {offset} size {size}: response is not an OCDS release package")
                return False
            state["consecutive_leaf_failures"] = 0
            name = f"page-{offset:07d}-{size:03d}.json"
            (raw_dir / name).write_text(json.dumps(strip_forbidden(data), ensure_ascii=False, sort_keys=True),
                                        encoding="utf-8")
            manifest["pages"].append({"file": name, "offset": offset, "size": size, "releases": len(releases),
                                      "sha256_received": hashlib.sha256(content).hexdigest(),
                                      "bytes_received": len(content)})
            manifest["releases"] += len(releases)
            has_next = bool((data.get("links") or {}).get("next"))
            if len(releases) < size and not has_next:
                state["end"] = True  # the only end signal: a short (or empty) page with no next link
            elif len(releases) < size and has_next:
                # A short or empty page that still has links.next: the notices between this page's end and the next
                # page start would be lost if paging went on by page number. Stop and report the window as incomplete.
                manifest["errors"].append(f"offset {offset} size {size}: short page with links.next; the window is incomplete")
                return False
            elif not has_next:
                # A full page without a next link is not trusted as the end: probe the next page once.
                return probe_after_full_page(offset + size, size)
            return True
        if status is not None and 400 <= status < 500:
            manifest["errors"].append(f"offset {offset} size {size}: HTTP {status}")
            manifest["http_4xx"] = status
            return False
        reason = err or f"HTTP {status}"
        if level + 1 < len(sizes):
            manifest["splits"] += 1
            child = sizes[level + 1]
            for off in range(offset, offset + size, child):
                if not read_range(off, child, level + 1):
                    return False
                if state["end"]:
                    break
            return True
        # a single notice the API cannot serve: counted, never silent, and the run goes on
        manifest["skipped_unreadable"] += 1
        manifest["errors"].append(f"offset {offset}: one notice unreadable ({reason}); skipped")
        state["consecutive_leaf_failures"] += 1
        if state["consecutive_leaf_failures"] >= int(cfg["max_consecutive_failures"]):
            manifest["errors"].append("too many consecutive failures; the source looks down; stopping")
            manifest["source_down"] = True
            return False
        return True

    def probe_after_full_page(offset: int, size: int) -> bool:
        """One request for the page after a full page that had no links.next. An empty page means the window ended
        (complete); a non-empty page, or a probe that fails or cannot run, means the window is incomplete (AMBER)."""
        if time_left() < 1.0 or requests_made >= int(cfg["max_requests"]):
            manifest["errors"].append(f"offset {offset}: no time or requests left to probe the next page; the window is incomplete")
            return False
        try:
            status, content = polite(page_url(offset, size))
            data = json.loads(content) if status == 200 else None
            releases = (data or {}).get("releases")
            if not isinstance(releases, list):
                raise ValueError
        except Exception:  # noqa: BLE001 - a failed probe leaves the window incomplete
            manifest["errors"].append(f"offset {offset}: the probe of the next page failed; the window is incomplete")
            return False
        if not releases and not (data.get("links") or {}).get("next"):
            state["end"] = True  # an empty probe with no next link: the window ended
            return True
        if not releases:
            manifest["errors"].append(f"offset {offset}: the empty probe page carries links.next; the window is incomplete")
            return False
        name = f"page-{offset:07d}-{size:03d}.json"
        (raw_dir / name).write_text(json.dumps(strip_forbidden(data), ensure_ascii=False, sort_keys=True), encoding="utf-8")
        manifest["pages"].append({"file": name, "offset": offset, "size": size, "releases": len(releases),
                                  "sha256_received": hashlib.sha256(content).hexdigest(), "bytes_received": len(content)})
        manifest["releases"] += len(releases)
        manifest["errors"].append(f"offset {offset}: the probe found more notices; the window is incomplete")
        return False

    stopped = False
    offset = 0
    top = sizes[0]
    while not state["end"]:
        if not read_range(offset, top, 0):
            stopped = True
            break
        offset += top
    # Reached the end of the window (not stopped) and skipped nothing = complete. A window with skipped notices is
    # not complete: it is recorded as complete_with_skips only; the state does not advance and the stamp never moves.
    reached_end = state["end"] and not stopped
    manifest["complete"] = reached_end and manifest["skipped_unreadable"] == 0
    manifest["complete_with_skips"] = reached_end and manifest["skipped_unreadable"] > 0
    manifest["outcome"] = classify_outcome(manifest, state.get("hard_fail"))
    manifest["finished_sast"] = now().isoformat(timespec="seconds")
    manifest["requests"] = requests_made
    manifest["fetch_log"] = log.summary()
    _write_manifest(raw_dir, manifest)
    return manifest


def classify_outcome(manifest: dict, hard_fail: str | None = None) -> str:
    """``ok`` (complete, no skips), ``amber`` (a fetch gap: time or request cap, unreadable notices, HTTP 5xx) or
    ``fail`` (robots refusal, a redirect to another host, HTTP 4xx, or zero pages read). independent checks' proposal, pending
    a recorded decision."""
    if manifest.get("robots_refused") or hard_fail or manifest.get("http_4xx") or not manifest.get("pages"):
        return "fail"
    return "ok" if manifest.get("complete") else "amber"


def fail_reason(manifest: dict) -> str:
    if manifest.get("robots_refused"):
        return "robots refusal"
    if any("redirect" in e for e in manifest.get("errors", [])):
        return "redirect to another host refused"
    if manifest.get("http_4xx"):
        return f"HTTP {manifest['http_4xx']}"
    return "zero pages read"


def _write_manifest(raw_dir: Path, manifest: dict) -> None:
    safe = json.loads(scrub_text(json.dumps(manifest)))
    (raw_dir / MANIFEST_NAME).write_text(json.dumps(safe, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def window_dirs(raw_root: Path) -> list[Path]:
    return sorted(p for p in raw_root.glob("*_*") if (p / MANIFEST_NAME).is_file())


def iter_releases(raw_root: Path) -> Iterator[tuple[str, dict]]:
    """Every staged release from every window directory, keyed ``<window>/<page file>``."""
    for d in window_dirs(raw_root):
        for p in sorted(d.glob("page-*.json")):
            for rel in json.loads(p.read_text(encoding="utf-8")).get("releases") or []:
                yield f"{d.name}/{p.name}", rel


def latest_per_ocid(pairs: Iterator[tuple[str, dict]]) -> list[tuple[str, dict]]:
    """A notice can appear more than once; the release with the latest date wins (ties: the later page)."""
    best: dict[str, tuple[str, dict]] = {}
    for name, rel in pairs:
        ocid = rel.get("ocid")
        if not ocid:
            continue
        cur = best.get(ocid)
        if cur is None or (rel.get("date") or "") >= (cur[1].get("date") or ""):
            best[ocid] = (name, rel)
    return list(best.values())


def pinned_ocids(path: Path | None) -> set[str]:
    """The ocids already in the pinned OCP file (for counting new versus updated notices; counts only)."""
    import gzip
    if path is None or not path.is_file():
        return set()
    out = set()
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                out.add(json.loads(line).get("ocid"))
    return out


def build_delta_rows(raw_root: Path, manifest: dict, *, retrieved_at: str, pinned: set[str]) -> tuple[list[dict], dict]:
    """Classified award-supplier rows from every staged window (all buyers), and counts only."""
    from tw.national import assert_clean, redact_id_like
    from tw.pilot import apply_classification
    from tw.supplier_type import assert_no_silent_hide

    shas = {}
    for d in window_dirs(raw_root):
        for pg in json.loads((d / MANIFEST_NAME).read_text(encoding="utf-8")).get("pages", []):
            shas[f"{d.name}/{pg['file']}"] = pg["sha256_received"]
    chosen = latest_per_ocid(iter_releases(raw_root))
    rows: list[dict] = []
    with_awards = 0
    for name, rel in chosen:
        got = award_rows_from_release(
            rel, locator=name, source_file=name, sha256=shas.get(name, ""), retrieved_at=retrieved_at,
            source_url=manifest["api_url"], buyer_filter=lambda b: bool(b))
        if got:
            with_awards += 1
        rows.extend(got)
    redact_id_like(rows)
    assert_clean(rows, context="delta")
    apply_classification(rows, [])
    assert_no_silent_hide(rows, len(rows))
    for r in rows:
        r["source_stage"] = "delta"
        r["city_names_linked"] = None
    return rows, summarise_delta(manifest, chosen, rows, with_awards, pinned)


def summarise_delta(manifest: dict, chosen: list[tuple[str, dict]], rows: list[dict], with_awards: int,
                    pinned: set[str]) -> dict:
    """Counts only: no supplier names, no ids."""
    dates = sorted((rel.get("date") or "")[:10] for _, rel in chosen if rel.get("date"))
    award_dates = sorted(r["award_date"] for r in rows if r.get("award_date"))
    ocids = {rel.get("ocid") for _, rel in chosen}
    return {
        "window": [manifest["date_from"], manifest["date_to"]],
        "complete": bool(manifest.get("complete")),
        "complete_with_skips": bool(manifest.get("complete_with_skips")),
        "pages": len(manifest.get("pages", [])),
        "releases_fetched_this_run": manifest.get("releases", 0),
        "notices_distinct": len(chosen),
        "notices_new_vs_pin": len(ocids - pinned),
        "notices_updated_vs_pin": len(ocids & pinned),
        "notices_with_awards": with_awards,
        "award_supplier_rows": len(rows),
        "buyers_with_awards": len({r.get("buyer_name") for r in rows}),
        "release_date_range": [dates[0], dates[-1]] if dates else None,
        "gap_unknown_before": dates[0] if dates and not manifest.get("complete") else None,
        "award_date_range": [award_dates[0], award_dates[-1]] if award_dates else None,
        "supplier_type": dict(Counter(r.get("supplier_type") for r in rows)),
        "classification_status": dict(Counter(r.get("classification_status") for r in rows)),
        "young_supplier_indicator": dict(Counter(r.get("young_supplier_indicator") for r in rows)),
        "city_of_cape_town_rows": sum(1 for r in rows if (r.get("buyer_name") or "").casefold() == "city of cape town"),
        "requests": manifest.get("requests", 0),
        "page_splits": manifest.get("splits", 0),
        "notices_unreadable_skipped": manifest.get("skipped_unreadable", 0),
        "errors": len(manifest.get("errors", [])),
    }


def _staged_releases(d: Path) -> int:
    m = d / MANIFEST_NAME
    if not m.is_file():
        return 0
    return int(json.loads(m.read_text(encoding="utf-8")).get("releases", 0))


def _swap_dir(new: Path, target: Path) -> None:
    """Replace ``target`` with ``new``. The old directory is moved aside first and put back if the swap fails."""
    target.parent.mkdir(parents=True, exist_ok=True)
    backup = target.parent / f".old-{target.name}-{os.getpid()}"
    shutil.rmtree(backup, ignore_errors=True)
    had = target.exists()
    if had:
        os.replace(target, backup)
    try:
        os.replace(new, target)
    except OSError:
        if had:
            os.replace(backup, target)
        raise
    shutil.rmtree(backup, ignore_errors=True)


def read_state(raw_root: Path) -> dict:
    p = raw_root / STATE_NAME
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def _stage_window(
    cfg: dict,
    date_from: date,
    date_to: date,
    raw_root: Path,
    *,
    http_get: HttpGet | None,
    sleep: Callable[[float], None],
    now: Callable[[], datetime],
) -> dict:
    raw_dir = raw_root / f"{date_from.isoformat()}_{date_to.isoformat()}"
    # A re-run never deletes good pages before it has something better: it writes to a temporary directory and
    # replaces the window only if the new run read at least as many releases as the pages already staged there.
    tmp_dir = raw_root / f".tmp-{raw_dir.name}-{os.getpid()}"
    shutil.rmtree(tmp_dir, ignore_errors=True)
    manifest = fetch_delta(cfg, date_from, date_to, tmp_dir, http_get=http_get, sleep=sleep, now=now)
    kept_previous = False
    swapped = False
    if _staged_releases(tmp_dir) >= _staged_releases(raw_dir) and _staged_releases(tmp_dir) > 0:
        _swap_dir(tmp_dir, raw_dir)
        swapped = True
    else:
        kept_previous = raw_dir.is_dir() and _staged_releases(raw_dir) > 0
        shutil.rmtree(tmp_dir, ignore_errors=True)
    manifest["kept_previous_pages"] = kept_previous
    manifest["swapped_in"] = swapped
    if swapped and manifest["complete"]:  # the state advances only when this run's pages were swapped in and it is complete
        # National eTenders reliability improvements (the first assessor required corrections): never move last_complete_to backwards. A resumed chunked run starts at
        # last_complete_to minus overlap_days, so when chunk_days <= overlap_days an early chunk can end before the
        # stored date. Advance only when there is no stored date or this window ends strictly later.
        stored = read_state(raw_root).get("last_complete_to")
        if not stored or date_to > date.fromisoformat(stored):
            _write_json(raw_root / STATE_NAME, {"last_complete_to": date_to.isoformat()})
    return manifest


def run_fetch(*, cfg: dict | None = None, today: date | None = None, raw_root: Path = RAW_DIR,
              rows_path: Path = DELTA_ROWS, summary_path: Path = DELTA_SUMMARY,
              http_get: HttpGet | None = None, sleep: Callable[[float], None] = time.sleep,
              pinned_path: Path | None = None, now: Callable[[], datetime] | None = None,
              chunk_days: int | None = None) -> dict:
    """Fetch the new window (or consecutive chunks when chunk_days is set), stage and classify all staged windows.

    An incomplete window is reported, not hidden. When chunk_days is given, each completed chunk advances
    state.json immediately so a later run resumes from the last completed chunk minus overlap_days.
    """
    cfg = cfg or load_config()
    now = now or (lambda: datetime.now(SAST))
    today = today or now().date()
    date_from, date_to = window_for(cfg, today, read_state(raw_root))
    windows = plan_windows(date_from, date_to, chunk_days=chunk_days)

    if len(windows) == 1:
        manifest = _stage_window(cfg, windows[0][0], windows[0][1], raw_root, http_get=http_get, sleep=sleep, now=now)
        chunks_meta: dict | None = None
    else:
        started_at = now()
        req_remaining = int(cfg["max_requests"])
        runtime_budget = int(cfg["max_runtime_seconds"])
        manifests: list[dict] = []
        chunks_completed = 0
        any_fail = False
        for c_from, c_to in windows:
            elapsed = (now() - started_at).total_seconds()
            rem_time = max(0, int(runtime_budget - elapsed))
            if req_remaining <= 0 or rem_time <= 0:
                break
            chunk_cfg = dict(cfg)
            chunk_cfg["max_requests"] = req_remaining
            chunk_cfg["max_runtime_seconds"] = rem_time
            m = _stage_window(chunk_cfg, c_from, c_to, raw_root, http_get=http_get, sleep=sleep, now=now)
            manifests.append(m)
            req_remaining -= int(m.get("requests", 0))
            out_m = m.get("outcome") or classify_outcome(m)
            if out_m == "ok" and m.get("complete"):
                chunks_completed += 1
            elif out_m == "fail":
                any_fail = True
                break
            else:
                break

        all_complete = chunks_completed == len(windows) and not any_fail
        last_m = manifests[-1] if manifests else {}
        combined_errors = [e for m in manifests for e in m.get("errors", [])]
        manifest = {
            "api_url": cfg["api_url"],
            "date_from": date_from.isoformat(),
            "date_to": date_to.isoformat(),
            "complete": all_complete,
            "complete_with_skips": any(m.get("complete_with_skips") for m in manifests),
            "pages": [p for m in manifests for p in m.get("pages", [])],
            "releases": sum(int(m.get("releases", 0)) for m in manifests),
            "requests": sum(int(m.get("requests", 0)) for m in manifests),
            "splits": sum(int(m.get("splits", 0)) for m in manifests),
            "skipped_unreadable": sum(int(m.get("skipped_unreadable", 0)) for m in manifests),
            "retries": sum(int(m.get("retries", 0)) for m in manifests),
            "errors": combined_errors,
            "robots_refused": any(m.get("robots_refused") for m in manifests),
            "http_4xx": next((m.get("http_4xx") for m in manifests if m.get("http_4xx")), None),
            "kept_previous_pages": any(m.get("kept_previous_pages") for m in manifests),
            "swapped_in": any(m.get("swapped_in") for m in manifests),
            "time_budget_stop": any(m.get("time_budget_stop") for m in manifests) or (not all_complete and not any_fail and len(manifests) < len(windows)),
            "outcome": "fail" if any_fail else ("ok" if all_complete else "amber"),
        }
        chunks_meta = {
            "chunk_days": chunk_days,
            "chunks_planned": len(windows),
            "chunks_attempted": len(manifests),
            "chunks_completed": chunks_completed,
            "last_chunk_window": [last_m.get("date_from"), last_m.get("date_to")] if last_m else None,
        }

    retrieved = now().strftime("%Y-%m-%d %H:%M SAST (Africa/Johannesburg)")
    rows, summary = build_delta_rows(raw_root, manifest, retrieved_at=retrieved, pinned=pinned_ocids(pinned_path))
    rows_path.parent.mkdir(parents=True, exist_ok=True)
    rows_path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
    summary["error_kinds"] = sorted({e.split(":", 1)[-1].strip().split(" (")[0] for e in manifest["errors"]})
    summary["fetched_at_sast"] = retrieved
    summary["outcome"] = manifest.get("outcome") or classify_outcome(manifest)
    summary["fail_reason"] = fail_reason(manifest) if summary["outcome"] == "fail" else None
    summary["kept_previous_pages"] = manifest.get("kept_previous_pages", False)
    summary["swapped_in"] = manifest.get("swapped_in", False)
    summary["time_budget_stop"] = bool(manifest.get("time_budget_stop"))
    summary["retries_5xx"] = manifest.get("retries", 0)
    if chunks_meta is not None:
        summary.update(chunks_meta)
    _write_json(summary_path, summary)
    return summary


def _write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


__all__ = ["run_fetch", "fetch_delta", "load_config", "plan_windows", "FetchRefused", "scrub_url"]
