"""CHG-TW-027: fetch the recent eTenders OCDS releases (the delta since the pinned OCP file) and stage award rows.

Source: the National Treasury eTenders OCDS public API (free, no login, no key):
``https://ocds-api.etenders.gov.za/api/OCDSReleases`` (swagger: ``/swagger/v1/swagger.json``). Terms: the
publisher's "Learn more" page (``config/chg-tw-001-dev.json`` -> ``learn_more``) licenses use, publication and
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
* every request is recorded in a ``FetchLog`` (CHG-TW-009) and errors are classified, never silent.

Nothing here publishes anything. Output goes to the git-ignored ``data/local/`` tree.
"""
from __future__ import annotations

import hashlib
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
    """robots.txt is unreadable (5xx / network) or disallows the API path: nothing is fetched."""


def load_config(path: Path = CONFIG) -> dict:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    if cfg.get("env") != "DEV":
        raise RuntimeError("CHG-TW-027 config must name env DEV")
    if urlsplit(cfg["api_url"]).scheme != "https" or urlsplit(cfg["robots_url"]).scheme != "https":
        raise RuntimeError("CHG-TW-027 fetch URLs must be https")
    if int(cfg["page_size"]) > 100:
        raise RuntimeError("page_size above 100 is refused by the API (HTTP 500)")
    return cfg


