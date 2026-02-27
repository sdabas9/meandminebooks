import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


async def get_auth_token(client: AsyncClient) -> str:
    await client.post("/auth/signup", json={
        "email": "bookuser@example.com",
        "name": "Book User",
        "password": "securepass123",
    })
    resp = await client.post("/auth/login", json={
        "email": "bookuser@example.com",
        "password": "securepass123",
    })
    return resp.json()["access_token"]


@pytest.mark.asyncio
async def test_create_book():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        token = await get_auth_token(client)
        resp = await client.post(
            "/books/",
            json={"kid_name": "Luna", "kid_age": 5, "theme": "kindness"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 201
    data = resp.json()
    assert data["kid_name"] == "Luna"
    assert data["status"] == "pending"


@pytest.mark.asyncio
async def test_list_books():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        token = await get_auth_token(client)
        await client.post(
            "/books/",
            json={"kid_name": "Max", "kid_age": 7, "theme": "courage"},
            headers={"Authorization": f"Bearer {token}"},
        )
        resp = await client.get("/books/", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_get_book():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        token = await get_auth_token(client)
        create_resp = await client.post(
            "/books/",
            json={"kid_name": "Zoe", "kid_age": 4, "theme": "empathy"},
            headers={"Authorization": f"Bearer {token}"},
        )
        book_id = create_resp.json()["id"]
        resp = await client.get(f"/books/{book_id}", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["kid_name"] == "Zoe"
