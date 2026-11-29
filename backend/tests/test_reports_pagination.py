import uuid

import pytest
from httpx import AsyncClient
from pypdf import PdfReader
from io import BytesIO

from tests.scan_fixtures import add_completed_scan
from tests.test_scans_api import _register_and_login

API = "/api/v1"


@pytest.mark.asyncio
async def test_pdf_contains_stored_findings(client: AsyncClient, db_session) -> None:
    token = await _register_and_login(client, "pdf@example.com")
    me = await client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
    scan = await add_completed_scan(
        db_session,
        uuid.UUID(me.json()["id"]),
        "https://pdf-example.test/",
        [("image-alt", "critical", 1)],
    )
    resp = await client.get(f"{API}/scans/{scan.id}/report.pdf", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/pdf")
    assert resp.content.startswith(b"%PDF")
    reader = PdfReader(BytesIO(resp.content))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "AccessBridge" in text
    assert "https://pdf-example.test/" in text
    assert "image-alt" in text
    assert "Fix image-alt" in text
    assert "not an accessibility certification" in text.lower() or "not an" in text.lower()


@pytest.mark.asyncio
async def test_pdf_rejected_for_incomplete_scan(client: AsyncClient, db_session) -> None:
    token = await _register_and_login(client, "pdf-pending@example.com")
    me = await client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
    from app.models.scan import Scan, ScanStatus

    scan = Scan(
        user_id=uuid.UUID(me.json()["id"]),
        target_url="https://example.com/",
        status=ScanStatus.PENDING,
    )
    db_session.add(scan)
    await db_session.commit()
    await db_session.refresh(scan)
    resp = await client.get(f"{API}/scans/{scan.id}/report.pdf", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_pagination_and_dashboard(client: AsyncClient, db_session) -> None:
    token = await _register_and_login(client, "page@example.com")
    me = await client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
    uid = uuid.UUID(me.json()["id"])
    await add_completed_scan(db_session, uid, "https://a.example/", [("image-alt", "critical", 1)])
    await add_completed_scan(db_session, uid, "https://b.example/", [("label", "serious", 1)])

    page = await client.get(
        f"{API}/scans",
        params={"limit": 1, "offset": 0},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert page.status_code == 200
    body = page.json()
    assert body["total"] == 2
    assert body["limit"] == 1
    assert len(body["items"]) == 1

    stats = await client.get(f"{API}/scans/stats", headers={"Authorization": f"Bearer {token}"})
    assert stats.status_code == 200
    data = stats.json()
    assert data["total_scans"] == 2
    assert data["distinct_urls"] == 2
    assert data["total_violations"] == 2
    assert data["impacts"]["critical"] == 1
    assert data["impacts"]["serious"] == 1
    assert data["latest"]["id"]
    assert data["automated_pass_ratio"] is not None