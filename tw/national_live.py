"""National live eTenders feed: national live eTenders OCDS pipeline (DEV staging; publishes nothing).

Combines:
  1. City of Cape Town baseline (supplier legal-form classification DEV export, with City register PDF links and owner holds),
  2. National pinned baseline (additional buyers stage 'all' from OCP publication 143, up to 20 Sep 2026), and
  3. Live eTenders OCDS API delta rows (incremental eTenders fetch tw/ocds_delta.py, robots-first fail-closed,
     from 2026-09-20 to today across all national, provincial and municipal buyers).

Applies the ten shared watch-site privacy rules (shared privacy rules) with business and trading names staying
public (16 Dec 2026 settlement) while personal-looking names, sole traders and held rows remain masked.
Never publishes, pushes or changes indexing.
"""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Callable, Iterable, Mapping

from tw import national, ocds_delta, site_build
from tw.config import ROOT, load_config as load_dev_config, ocds_input_path
from tw.popia import assert_clean
from tw.supplier_type import assert_no_silent_hide

CONFIG = ROOT / "config" / "national_live.json"
DEFAULT_OUT = ROOT / "data" / "local" / "site-build-national-live"


class LiveConfigError(RuntimeError):
    pass


class DeltaFetchFailed(RuntimeError):
    """Raised when the live eTenders delta fetch failed or staged delta artifacts are missing (national eTenders reliability improvements)."""


def load_live_config(path: Path = CONFIG) -> dict:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    if cfg.get("env") != "DEV":
        raise LiveConfigError("national live eTenders feed config must name env DEV")
    if cfg.get("publish_enabled") is not False:
        raise LiveConfigError("national live eTenders feed config must keep publish_enabled false")
    if cfg.get("push_log") is not False:
        raise LiveConfigError("national live eTenders feed config must keep push_log false")
    if cfg.get("indexing") != "off":
        raise LiveConfigError("national live eTenders feed config must keep indexing off")
    return cfg


def row_key(row: Mapping) -> tuple[str, str, str]:
    return (
        str(row.get("ocid") or ""),
        str(row.get("award_id") or ""),
        str(row.get("name_key") or ""),
    )


def merge_national_live_rows(
    city_rows: Iterable[Mapping],
    pinned_national_rows: Iterable[Mapping],
    delta_rows: Iterable[Mapping],
) -> tuple[list[dict], dict]:
    """Merge pinned national rows and live eTenders delta rows without repeating any City baseline row.

    Rules:
      - Any (ocid, award_id, name_key) in city_rows stays in the City baseline (preserving City PDF links
        and POPIA holds).
      - For non-City keys, a live delta row supersedes a pinned national row with the same key.
      - Any live delta row with a new key (including new City of Cape Town awards after 20 Sep 2026) is added.
      - Redacts PII-like / loaded-word raw tender fields and verifies POPIA cleanliness and classification.
    Returns (extra_rows, stats) where extra_rows is passed to site_build.run_build.
    """
    city_keys = {row_key(r) for r in city_rows}
    by_key: dict[tuple[str, str, str], dict] = {}
    pinned_kept = 0
    for r in pinned_national_rows:
        k = row_key(r)
        if k in city_keys:
            continue
        if k not in by_key:
            by_key[k] = dict(r)
            pinned_kept += 1

    delta_skipped_city = 0
    delta_updated_national = 0
    delta_new_rows = 0
    delta_new_city_rows = 0
    for r in delta_rows:
        k = row_key(r)
        if k in city_keys:
            delta_skipped_city += 1
            continue
        d = dict(r)
        if k in by_key:
            delta_updated_national += 1
        else:
            delta_new_rows += 1
            if (d.get("buyer_name") or "").strip().casefold() == "city of cape town":
                delta_new_city_rows += 1
        by_key[k] = d

    extra_rows = list(by_key.values())
    redacted = national.redact_id_like(extra_rows)
    assert_clean(extra_rows, context="national_live")
    assert_no_silent_hide(extra_rows, len(extra_rows))
    stats = {
        "city_baseline_rows": len(city_keys),
        "pinned_national_rows": pinned_kept,
        "delta_skipped_city_overlap": delta_skipped_city,
        "delta_updated_national": delta_updated_national,
        "delta_new_rows": delta_new_rows,
        "delta_new_city_rows": delta_new_city_rows,
        "extra_rows_total": len(extra_rows),
        "total_rows": len(city_keys) + len(extra_rows),
        "fields_redacted_popia": redacted,
    }
    return extra_rows, stats


