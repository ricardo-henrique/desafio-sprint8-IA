import uuid

from fastapi.testclient import TestClient

from backend.app import app


def register_and_login(client: TestClient) -> tuple[str, dict[str, str]]:
    email = f"tenant-{uuid.uuid4()}@example.com"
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

    token = login_response.json()["access_token"]
    return register_response.json()["id"], {"Authorization": f"Bearer {token}"}


def test_contract_isolated_by_organization() -> None:
    with TestClient(app) as client:
        owner_id, owner_headers = register_and_login(client)
        outsider_id, outsider_headers = register_and_login(client)

        organization_response = client.post(
            "/api/v1/organizations",
            headers=owner_headers,
            json={"name": "Organização do proprietário", "slug": f"org-{uuid.uuid4()}"},
        )
        assert organization_response.status_code == 201
        organization_id = organization_response.json()["id"]

        contract_response = client.post(
            f"/api/v1/organizations/{organization_id}/contracts",
            headers=owner_headers,
            json={"title": "Contrato confidencial"},
        )
        assert contract_response.status_code == 201
        contract_id = contract_response.json()["id"]

        outsider_contract = client.get(
            f"/api/v1/organizations/{organization_id}/contracts/{contract_id}",
            headers=outsider_headers,
        )
        outsider_organization = client.get(
            f"/api/v1/organizations/{organization_id}",
            headers=outsider_headers,
        )
        outsider_list = client.get("/api/v1/organizations", headers=outsider_headers)

    assert owner_id != outsider_id
    assert outsider_contract.status_code == 404
    assert outsider_organization.status_code == 404
    assert outsider_list.status_code == 200
    assert outsider_list.json() == []


def test_contract_update_and_delete_isolated_by_organization() -> None:
    with TestClient(app) as client:
        _, owner_headers = register_and_login(client)
        _, outsider_headers = register_and_login(client)

        organization_response = client.post(
            "/api/v1/organizations",
            headers=owner_headers,
            json={"name": "Contratos Ltda", "slug": f"contracts-{uuid.uuid4()}"},
        )
        organization_id = organization_response.json()["id"]

        contract_response = client.post(
            f"/api/v1/organizations/{organization_id}/contracts",
            headers=owner_headers,
            json={"title": "Contrato inicial"},
        )
        contract_id = contract_response.json()["id"]

        outsider_patch = client.patch(
            f"/api/v1/organizations/{organization_id}/contracts/{contract_id}",
            headers=outsider_headers,
            json={"title": "Alterado indevidamente"},
        )
        outsider_delete = client.delete(
            f"/api/v1/organizations/{organization_id}/contracts/{contract_id}",
            headers=outsider_headers,
        )

        owner_patch = client.patch(
            f"/api/v1/organizations/{organization_id}/contracts/{contract_id}",
            headers=owner_headers,
            json={"title": "Contrato atualizado"},
        )
        owner_delete = client.delete(
            f"/api/v1/organizations/{organization_id}/contracts/{contract_id}",
            headers=owner_headers,
        )
        owner_get_after_delete = client.get(
            f"/api/v1/organizations/{organization_id}/contracts/{contract_id}",
            headers=owner_headers,
        )
        owner_list_after_delete = client.get(
            f"/api/v1/organizations/{organization_id}/contracts",
            headers=owner_headers,
        )

    assert outsider_patch.status_code == 404
    assert outsider_delete.status_code == 404
    assert owner_patch.status_code == 200
    assert owner_patch.json()["title"] == "Contrato atualizado"
    assert owner_delete.status_code == 204
    assert owner_get_after_delete.status_code == 404
    assert owner_list_after_delete.status_code == 200
    assert owner_list_after_delete.json() == []
