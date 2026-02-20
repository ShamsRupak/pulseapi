import pytest
from httpx import AsyncClient


class TestProjectsCRUD:
    @pytest.mark.asyncio
    async def test_create_project(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/projects",
            json={"name": "Test Project", "slug": "test-project", "description": "A test project"},
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Project"
        assert data["slug"] == "test-project"

    @pytest.mark.asyncio
    async def test_create_project_duplicate_slug(self, client: AsyncClient, auth_headers):
        await client.post(
            "/api/v1/projects",
            json={"name": "First", "slug": "dupe-slug"},
            headers=auth_headers,
        )
        response = await client.post(
            "/api/v1/projects",
            json={"name": "Second", "slug": "dupe-slug"},
            headers=auth_headers,
        )
        assert response.status_code == 409

    @pytest.mark.asyncio
    async def test_list_projects(self, client: AsyncClient, auth_headers):
        # Create projects
        await client.post(
            "/api/v1/projects",
            json={"name": "Project A", "slug": "project-a"},
            headers=auth_headers,
        )
        await client.post(
            "/api/v1/projects",
            json={"name": "Project B", "slug": "project-b"},
            headers=auth_headers,
        )

        response = await client.get("/api/v1/projects", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 2
        assert len(data["items"]) >= 2
        assert "page" in data
        assert "total_pages" in data

    @pytest.mark.asyncio
    async def test_get_project(self, client: AsyncClient, auth_headers):
        create_resp = await client.post(
            "/api/v1/projects",
            json={"name": "Get Me", "slug": "get-me"},
            headers=auth_headers,
        )
        project_id = create_resp.json()["id"]

        response = await client.get(f"/api/v1/projects/{project_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["name"] == "Get Me"

    @pytest.mark.asyncio
    async def test_update_project(self, client: AsyncClient, auth_headers):
        create_resp = await client.post(
            "/api/v1/projects",
            json={"name": "Old Name", "slug": "update-me"},
            headers=auth_headers,
        )
        project_id = create_resp.json()["id"]

        response = await client.patch(
            f"/api/v1/projects/{project_id}",
            json={"name": "New Name"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["name"] == "New Name"

    @pytest.mark.asyncio
    async def test_delete_project(self, client: AsyncClient, auth_headers):
        create_resp = await client.post(
            "/api/v1/projects",
            json={"name": "Delete Me", "slug": "delete-me"},
            headers=auth_headers,
        )
        project_id = create_resp.json()["id"]

        response = await client.delete(f"/api/v1/projects/{project_id}", headers=auth_headers)
        assert response.status_code == 200

        # Should be 404 after soft delete
        get_resp = await client.get(f"/api/v1/projects/{project_id}", headers=auth_headers)
        assert get_resp.status_code == 404

    @pytest.mark.asyncio
    async def test_list_projects_pagination(self, client: AsyncClient, auth_headers):
        for i in range(5):
            await client.post(
                "/api/v1/projects",
                json={"name": f"Page Project {i}", "slug": f"page-project-{i}"},
                headers=auth_headers,
            )

        response = await client.get("/api/v1/projects?page=1&page_size=2", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["page"] == 1
        assert data["total"] >= 5

    @pytest.mark.asyncio
    async def test_create_project_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/projects",
            json={"name": "No Auth", "slug": "no-auth"},
        )
        assert response.status_code in (401, 403)
