from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client():
    original_activities = deepcopy(activities)
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        activities.clear()
        activities.update(original_activities)


def test_get_activities_returns_available_activities(client):
    # Arrange
    expected_activity = "Chess Club"

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert expected_activity in response.json()


def test_signup_adds_participant(client):
    # Arrange
    activity_name = "Basketball Club"
    email = "signup-test@mergington.edu"

    # Act
    signup_response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )
    activities_response = client.get("/activities")

    # Assert
    assert signup_response.status_code == 200
    assert signup_response.json()["message"] == (
        f"Signed up {email} for {activity_name}"
    )
    assert email in activities_response.json()[activity_name]["participants"]


def test_signup_returns_not_found_for_unknown_activity(client):
    # Arrange
    activity_name = "Unknown Club"
    email = "unknown-activity-test@mergington.edu"

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_rejects_duplicate_participant(client):
    # Arrange
    activity_name = "Basketball Club"
    email = "duplicate-signup-test@mergington.edu"

    # Act
    first_response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )
    duplicate_response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert first_response.status_code == 200
    assert duplicate_response.status_code == 400
    assert duplicate_response.json()["detail"] == (
        "Student already signed up for this activity"
    )


def test_signup_rejects_overlapping_schedules(client):
    # Arrange
    email = "schedule-conflict-test@mergington.edu"

    # Act
    first_response = client.post(
        "/activities/Programming Class/signup",
        params={"email": email},
    )
    conflicting_response = client.post(
        "/activities/Basketball Club/signup",
        params={"email": email},
    )
    activities_response = client.get("/activities")

    # Assert
    assert first_response.status_code == 200
    assert conflicting_response.status_code == 400
    assert "conflicts" in conflicting_response.json()["detail"]
    assert email not in activities_response.json()["Basketball Club"]["participants"]


def test_signup_allows_same_day_without_overlapping_times(client):
    # Arrange
    email = "non-overlapping-time-test@mergington.edu"

    # Act
    first_response = client.post(
        "/activities/Gym Class/signup",
        params={"email": email},
    )
    second_response = client.post(
        "/activities/Chess Club/signup",
        params={"email": email},
    )

    # Assert
    assert first_response.status_code == 200
    assert second_response.status_code == 200


def test_signup_allows_activities_on_different_days(client):
    # Arrange
    email = "different-days-test@mergington.edu"

    # Act
    first_response = client.post(
        "/activities/Basketball Club/signup",
        params={"email": email},
    )
    second_response = client.post(
        "/activities/Chess Club/signup",
        params={"email": email},
    )

    # Assert
    assert first_response.status_code == 200
    assert second_response.status_code == 200


def test_unregister_removes_participant(client):
    # Arrange
    activity_name = "Basketball Club"
    email = "unregister-test@mergington.edu"
    client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Act
    unregister_response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )
    activities_response = client.get("/activities")

    # Assert
    assert unregister_response.status_code == 200
    assert unregister_response.json()["message"] == (
        f"Unregistered {email} from {activity_name}"
    )
    assert email not in activities_response.json()[activity_name]["participants"]


def test_unregister_returns_not_found_for_unknown_activity(client):
    # Arrange
    email = "unknown-delete-test@mergington.edu"

    # Act
    response = client.delete(
        "/activities/Unknown Club/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_returns_not_found_for_unregistered_participant(client):
    # Arrange
    activity_name = "Basketball Club"
    email = "unregistered-test@mergington.edu"

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Student is not signed up for this activity"
    )
