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
def user_headers():
    return {"X-User-Id": "10", "X-User-Role": "user"}


@pytest.fixture
def admin_headers():
    return {"X-User-Id": "1", "X-User-Role": "admin"}


def test_users_me_returns_current_user(client, user_headers):
    response = client.get("/users/me", headers=user_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 10
    assert data["role"] == "user"


def test_no_auth_header_returns_401(client):
    response = client.get("/users/me")
    assert response.status_code == 401


def test_regular_user_cannot_access_admin_stats(client, user_headers):
    response = client.get("/admin/stats", headers=user_headers)
    assert response.status_code == 403


def test_admin_can_access_stats(client, admin_headers, user_headers):
    # Создаем несколько задач
    client.post("/tasks", json={"title": "Task 1", "status": "todo", "priority": 3}, headers=user_headers)
    client.post("/tasks", json={"title": "Task 2", "status": "in_progress", "priority": 4}, headers=user_headers)
    client.post("/tasks", json={"title": "Task 3", "status": "todo", "priority": 2}, headers=user_headers)

    response = client.get("/admin/stats", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_tasks"] == 3
    assert data["by_status"]["todo"] == 2
    assert data["by_status"]["in_progress"] == 1


def test_regular_user_cannot_delete_foreign_task(client, user_headers):
    # Создаем задачу от другого пользователя
    response = client.post(
        "/tasks",
        json={"title": "Foreign Task", "priority": 3},
        headers={"X-User-Id": "20", "X-User-Role": "user"}
    )
    task_id = response.json()["id"]

    # Пользователь 10 пытается удалить
    response = client.delete(f"/tasks/{task_id}", headers=user_headers)
    assert response.status_code == 404


def test_admin_can_delete_foreign_task(client, admin_headers):
    # Создаем задачу от обычного пользователя
    response = client.post(
        "/tasks",
        json={"title": "Foreign Task", "priority": 3},
        headers={"X-User-Id": "20", "X-User-Role": "user"}
    )
    task_id = response.json()["id"]

    # Администратор удаляет
    response = client.delete(f"/admin/tasks/{task_id}", headers=admin_headers)
    assert response.status_code == 204

    # Проверяем, что задача удалена
    get_response = client.get(f"/tasks/{task_id}", headers=admin_headers)
    assert get_response.status_code == 404