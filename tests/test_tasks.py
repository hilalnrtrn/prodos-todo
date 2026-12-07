"""Görev uçlarının (/tasks) testleri."""

import pytest


def _create(client, title: str) -> dict:
    response = client.post("/tasks", json={"title": title})
    assert response.status_code == 201
    return response.json()


def test_create_task_returns_201_and_fields(client):
    response = client.post("/tasks", json={"title": "Süt al"})

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "title", "done", "priority", "created_at"}
    assert isinstance(body["id"], int)
    assert body["title"] == "Süt al"
    assert body["done"] is False
    assert body["created_at"]


def test_create_task_strips_whitespace(client):
    body = _create(client, "   Ekmek al   ")
    assert body["title"] == "Ekmek al"


def test_list_tasks_empty(client):
    response = client.get("/tasks")
    assert response.status_code == 200
    assert response.json() == []


def test_list_tasks_newest_first(client):
    first = _create(client, "birinci")
    second = _create(client, "ikinci")
    third = _create(client, "üçüncü")

    response = client.get("/tasks")

    assert response.status_code == 200
    ids = [task["id"] for task in response.json()]
    assert ids == [third["id"], second["id"], first["id"]]


def test_complete_task_sets_done(client):
    task = _create(client, "Bitirilecek iş")

    response = client.patch(f"/tasks/{task['id']}/complete")

    assert response.status_code == 200
    assert response.json()["done"] is True
    listed = client.get("/tasks").json()
    assert listed[0]["done"] is True


def test_delete_task_returns_204_and_removes_it(client):
    task = _create(client, "Silinecek iş")

    response = client.delete(f"/tasks/{task['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/tasks").json() == []


@pytest.mark.parametrize("title", ["", "   ", "\t\n"])
def test_create_task_rejects_empty_title(client, title):
    response = client.post("/tasks", json={"title": title})
    assert response.status_code == 422
    assert client.get("/tasks").json() == []


def test_create_task_rejects_missing_title(client):
    response = client.post("/tasks", json={})
    assert response.status_code == 422


def test_create_task_accepts_200_chars(client):
    body = _create(client, "a" * 200)
    assert len(body["title"]) == 200


def test_create_task_rejects_title_over_200_chars(client):
    response = client.post("/tasks", json={"title": "a" * 201})
    assert response.status_code == 422
    assert client.get("/tasks").json() == []


def test_complete_unknown_task_returns_404(client):
    response = client.patch("/tasks/999999/complete")
    assert response.status_code == 404
    assert response.json() == {"detail": "Görev bulunamadı"}


def test_delete_unknown_task_returns_404(client):
    response = client.delete("/tasks/999999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Görev bulunamadı"}


def test_create_task_without_priority_defaults_to_medium(client):
    """Alanı hiç göndermeyen eski istemci de çalışır."""
    body = _create(client, "Eski istemci")
    assert body["priority"] == "medium"
    assert client.get("/tasks").json()[0]["priority"] == "medium"


@pytest.mark.parametrize("priority", ["low", "medium", "high"])
def test_create_task_accepts_each_priority(client, priority):
    response = client.post("/tasks", json={"title": "Öncelikli iş", "priority": priority})

    assert response.status_code == 201
    assert response.json()["priority"] == priority
    assert client.get("/tasks").json()[0]["priority"] == priority


@pytest.mark.parametrize("priority", ["urgent", "", None, "High", "orta", 1])
def test_create_task_rejects_invalid_priority(client, priority):
    response = client.post("/tasks", json={"title": "Geçersiz", "priority": priority})
    assert response.status_code == 422
    assert client.get("/tasks").json() == []


def test_complete_task_keeps_priority(client):
    task = client.post("/tasks", json={"title": "Acil", "priority": "high"}).json()

    response = client.patch(f"/tasks/{task['id']}/complete")

    assert response.json()["priority"] == "high"


def test_delete_twice_returns_404_second_time(client):
    task = _create(client, "Bir kez silinir")
    assert client.delete(f"/tasks/{task['id']}").status_code == 204
    assert client.delete(f"/tasks/{task['id']}").status_code == 404
