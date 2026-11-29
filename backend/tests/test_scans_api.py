import asyncio
import socket
import sys
import uuid
from pathlib import Path

import pytest
from httpx import AsyncClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "test-site"))
from server import start_server  # noqa: E402

API = "/api/v1"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="module")
def defective_site_url():
    port = _free_port()
    httpd = start_server("127.0.0.1", port)
    yield f"http://127.0.0.1:{port}/"
    httpd.shutdown()


async def _register_and_login(client: AsyncClient, email: str) -> str:
    password = "securepass123"
    await client.post(f"{API}/auth/register", json={"email": email, "password": password})
    login = await client.post(f"{API}/auth/login", json={"email": email, "password": password})
    return login.json()["access_token"]


async def _wait_for_scan(client: AsyncClient, token: str, scan_id: str, timeout: float = 90.0) -> dict:
    headers = {"Authorization": f"Bearer {token}"}
    deadline = asyncio.get_event_loop().time() + timeout
    while asyncio.get_event_loop().time() < deadline:
        resp = await client.get(f"{API}/scans/{scan_id}", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        if data["status"] in ("completed", "failed"):
            return data
        await asyncio.sleep(1.0)
    raise TimeoutError(f"Scan {scan_id} did not finish")


@pytest.mark.asyncio
async def test_create_scan_persists_violations(
    client: AsyncClient,
    defective_site_url: str,
) -> None:
    token = await _register_and_login(client, "scanner-user@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create = await client.post(f"{API}/scans", json={"url": defective_site_url}, headers=headers)
    assert create.status_code == 202
    scan_id = create.json()["scan"]["id"]

    detail = await _wait_for_scan(client, token, scan_id)
    assert detail["status"] == "completed"
    assert detail["violation_count"] > 0
    assert len(detail["violations"]) > 0
    assert detail["violations"][0]["nodes"]


@pytest.mark.asyncio
async def test_ssrf_rejected_on_create(client: AsyncClient, monkeypatch) -> None:
    from app.config import get_settings

    monkeypatch.setenv("SCAN_ALLOW_PRIVATE_TARGETS", "false")
    get_settings.cache_clear()
    token = await _register_and_login(client, "ssrf-user@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    resp = await client.post(f"{API}/scans", json={"url": "http://127.0.0.1/"}, headers=headers)
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_scan_authorization(client: AsyncClient, defective_site_url: str) -> None:
    token_a = await _register_and_login(client, "owner@example.com")
    token_b = await _register_and_login(client, "other@example.com")

    create = await client.post(
        f"{API}/scans",
        json={"url": defective_site_url},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    scan_id = create.json()["scan"]["id"]
    await _wait_for_scan(client, token_a, scan_id)

    forbidden = await client.get(
        f"{API}/scans/{scan_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert forbidden.status_code == 404


@pytest.mark.asyncio
async def test_malformed_url_rejected(client: AsyncClient) -> None:
    token = await _register_and_login(client, "malformed@example.com")
    resp = await client.post(
        f"{API}/scans",
        json={"url": "not-a-url"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 422 or resp.status_code == 400