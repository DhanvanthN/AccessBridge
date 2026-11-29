"""Ensure axe-core script is available locally for injection (no CDN fetch during scans)."""

from __future__ import annotations

import logging
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
AXE_PATH = ASSETS_DIR / "axe.min.js"
AXE_VERSION = "4.10.2"
AXE_CDN_URL = f"https://cdnjs.cloudflare.com/ajax/libs/axe-core/{AXE_VERSION}/axe.min.js"


def ensure_axe_script() -> Path:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    if AXE_PATH.is_file() and AXE_PATH.stat().st_size > 10_000:
        return AXE_PATH

    logger.info("Downloading axe-core %s to %s", AXE_VERSION, AXE_PATH)
    response = httpx.get(AXE_CDN_URL, timeout=60.0, follow_redirects=True)
    response.raise_for_status()
    AXE_PATH.write_bytes(response.content)
    return AXE_PATH


def load_axe_script_content() -> str:
    path = ensure_axe_script()
    return path.read_text(encoding="utf-8")