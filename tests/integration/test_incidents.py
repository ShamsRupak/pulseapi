import pytest
from httpx import AsyncClient


class TestIncidentsCRUD:
    async def _create_project(self, client: AsyncClient, headers: dict, slug: str) -> str:
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "Incident Project", "slug": slug},
            headers=headers,
        )
        return resp.json()["id"]

    @pytest.mark.asyncio
    async def test_create_incident(self, client: AsyncClient, auth_headers):
        project_id = await self._create_project(client, auth_headers, "inc-create-proj")
        response = await client.post(
            "/api/v1/incidents",
            json={
                "title": "Server Down",
                "description": "Production DB is unreachable",
                "severity": "SEV1",
                "project_id": project_id,
                "timeline_notes": "10:00 - Alert fired",
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Server Down"
        assert data["severity"] == "SEV1"
        assert data["status"] == "open"

    @pytest.mark.asyncio
    async def test_list_incidents(self, client: AsyncClient, auth_headers):
        project_id = await self._create_project(client, auth_headers, "inc-list-proj")
        await client.post(
            "/api/v1/incidents",
            json={"title": "Inc 1", "severity": "SEV2", "project_id": project_id},
            headers=auth_headers,
        )
        await client.post(
            "/api/v1/incidents",
            json={"title": "Inc 2", "severity": "SEV3", "project_id": project_id},
            headers=auth_headers,
        )

        response = await client.get("/api/v1/incidents", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["total"] >= 2

    @pytest.mark.asyncio
    async def test_filter_incidents_by_severity(self, client: AsyncClient, auth_headers):
        project_id = await self._create_project(client, auth_headers, "inc-sev-proj")
        await client.post(
            "/api/v1/incidents",
            json={"title": "Critical", "severity": "SEV1", "project_id": project_id},
            headers=auth_headers,
        )

        response = await client.get("/api/v1/incidents?severity=SEV1", headers=auth_headers)
        assert response.status_code == 200
        items = response.json()["items"]
        assert all(i["severity"] == "SEV1" for i in items)

    @pytest.mark.asyncio
    async def test_update_incident_status(self, client: AsyncClient, auth_headers):
        project_id = await self._create_project(client, auth_headers, "inc-update-proj")
        create_resp = await client.post(
            "/api/v1/incidents",
            json={"title": "Update Inc", "severity": "SEV2", "project_id": project_id},
            headers=auth_headers,
        )
        inc_id = create_resp.json()["id"]

        response = await client.patch(
            f"/api/v1/incidents/{inc_id}",
            json={"status": "mitigated", "timeline_notes": "10:30 - Mitigation applied"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["status"] == "mitigated"

    @pytest.mark.asyncio
    async def test_delete_incident(self, client: AsyncClient, auth_headers):
        project_id = await self._create_project(client, auth_headers, "inc-del-proj")
        create_resp = await client.post(
            "/api/v1/incidents",
            json={"title": "Del Inc", "severity": "SEV4", "project_id": project_id},
            headers=auth_headers,
        )
        inc_id = create_resp.json()["id"]

        response = await client.delete(f"/api/v1/incidents/{inc_id}", headers=auth_headers)
        assert response.status_code == 200

        get_resp = await client.get(f"/api/v1/incidents/{inc_id}", headers=auth_headers)
        assert get_resp.status_code == 404

    @pytest.mark.asyncio
    async def test_add_comment_to_incident(self, client: AsyncClient, auth_headers):
        project_id = await self._create_project(client, auth_headers, "inc-comment-proj")
        create_resp = await client.post(
            "/api/v1/incidents",
            json={"title": "Comment Inc", "severity": "SEV3", "project_id": project_id},
            headers=auth_headers,
        )
        inc_id = create_resp.json()["id"]

        response = await client.post(
            f"/api/v1/incidents/{inc_id}/comments",
            json={"body": "Investigating root cause"},
            headers=auth_headers,
        )
        assert response.status_code == 201
        assert response.json()["body"] == "Investigating root cause"
