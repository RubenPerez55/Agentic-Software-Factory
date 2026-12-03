import pytest
from fastapi.testclient import TestClient

from campusflow.api import app
from campusflow.repository import SQLiteCampusFlowRepository
from campusflow.service import CampusFlowService

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_service(monkeypatch):
    test_repo = SQLiteCampusFlowRepository()
    test_service = CampusFlowService(test_repo)
    monkeypatch.setattr("campusflow.api.service", test_service)
    return test_service


def test_api_update_event_as_owner(clean_service):
    event = clean_service.create_event("AI Meetup", 2, "prof-1")
    response = client.patch(
        f"/events/{event.id}",
        json={"title": "Updated via API", "capacity": 5},
        headers={"X-Actor-Id": "prof-1", "X-Actor-Role": "USER"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated via API"
    assert data["capacity"] == 5


def test_api_update_event_as_admin(clean_service):
    event = clean_service.create_event("AI Meetup", 2, "prof-1")
    response = client.patch(
        f"/events/{event.id}",
        json={"title": "Admin Update", "capacity": 10},
        headers={"X-Actor-Id": "admin-guy", "X-Actor-Role": "ADMIN"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Admin Update"
    assert data["capacity"] == 10


def test_api_update_event_unauthorized(clean_service):
    event = clean_service.create_event("AI Meetup", 2, "prof-1")
    response = client.patch(
        f"/events/{event.id}",
        json={"title": "Hacker Update", "capacity": 10},
        headers={"X-Actor-Id": "student-1", "X-Actor-Role": "USER"},
    )
    assert response.status_code == 403


def test_api_update_event_not_found(clean_service):
    response = client.patch(
        "/events/999",
        json={"title": "Ghost Event", "capacity": 10},
        headers={"X-Actor-Id": "prof-1", "X-Actor-Role": "USER"},
    )
    assert response.status_code == 404


def test_api_update_event_invalid_capacity(clean_service):
    event = clean_service.create_event("AI Meetup", 2, "prof-1")
    response = client.patch(
        f"/events/{event.id}",
        json={"title": "Bad Capacity", "capacity": 0},
        headers={"X-Actor-Id": "prof-1", "X-Actor-Role": "USER"},
    )
    assert response.status_code == 422
