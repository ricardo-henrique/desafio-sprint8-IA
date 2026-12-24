import io
import uuid

from fastapi.testclient import TestClient
from pypdf import PdfWriter

from backend.app import app


def register_and_login(client: TestClient) -> dict[str, str]:
    email = f"document-{uuid.uuid4()}@example.com"
    password = "ValidPass123!"

    register_response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password},
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert login_response.status_code == 200
    return {"Authorization": f"Bearer {login_response.json()['access_token']}"}


def create_pdf() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=300)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def test_upload_rejects_fake_pdf_and_accepts_valid_pdf() -> None:
    with TestClient(app) as client:
        headers = register_and_login(client)

        organization_response = client.post(
            "/api/v1/organizations",
            headers=headers,
            json={"name": "Documentos Ltda", "slug": f"docs-{uuid.uuid4()}"},
        )
        organization_id = organization_response.json()["id"]

        contract_response = client.post(
            f"/api/v1/organizations/{organization_id}/contracts",
            headers=headers,
            json={"title": "Contrato de prestação"},
        )
        contract_id = contract_response.json()["id"]
        upload_url = (
            f"/api/v1/organizations/{organization_id}/contracts/{contract_id}/documents"
        )

        fake_response = client.post(
            upload_url,
            headers=headers,
            files={"file": ("fake.pdf", b"not a pdf", "application/pdf")},
        )
        valid_response = client.post(
            upload_url,
            headers=headers,
            files={"file": ("contract.pdf", create_pdf(), "application/pdf")},
        )
        extraction_response = client.post(
            f"{upload_url}/{valid_response.json()['id']}/extract",
            headers=headers,
        )

    assert fake_response.status_code == 415
    assert valid_response.status_code == 201
    assert valid_response.json()["page_count"] == 1
    assert valid_response.json()["sha256"]
    assert extraction_response.status_code == 200
    assert len(extraction_response.json()) == 1


def test_document_content_isolated_by_organization() -> None:
    with TestClient(app) as client:
        owner_headers = register_and_login(client)
        outsider_headers = register_and_login(client)

        organization_response = client.post(
            "/api/v1/organizations",
            headers=owner_headers,
            json={"name": "Privada Ltda", "slug": f"private-{uuid.uuid4()}"},
        )
        organization_id = organization_response.json()["id"]

        contract_response = client.post(
            f"/api/v1/organizations/{organization_id}/contracts",
            headers=owner_headers,
            json={"title": "Contrato privado"},
        )
        contract_id = contract_response.json()["id"]
        upload_url = (
            f"/api/v1/organizations/{organization_id}/contracts/{contract_id}/documents"
        )

        upload_response = client.post(
            upload_url,
            headers=owner_headers,
            files={"file": ("private.pdf", create_pdf(), "application/pdf")},
        )
        document_id = upload_response.json()["id"]

        outsider_content = client.get(
            f"{upload_url}/{document_id}/content",
            headers=outsider_headers,
        )

    assert upload_response.status_code == 201
    assert outsider_content.status_code == 404


def test_document_delete_removes_document_and_pages() -> None:
    with TestClient(app) as client:
        owner_headers = register_and_login(client)
        outsider_headers = register_and_login(client)

        organization_response = client.post(
            "/api/v1/organizations",
            headers=owner_headers,
            json={"name": "Remoção Ltda", "slug": f"remove-{uuid.uuid4()}"},
        )
        organization_id = organization_response.json()["id"]

        contract_response = client.post(
            f"/api/v1/organizations/{organization_id}/contracts",
            headers=owner_headers,
            json={"title": "Contrato com PDF removível"},
        )
        contract_id = contract_response.json()["id"]
        upload_url = (
            f"/api/v1/organizations/{organization_id}/contracts/{contract_id}/documents"
        )

        upload_response = client.post(
            upload_url,
            headers=owner_headers,
            files={"file": ("contract.pdf", create_pdf(), "application/pdf")},
        )
        document_id = upload_response.json()["id"]
        extract_response = client.post(
            f"{upload_url}/{document_id}/extract",
            headers=owner_headers,
        )

        outsider_delete = client.delete(
            f"{upload_url}/{document_id}",
            headers=outsider_headers,
        )
        owner_delete = client.delete(
            f"{upload_url}/{document_id}",
            headers=owner_headers,
        )
        list_after_delete = client.get(upload_url, headers=owner_headers)
        pages_after_delete = client.get(
            f"{upload_url}/{document_id}/pages",
            headers=owner_headers,
        )
        content_after_delete = client.get(
            f"{upload_url}/{document_id}/content",
            headers=owner_headers,
        )

    assert upload_response.status_code == 201
    assert extract_response.status_code == 200
    assert outsider_delete.status_code == 404
    assert owner_delete.status_code == 204
    assert list_after_delete.status_code == 200
    assert list_after_delete.json() == []
    assert pages_after_delete.status_code == 200
    assert pages_after_delete.json() == []
    assert content_after_delete.status_code == 404
