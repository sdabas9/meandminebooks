import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_signup():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/auth/signup", json={
            "email": "parent@example.com",
            "name": "Test Parent",
            "password": "securepass123",
        })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "parent@example.com"
    assert "id" in data


@pytest.mark.asyncio
async def test_login():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post("/auth/signup", json={
            "email": "login@example.com",
            "name": "Login User",
            "password": "securepass123",
        })
        resp = await client.post("/auth/login", json={
            "email": "login@example.com",
            "password": "securepass123",
        })
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post("/auth/signup", json={
            "email": "wrong@example.com",
            "name": "Wrong Pass",
            "password": "securepass123",
        })
        resp = await client.post("/auth/login", json={
            "email": "wrong@example.com",
            "password": "wrongpassword",
        })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_me():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post("/auth/signup", json={
            "email": "me@example.com",
            "name": "Me User",
            "password": "securepass123",
        })
        login_resp = await client.post("/auth/login", json={
            "email": "me@example.com",
            "password": "securepass123",
        })
        token = login_resp.json()["access_token"]
        resp = await client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "me@example.com"
