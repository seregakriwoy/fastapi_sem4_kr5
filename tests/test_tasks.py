import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'fastapi_sem4_kr5'))

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.storage import get_storage


@pytest.fixture
def client():
    storage = get_storage()
    storage.clear()
    return TestClient(app)


@pytest.fixture
def auth_headers():
    return {"X-User-Id": "10"}


def test_create_task_success(client, auth_headers):
    response = client.post(
        "/tasks",
        json={
            "title": "Test Task",
            "description": "Test Description",
            "status": "todo",
            "priority": 3
        },
        headers=auth_headers
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Task"
    assert data["owner_id"] == 10
    assert "id" in data


def test_create_task_invalid_title(client, auth_headers):
    response = client.post(
        "/tasks",
        json={
            "title": "ab",
            "description": "Test",
            "status": "todo",
            "priority": 3
        },
        headers=auth_headers
    )

    assert response.status_code == 422


def test_create_task_no_auth_header(client):
    response = client.post(
        "/tasks",
        json={
            "title": "Test Task",
            "description": "Test",
            "status": "todo",
            "priority": 3
        }
    )

    assert response.status_code == 401


def test_user_sees_only_own_tasks(client, auth_headers):
    # Создаем задачу для пользователя 10
    client.post("/tasks", json={"title": "Task 1", "priority": 3}, headers=auth_headers)

    # Создаем задачу для пользователя 20
    response = client.post(
        "/tasks",
        json={"title": "Task 2", "priority": 3},
        headers={"X-User-Id": "20"}
    )
    assert response.status_code == 201

    # Проверяем, что пользователь 10 видит только свои задачи
    response = client.get("/tasks", headers=auth_headers)
    tasks = response.json()
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Task 1"


def test_filter_tasks_by_status_and_priority(client, auth_headers):
    client.post("/tasks", json={"title": "Task 1", "status": "todo", "priority": 3}, headers=auth_headers)
    client.post("/tasks", json={"title": "Task 2", "status": "in_progress", "priority": 4}, headers=auth_headers)
    client.post("/tasks", json={"title": "Task 3", "status": "todo", "priority": 2}, headers=auth_headers)

    response = client.get("/tasks?status=todo&min_priority=3", headers=auth_headers)
    tasks = response.json()
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Task 1"


def test_update_task_status(client, auth_headers):
    create_response = client.post(
        "/tasks",
        json={"title": "Test Task", "status": "todo", "priority": 3},
        headers=auth_headers
    )
    task_id = create_response.json()["id"]

    response = client.patch(
        f"/tasks/{task_id}/status",
        json={"status": "done"},
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "done"


def test_access_foreign_task_returns_404(client, auth_headers):
    # Создаем задачу для пользователя 20
    response = client.post(
        "/tasks",
        json={"title": "Foreign Task", "priority": 3},
        headers={"X-User-Id": "20"}
    )
    task_id = response.json()["id"]

    # Пользователь 10 пытается получить доступ
    response = client.get(f"/tasks/{task_id}", headers=auth_headers)
    assert response.status_code == 404


def test_delete_task_success(client, auth_headers):
    create_response = client.post(
        "/tasks",
        json={"title": "Task to Delete", "priority": 3},
        headers=auth_headers
    )
    task_id = create_response.json()["id"]

    response = client.delete(f"/tasks/{task_id}", headers=auth_headers)
    assert response.status_code == 204

    # Проверяем, что задача удалена
    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)
    assert get_response.status_code == 404


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}