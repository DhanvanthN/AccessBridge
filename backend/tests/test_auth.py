import pytest
from httpx import AsyncClient

API = "/api/v1/auth"


@pytest.mark.asyncio
async def test_register_and_login(client: AsyncClient) -> None:
    email = "dev@example.com"
    password = "securepass123"

    register_resp = await client.post(f"{API}/register", json={"email": email, "password": password})
    assert register_resp.status_code == 201
    body = register_resp.json()
    assert body["email"] == email
    assert "id" in body

    login_resp = await client.post(f"{API}/login", json={"email": email, "password": password})
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    assert token

    me_resp = await client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == email


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient) -> None:
    payload = {"email": "dupe@example.com", "password": "securepass123"}
    assert (await client.post(f"{API}/register", json=payload)).status_code == 201
    dup = await client.post(f"{API}/register", json=payload)
    assert dup.status_code == 400


@pytest.mark.asyncio
async def test_login_invalid_password(client: AsyncClient) -> None:
    email = "wrong@example.com"
    await client.post(f"{API}/register", json={"email": email, "password": "securepass123"})
    bad = await client.post(f"{API}/login", json={"email": email, "password": "wrongpassword"})
    assert bad.status_code == 401


@pytest.mark.asyncio
async def test_me_requires_auth(client: AsyncClient) -> None:
    resp = await client.get(f"{API}/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_logout_authenticated(client: AsyncClient) -> None:
    email = "logout@example.com"
    password = "securepass123"
    await client.post(f"{API}/register", json={"email": email, "password": password})
    login = await client.post(f"{API}/login", json={"email": email, "password": password})
    token = login.json()["access_token"]
    resp = await client.post(f"{API}/logout", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200