def effective_retrieved_date(delta_summary: Mapping | None, fallback_date: str) -> str:
    """Use the live fetch date when live releases were fetched; otherwise keep the fallback date."""
    if not delta_summary:
        return fallback_date
    fetched = str(delta_summary.get("fetched_at_sast") or "")
    has_live = (
        int(delta_summary.get("releases_fetched_this_run") or 0) > 0
        or int(delta_summary.get("notices_distinct") or 0) > 0
    )
    if has_live and len(fetched) >= 10 and fetched[4] == "-" and fetched[7] == "-":
        return fetched[:10]
    return fallback_date


def _read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def validate_delta_state(
    delta_summary: Mapping | None,
    delta_rows_path: Path,
    *,
    require_complete: bool = False,
) -> dict:
    """National eTenders reliability improvements: fail closed if the delta fetch failed, is missing, or staged rows are absent."""
    if not isinstance(delta_summary, Mapping):
        raise DeltaFetchFailed("delta fetch summary missing; fail closed")
    outcome = delta_summary.get("outcome")
    if outcome == "fail":
        reason = delta_summary.get("fail_reason") or "delta fetch failed"
        raise DeltaFetchFailed(f"delta fetch outcome is fail ({reason}); fail closed")
    if outcome not in ("ok", "amber"):
        raise DeltaFetchFailed(f"delta fetch outcome {outcome!r} is not ok or amber; fail closed")
    if require_complete and outcome != "ok":
        raise DeltaFetchFailed(f"delta fetch outcome is {outcome!r} and require_complete is set; fail closed")
    if not delta_rows_path.is_file():
        raise DeltaFetchFailed("staged delta rows file missing; fail closed")
    return {
        "outcome": outcome,
        "complete": bool(delta_summary.get("complete")),
        "require_complete": bool(require_complete),
    }


def run_national_live_build(
    *,
    out_dir: Path = DEFAULT_OUT,
    fetch: bool = True,
    max_requests: int | None = None,
    max_runtime_seconds: int | None = None,
    chunk_days: int | None = None,
    require_complete: bool = False,
    cfg: dict | None = None,
    fetch_cfg: dict | None = None,
    delta_rows_path: Path | None = None,
    delta_summary_path: Path | None = None,
    today: date | None = None,
    now: Callable[[], datetime] | None = None,
) -> dict:
    """Run the DEV national live eTenders pipeline and build/scan the local site. Publishes nothing."""
    live_cfg = cfg or load_live_config()
    nat_cfg = national.load_national_config()
    dev_cfg = load_dev_config()
    rows_path = ocds_delta.DELTA_ROWS if delta_rows_path is None else Path(delta_rows_path)
    summary_path = ocds_delta.DELTA_SUMMARY if delta_summary_path is None else Path(delta_summary_path)

    delta_summary: dict | None = None
    if fetch:
        fcfg = dict(fetch_cfg or ocds_delta.load_config())
        if max_requests is not None:
            fcfg["max_requests"] = int(max_requests)
        if max_runtime_seconds is not None:
            fcfg["max_runtime_seconds"] = int(max_runtime_seconds)
        try:
            pinned = ocds_input_path(dev_cfg)
        except FileNotFoundError:
            pinned = None
        delta_summary = ocds_delta.run_fetch(
            cfg=fcfg,
            today=today,
            rows_path=rows_path,
            summary_path=summary_path,
            pinned_path=pinned,
            now=now,
            chunk_days=chunk_days,
        )
    elif summary_path.is_file():
        delta_summary = json.loads(summary_path.read_text(encoding="utf-8"))

    delta_validation = validate_delta_state(
        delta_summary,
        rows_path,
        require_complete=require_complete,
    )

    city_rows = _read_jsonl(site_build.CLASSIFIED)
    pinned_rows = national.ingest("all", cfg=nat_cfg)
    delta_rows = _read_jsonl(rows_path)
    extra_rows, merge_stats = merge_national_live_rows(city_rows, pinned_rows, delta_rows)

    min_rows = int(live_cfg.get("min_total_rows") or 0)
    if merge_stats["total_rows"] < min_rows:
        raise national.StageOutOfBounds(
            f"national_live total rows {merge_stats['total_rows']} below minimum {min_rows}"
        )

    muni = national.municipal_buyers(extra_rows, nat_cfg)
    fallback_date = (dev_cfg["etenders_ocds"].get("publicfunds_fetched_at_sast") or "")[:10]
    retrieved = effective_retrieved_date(delta_summary, fallback_date)

    result = site_build.run_build(
        out_dir,
        extra_rows=extra_rows,
        municipal_buyers=muni,
        etenders_retrieved=retrieved,
    )
    result["rfc"] = live_cfg["rfc"]
    result["scope"] = live_cfg["scope"]
    result["etenders_retrieved"] = retrieved
    result["municipal_buyers"] = len(muni)
    result["merge"] = merge_stats
    result["delta_fetch"] = delta_summary
    result["delta_validation"] = delta_validation
    return result