def _http_get(url: str, *, user_agent: str, timeout: int = 90) -> tuple[int, bytes]:
    """GET once; returns (status, body) for any HTTP status. Network errors raise. TLS is always verified."""
    req = urllib.request.Request(url, headers={"User-Agent": user_agent, "Accept": "application/json, */*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (https only, checked by caller)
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


def fetch_delta(cfg: dict, date_from: date, date_to: date, raw_dir: Path, *,
                http_get: HttpGet | None = None, sleep: Callable[[float], None] = time.sleep,
                now: Callable[[], datetime] | None = None) -> dict:
    """Fetch the release pages for [date_from, date_to] into ``raw_dir``; returns the manifest (also written)."""
    now = now or (lambda: datetime.now(SAST))
    get = http_get or (lambda url: _http_get(url, user_agent=cfg["user_agent"]))
    pause = float(cfg["pause_seconds"])
    log = FetchLog(SOURCE_ID)
    api_host = urlsplit(cfg["api_url"]).netloc
    manifest: dict = {
        "rfc": "CHG-TW-027", "source_id": SOURCE_ID, "api_url": cfg["api_url"], "licence": cfg["licence"],
        "learn_more": cfg["learn_more"], "date_from": date_from.isoformat(), "date_to": date_to.isoformat(),
        "started_sast": now().isoformat(timespec="seconds"), "page_size": int(cfg["page_size"]),
        "pages": [], "releases": 0, "complete": False, "errors": [],
    }
    raw_dir.mkdir(parents=True, exist_ok=True)
    requests_made = 0
    started_mono = time.monotonic()

    def polite(url: str, ok_statuses: tuple[int, ...] = (200,)) -> tuple[int, bytes]:
        """One request after a pause; every request is logged, and an HTTP error status is an error event."""
        nonlocal requests_made
        if requests_made:
            sleep(pause)
        requests_made += 1
        try:
            status, content = get(url)
        except Exception as e:  # noqa: BLE001
            log.error(url, e)
            raise
        if status in ok_statuses:
            log.ok(url, nbytes=len(content))
        else:
            log.error(url, urllib.error.HTTPError(url, status, "HTTP error", None, None))
        return status, content

    try:
        manifest.update(robots_check(cfg, lambda u: polite(u, (200, 404)), sleep))
    except FetchRefused as e:
        manifest["errors"].append(str(e))
        manifest["finished_sast"] = now().isoformat(timespec="seconds")
        manifest["fetch_log"] = log.summary()
        _write_manifest(raw_dir, manifest)
        return manifest
    state = {"end": False, "consecutive_leaf_failures": 0}
    sizes = [int(x) for x in cfg["split_sizes"]]  # e.g. [100, 50, 25, 5, 1]; each divides the one before
    manifest["skipped_unreadable"] = 0
    manifest["splits"] = 0

    def page_url(offset: int, size: int) -> str:
        url = cfg["api_url"] + "?" + urlencode({"PageNumber": offset // size + 1, "PageSize": size,
                                                "dateFrom": date_from.isoformat(), "dateTo": date_to.isoformat()})
        if urlsplit(url).netloc != api_host:  # defensive: only the configured API host is ever requested
            raise FetchRefused("request outside the configured API host")
        return url

    def read_range(offset: int, size: int, level: int) -> bool:
        """Fetch releases [offset, offset+size). A page the API cannot serve (HTTP 5xx, timeout) is split into
        smaller pages so one unreadable notice costs one notice, not a whole page. Returns False to stop."""
        if time.monotonic() - started_mono > float(cfg["max_runtime_seconds"]):
            manifest["errors"].append(f"stopped at max_runtime_seconds={cfg['max_runtime_seconds']}; the window is incomplete")
            return False
        if requests_made >= int(cfg["max_requests"]):
            manifest["errors"].append(f"stopped at max_requests={cfg['max_requests']}; the window is incomplete")
            return False
        status, content, err = None, b"", None
        try:
            status, content = polite(page_url(offset, size))
        except Exception as e:  # noqa: BLE001 - logged by polite
            err = classify_error(e)[0]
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
            if len(releases) < size or not (data.get("links") or {}).get("next"):
                state["end"] = True
            return True
        if status is not None and 400 <= status < 500:
            manifest["errors"].append(f"offset {offset} size {size}: HTTP {status}")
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
            return False
        return True

    stopped = False
    offset = 0
    top = sizes[0]
    while not state["end"]:
        if not read_range(offset, top, 0):
            stopped = True
            break
        offset += top
    manifest["complete"] = state["end"] and not stopped
    # An unreadable single notice is an error entry but does not make the rest of the window untrustworthy;
    # it is counted in skipped_unreadable and the window is reported as complete-with-skips.
    manifest["complete_with_skips"] = manifest["complete"] and manifest["skipped_unreadable"] > 0
    manifest["finished_sast"] = now().isoformat(timespec="seconds")
    manifest["requests"] = requests_made
    manifest["fetch_log"] = log.summary()
    _write_manifest(raw_dir, manifest)
    return manifest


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


def read_state(raw_root: Path) -> dict:
    p = raw_root / STATE_NAME
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def run_fetch(*, cfg: dict | None = None, today: date | None = None, raw_root: Path = RAW_DIR,
              rows_path: Path = DELTA_ROWS, summary_path: Path = DELTA_SUMMARY,
              http_get: HttpGet | None = None, sleep: Callable[[float], None] = time.sleep,
              pinned_path: Path | None = None, now: Callable[[], datetime] | None = None) -> dict:
    """Fetch the new window, stage and classify all staged windows. An incomplete window is reported, not hidden."""
    cfg = cfg or load_config()
    now = now or (lambda: datetime.now(SAST))
    today = today or now().date()
    date_from, date_to = window_for(cfg, today, read_state(raw_root))
    raw_dir = raw_root / f"{date_from.isoformat()}_{date_to.isoformat()}"
    if raw_dir.exists():  # a re-run of the same window replaces that window's pages (never mixes two fetches)
        for p in raw_dir.glob("page-*.json"):
            p.unlink()
    manifest = fetch_delta(cfg, date_from, date_to, raw_dir, http_get=http_get, sleep=sleep, now=now)
    if manifest["complete"]:
        _write_json(raw_root / STATE_NAME, {"last_complete_to": date_to.isoformat()})
    retrieved = now().strftime("%Y-%m-%d %H:%M SAST (Africa/Johannesburg)")
    rows, summary = build_delta_rows(raw_root, manifest, retrieved_at=retrieved, pinned=pinned_ocids(pinned_path))
    rows_path.parent.mkdir(parents=True, exist_ok=True)
    rows_path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
    summary["error_kinds"] = sorted({e.split(":", 1)[-1].strip().split(" (")[0] for e in manifest["errors"]})
    summary["fetched_at_sast"] = retrieved
    _write_json(summary_path, summary)
    return summary


def _write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


__all__ = ["run_fetch", "fetch_delta", "load_config", "FetchRefused", "scrub_url"]
