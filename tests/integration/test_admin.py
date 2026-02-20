import pytest
from httpx import AsyncClient


class TestAdminEndpoints:
    @pytest.mark.asyncio
    async def test_list_users_as_admin(self, client: AsyncClient, admin_headers):
        response = await client.get("/api/v1/admin/users", headers=admin_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data

    @pytest.mark.asyncio
    async def test_list_users_as_regular_user(self, client: AsyncClient, auth_headers):
        response = await client.get("/api/v1/admin/users", headers=auth_headers)
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_deactivate_user(self, client: AsyncClient, admin_headers, test_user):
        response = await client.post(
            f"/api/v1/admin/users/{test_user.id}/deactivate", headers=admin_headers
        )
        assert response.status_code == 200
        assert "deactivated" in response.json()["message"].lower()

    @pytest.mark.asyncio
    async def test_list_audit_logs(self, client: AsyncClient, admin_headers):
        # Create some activity first
        await client.post(
            "/api/v1/projects",
            json={"name": "Audit Project", "slug": "audit-proj"},
            headers=admin_headers,
        )

        response = await client.get("/api/v1/admin/audit-logs", headers=admin_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert data["total"] >= 0

    @pytest.mark.asyncio
    async def test_audit_logs_filter_by_entity(self, client: AsyncClient, admin_headers):
        response = await client.get(
            "/api/v1/admin/audit-logs?entity_type=project", headers=admin_headers
        )
        assert response.status_code == 200
