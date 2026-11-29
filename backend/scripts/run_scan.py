"""Standalone scanner POC CLI."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.scanner.engine import AccessibilityScanEngine  # noqa: E402


async def _main() -> int:
    parser = argparse.ArgumentParser(description="Run a standalone AccessBridge accessibility scan")
    parser.add_argument("url", help="Public http(s) URL to scan")
    parser.add_argument("--timeout", type=int, default=None, help="Timeout seconds")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    args = parser.parse_args()

    engine = AccessibilityScanEngine()
    result = await engine.scan_url(args.url, timeout_seconds=args.timeout)
    payload = engine.to_json_dict(result)
    if args.pretty:
        print(json.dumps(payload, indent=2))
    else:
        print(json.dumps(payload))
    return 0 if result.status == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(_main()))