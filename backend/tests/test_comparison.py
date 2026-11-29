import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.scan import ScanStatus
from app.services.comparison import compare_scans
from tests.scan_fixtures import add_completed_scan
from tests.test_scans_api import _register_and_login

API = "/api/v1"


@pytest.mark.asyncio
async def test_compare_new_persistent_resolved_and_severity(db_session: AsyncSession) -> None:
    from app.models.user import User
    from app.core.security import hash_password

    user = User(email="cmp@example.com", password_hash=hash_password("securepass123"))
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    baseline = await add_completed_scan(
        db_session,
        user.id,
        "https://example.com/",
        [("image-alt", "serious", 1), ("label", "critical", 1)],
    )
    current = await add_completed_scan(
        db_session,
        user.id,
        "https://example.com/",
        [("image-alt", "critical", 2), ("button-name", "minor", 1)],
    )
    # compare_scans expects loaded violations
    from sqlalchemy.orm import selectinload
    from sqlalchemy import select
    from app.models.scan import Scan
    from app.models.violation import Violation

    async def load(scan_id):
        result = await db_session.execute(
            select(Scan).options(selectinload(Scan.violations).selectinload(Violation.nodes)).where(Scan.id == scan_id)
        )
        return result.scalar_one()

    payload = compare_scans(await load(baseline.id), await load(current.id))
    by_id = {item["rule_id"]: item for item in payload["items"]}
    assert by_id["image-alt"]["status"] == "persistent"
    assert by_id["image-alt"]["impact_change"] == "increased"
    assert by_id["label"]["status"] == "resolved"
    assert by_id["button-name"]["status"] == "new"
    assert payload["new_count"] == 1
    assert payload["resolved_count"] == 1
    assert payload["persistent_count"] == 1
    assert payload["severity_changed_count"] == 1
    assert payload["same_url"] is True
    assert "not proof" in payload["disclaimer"].lower() or "not" in payload["disclaimer"].lower()


@pytest.mark.asyncio
async def test_compare_api_and_authorization(client: AsyncClient, db_session: AsyncSession) -> None:
    token_a = await _register_and_login(client, "owner-cmp@example.com")
    token_b = await _register_and_login(client, "other-cmp@example.com")
    me = await client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token_a}"})
    user_id = me.json()["id"]

    import uuid as uuid_mod

    uid = uuid_mod.UUID(user_id)
    a = await add_completed_scan(db_session, uid, "https://example.com/", [("image-alt", "serious", 1)])
    b = await add_completed_scan(db_session, uid, "https://example.com/", [("image-alt", "serious", 1), ("label", "critical", 1)])

    ok = await client.get(
        f"{API}/scans/compare",
        params={"baseline_id": str(a.id), "current_id": str(b.id)},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["new_count"] == 1
    assert body["persistent_count"] == 1
    assert any(i["rule_id"] == "label" and i["status"] == "new" for i in body["items"])

    forbidden = await client.get(
        f"{API}/scans/compare",
        params={"baseline_id": str(a.id), "current_id": str(b.id)},
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert forbidden.status_code == 404

    same = await client.get(
        f"{API}/scans/compare",
        params={"baseline_id": str(a.id), "current_id": str(a.id)},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert same.status_code == 400


@pytest.mark.asyncio
async def test_cross_user_scan_detail(client: AsyncClient, db_session: AsyncSession) -> None:
    token_a = await _register_and_login(client, "iso-a@example.com")
    token_b = await _register_and_login(client, "iso-b@example.com")
    me = await client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token_a}"})
    import uuid as uuid_mod

    scan = await add_completed_scan(
        db_session, uuid_mod.UUID(me.json()["id"]), "https://example.com/", [("html-has-lang", "serious", 1)]
    )
    other = await client.get(f"{API}/scans/{scan.id}", headers={"Authorization": f"Bearer {token_b}"})
    assert other.status_code == 404
    pdf = await client.get(f"{API}/scans/{scan.id}/report.pdf", headers={"Authorization": f"Bearer {token_b}"})
    assert pdf.status_code == 404