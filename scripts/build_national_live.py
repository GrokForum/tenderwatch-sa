#!/usr/bin/env python3
"""National live eTenders feed: DEV national live eTenders build and public-file scan (publishes nothing).

    python3 scripts/build_national_live.py                       # live fetch + national merge + build + scans
    python3 scripts/build_national_live.py --skip-fetch          # reuse already-staged live delta rows
    python3 scripts/build_national_live.py --max-requests 40 --max-runtime-seconds 120
    python3 scripts/build_national_live.py --out DIR

Writes only to git-ignored paths under data/local/. Publishes nothing, pushes nothing.
Exit code: 0 = built and every scan clean; 1 = scan finding; 2 = fail-closed error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tw.national_live import DEFAULT_OUT, run_national_live_build  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--skip-fetch", action="store_true")
    ap.add_argument("--max-requests", type=int)
    ap.add_argument("--max-runtime-seconds", type=int)
    ap.add_argument("--chunk-days", type=int)
    ap.add_argument("--require-complete", action="store_true")
    a = ap.parse_args(argv)
    try:
        result = run_national_live_build(
            out_dir=a.out,
            fetch=not a.skip_fetch,
            max_requests=a.max_requests,
            max_runtime_seconds=a.max_runtime_seconds,
            chunk_days=a.chunk_days,
            require_complete=a.require_complete,
        )
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"build": "FAIL", "error": f"{type(e).__name__}: {e}"}, indent=2))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["scans_clean"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
