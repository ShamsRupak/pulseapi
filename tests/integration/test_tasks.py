import pytest
from httpx import AsyncClient


class TestTasksCRUD:
    async def _create_project(
        self, client: AsyncClient, headers: dict, slug: str = "task-proj"
    ) -> str:
        resp = await client.post(
            "/api/v1/projects",
            json={"name": "Task Project", "slug": slug},
            headers=headers,
        )
        return resp.json()["id"]

    @pytest.mark.asyncio
    async def test_create_task(self, client: AsyncClient, auth_headers):
        project_id = await self._create_project(client, auth_headers, "create-task-proj")
        response = await client.post(
            "/api/v1/tasks",
            json={
                "title": "My Task",
                "description": "Do something",
                "project_id": project_id,
                "priority": "high",
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "My Task"
        assert data["status"] == "todo"
        assert data["priority"] == "high"

    @pytest.mark.asyncio
    async def test_list_tasks(self, client: AsyncClient, auth_headers):
        project_id = await self._create_project(client, auth_headers, "list-task-proj")
        await client.post(
            "/api/v1/tasks",
            json={"title": "Task 1", "project_id": project_id},
            headers=auth_headers,
        )
        await client.post(
            "/api/v1/tasks",
            json={"title": "Task 2", "project_id": project_id},
            headers=auth_headers,
        )

        response = await client.get("/api/v1/tasks", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["total"] >= 2

    @pytest.mark.asyncio
    async def test_filter_tasks_by_status(self, client: AsyncClient, auth_headers):
        project_id = await self._create_project(client, auth_headers, "filter-task-proj")
        create_resp = await client.post(
            "/api/v1/tasks",
            json={"title": "Status Task", "project_id": project_id},
            headers=auth_headers,
        )
        task_id = create_resp.json()["id"]

        # Update status
        await client.patch(
            f"/api/v1/tasks/{task_id}",
            json={"status": "in_progress"},
            headers=auth_headers,
        )

        # Filter by status
        response = await client.get("/api/v1/tasks?status=in_progress", headers=auth_headers)
        assert response.status_code == 200
        items = response.json()["items"]
        assert all(t["status"] == "in_progress" for t in items)

    @pytest.mark.asyncio
    async def test_update_task(self, client: AsyncClient, auth_headers):
        project_id = await self._create_project(client, auth_headers, "update-task-proj")
        create_resp = await client.post(
            "/api/v1/tasks",
            json={"title": "Old Title", "project_id": project_id},
            headers=auth_headers,
        )
        task_id = create_resp.json()["id"]

        response = await client.patch(
            f"/api/v1/tasks/{task_id}",
            json={"title": "New Title", "status": "done"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["title"] == "New Title"
        assert response.json()["status"] == "done"

    @pytest.mark.asyncio
    async def test_delete_task(self, client: AsyncClient, auth_headers):
        project_id = await self._create_project(client, auth_headers, "del-task-proj")
        create_resp = await client.post(
            "/api/v1/tasks",
            json={"title": "Delete Me", "project_id": project_id},
            headers=auth_headers,
        )
        task_id = create_resp.json()["id"]

        response = await client.delete(f"/api/v1/tasks/{task_id}", headers=auth_headers)
        assert response.status_code == 200

        get_resp = await client.get(f"/api/v1/tasks/{task_id}", headers=auth_headers)
        assert get_resp.status_code == 404

    @pytest.mark.asyncio
    async def test_add_comment_to_task(self, client: AsyncClient, auth_headers):
        project_id = await self._create_project(client, auth_headers, "comment-task-proj")
        create_resp = await client.post(
            "/api/v1/tasks",
            json={"title": "Comment Task", "project_id": project_id},
            headers=auth_headers,
        )
        task_id = create_resp.json()["id"]

        response = await client.post(
            f"/api/v1/tasks/{task_id}/comments",
            json={"body": "This is a comment"},
            headers=auth_headers,
        )
        assert response.status_code == 201
        assert response.json()["body"] == "This is a comment"

    @pytest.mark.asyncio
    async def test_list_task_comments(self, client: AsyncClient, auth_headers):
        project_id = await self._create_project(client, auth_headers, "list-comment-proj")
        create_resp = await client.post(
            "/api/v1/tasks",
            json={"title": "Comments Task", "project_id": project_id},
            headers=auth_headers,
        )
        task_id = create_resp.json()["id"]

        await client.post(
            f"/api/v1/tasks/{task_id}/comments",
            json={"body": "Comment 1"},
            headers=auth_headers,
        )
        await client.post(
            f"/api/v1/tasks/{task_id}/comments",
            json={"body": "Comment 2"},
            headers=auth_headers,
        )

        response = await client.get(f"/api/v1/tasks/{task_id}/comments", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["total"] == 2
