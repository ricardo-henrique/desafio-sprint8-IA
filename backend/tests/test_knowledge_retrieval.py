import uuid

from fastapi.testclient import TestClient
from sqlalchemy import update

from backend.app import app
from backend.db.session import session_maker
from backend.models.user import User


def register_login_and_promote(client: TestClient) -> dict[str, str]:
    email = f"knowledge-{uuid.uuid4()}@example.com"
    password = "ValidPass123!"

    register_response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password},
    )
    assert register_response.status_code == 201

    import asyncio

    async def promote() -> None:
        async with session_maker() as session:
            await session.execute(
                update(User).where(User.email == email).values(is_superuser=True)
            )
            await session.commit()

    asyncio.run(promote())

    login_response = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert login_response.status_code == 200
    return {"Authorization": f"Bearer {login_response.json()['access_token']}"}


def test_knowledge_is_not_searchable_before_publication() -> None:
    with TestClient(app) as client:
        headers = register_login_and_promote(client)
        unique_marker = f"TOKEN{uuid.uuid4().hex.upper()}"

        ingest_response = client.post(
            "/api/v1/knowledge/documents",
            headers=headers,
            json={
                "jurisdiction": "BR",
                "issuer": "Fonte oficial sintética de teste",
                "norm_type": "legislacao",
                "norm_identifier": f"NORM{unique_marker}",
                "title": "Documento sintético de teste",
                "canonical_url": "https://example.com/teste-001",
                "version_label": "1.0",
                "publication_date": "2026-01-01",
                "effective_from": "2026-01-01",
                "effective_to": None,
                "text": f"A cláusula de pagamento deve informar prazo, valor e forma de quitação {unique_marker}.",
            },
        )
        assert ingest_response.status_code == 201

        before_publish = client.post(
            "/api/v1/knowledge/search",
            headers=headers,
            json={"query": unique_marker, "jurisdiction": "BR"},
        )
        assert before_publish.status_code == 200
        assert before_publish.json() == []

        document_id = ingest_response.json()["document_id"]
        publish_response = client.post(
            f"/api/v1/knowledge/documents/{document_id}/publish",
            headers=headers,
        )

        after_publish = client.post(
            "/api/v1/knowledge/search",
            headers=headers,
            json={"query": unique_marker, "jurisdiction": "BR"},
        )

    assert publish_response.status_code == 200
    assert len(after_publish.json()) == 1
    assert after_publish.json()[0]["norm_identifier"] == f"NORM{unique_marker}"
