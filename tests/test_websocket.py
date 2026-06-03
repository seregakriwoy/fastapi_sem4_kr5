import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.websocket.room_manager import manager


@pytest.fixture
def client():
    manager._rooms.clear()
    return TestClient(app)


def test_websocket_connect_valid_username(client):
    with client.websocket_connect("/ws/rooms/test?username=alice") as websocket:
        data = websocket.receive_json()
        assert data["type"] == "system"
        assert "alice joined" in data["message"]


def test_websocket_reject_empty_username(client):
    with client.websocket_connect("/ws/rooms/test?username=") as websocket:
        pytest.fail("Should not connect")


def test_websocket_send_and_receive_message(client):
    with client.websocket_connect("/ws/rooms/test?username=alice") as websocket:
        # Пропускаем системное сообщение
        websocket.receive_json()

        # Отправляем сообщение
        websocket.send_json({"type": "message", "text": "Hello, world!"})

        # Получаем ответ
        response = websocket.receive_json()
        assert response["type"] == "message"
        assert response["room_id"] == "test"
        assert response["username"] == "alice"
        assert response["text"] == "Hello, world!"


def test_two_clients_same_room(client):
    with client.websocket_connect("/ws/rooms/test?username=alice") as ws1, \
            client.websocket_connect("/ws/rooms/test?username=bob") as ws2:
        # Пропускаем системные сообщения
        ws1.receive_json()
        ws2.receive_json()

        # Отправляем сообщение от alice
        ws1.send_json({"type": "message", "text": "Hello from Alice"})

        # Оба клиента должны получить сообщение
        response1 = ws1.receive_json()
        response2 = ws2.receive_json()

        assert response1["text"] == "Hello from Alice"
        assert response2["text"] == "Hello from Alice"


def test_different_rooms_no_cross_talk(client):
    with client.websocket_connect("/ws/rooms/room1?username=alice") as ws1, \
            client.websocket_connect("/ws/rooms/room2?username=bob") as ws2:
        ws1.receive_json()
        ws2.receive_json()

        ws1.send_json({"type": "message", "text": "Message in room1"})

        response1 = ws1.receive_json()

        # Проверяем, что ws2 не получает сообщение из room1
        with pytest.raises(Exception):
            ws2.receive_json(timeout=1)


def test_long_message_error(client):
    with client.websocket_connect("/ws/rooms/test?username=alice") as websocket:
        websocket.receive_json()

        long_text = "x" * 301
        websocket.send_json({"type": "message", "text": long_text})

        response = websocket.receive_json()
        assert response["type"] == "error"
        assert "too long" in response["detail"].lower()


def test_user_removed_after_disconnect(client):
    with client.websocket_connect("/ws/rooms/test?username=alice") as websocket:
        websocket.receive_json()

        response = client.get("/rooms/test/users")
        assert response.json()["users"] == ["alice"]

    # После закрытия соединения
    response = client.get("/rooms/test/users")
    assert response.json()["users"] == []