from copy import deepcopy
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

import src.app as app_module


TEST_ACTIVITY = "Test Club"
TEST_ACTIVITY_PATH = quote(TEST_ACTIVITY, safe="")
TEST_EMAIL = "student@example.com"
EXISTING_EMAIL = "existing@example.com"
TEST_ACTIVITIES = {
    TEST_ACTIVITY: {
        "description": "A test activity",
        "schedule": "Mondays",
        "max_participants": 3,
        "participants": [EXISTING_EMAIL],
    }
}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(app_module, "activities", deepcopy(TEST_ACTIVITIES))
    with TestClient(app_module.app) as test_client:
        yield test_client


def test_get_activities_returns_activity_data(client: TestClient):
    # Arrange
    expected_activities = deepcopy(TEST_ACTIVITIES)

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json() == expected_activities


def test_signup_adds_participant(client: TestClient):
    # Arrange
    signup_url = f"/activities/{TEST_ACTIVITY_PATH}/signup"

    # Act
    response = client.post(signup_url, params={"email": TEST_EMAIL})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {TEST_EMAIL} for {TEST_ACTIVITY}"}
    activities_response = client.get("/activities")
    assert TEST_EMAIL in activities_response.json()[TEST_ACTIVITY]["participants"]


def test_signup_rejects_duplicate_participant(client: TestClient):
    # Arrange
    signup_url = f"/activities/{TEST_ACTIVITY_PATH}/signup"

    # Act
    response = client.post(signup_url, params={"email": EXISTING_EMAIL})

    # Assert
    assert response.status_code == 400
    assert response.json() == {"detail": "Student already signed up for this activity"}
    activities_response = client.get("/activities")
    assert activities_response.json()[TEST_ACTIVITY]["participants"] == [EXISTING_EMAIL]


def test_signup_rejects_unknown_activity(client: TestClient):
    # Arrange
    signup_url = "/activities/Unknown%20Club/signup"

    # Act
    response = client.post(signup_url, params={"email": TEST_EMAIL})

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}


def test_unregister_removes_participant(client: TestClient):
    # Arrange
    unregister_url = f"/activities/{TEST_ACTIVITY_PATH}/participants"

    # Act
    response = client.delete(unregister_url, params={"email": EXISTING_EMAIL})

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {EXISTING_EMAIL} from {TEST_ACTIVITY}"
    }
    activities_response = client.get("/activities")
    assert activities_response.json()[TEST_ACTIVITY]["participants"] == []


def test_unregister_rejects_missing_participant(client: TestClient):
    # Arrange
    unregister_url = f"/activities/{TEST_ACTIVITY_PATH}/participants"

    # Act
    response = client.delete(unregister_url, params={"email": TEST_EMAIL})

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Student is not signed up for this activity"}


def test_unregister_rejects_unknown_activity(client: TestClient):
    # Arrange
    unregister_url = "/activities/Unknown%20Club/participants"

    # Act
    response = client.delete(unregister_url, params={"email": TEST_EMAIL})

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}
