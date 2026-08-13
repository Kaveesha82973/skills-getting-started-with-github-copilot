"""
Test suite for Mergington High School Activities API endpoints.

Tests follow the AAA (Arrange-Act-Assert) pattern:
- Arrange: Setup test data and state
- Act: Call the API endpoint
- Assert: Verify response and state changes

All tests use fixtures to reset activities state between tests for isolation.
"""

import pytest
from copy import deepcopy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from app import activities


# ============================================================================
# Tests for GET /activities
# ============================================================================

class TestGetActivities:
    """Test suite for GET /activities endpoint"""

    def test_get_activities_returns_all_activities(self, test_app, reset_activities):
        """
        Test: GET /activities returns all activities
        
        Arrange: TestClient ready with 9 activities in memory
        Act: GET /activities
        Assert: status 200, response contains all 9 activity names
        """
        # Arrange: fixture provides test_app and reset_activities

        # Act
        response = test_app.get("/activities")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 9
        assert "Chess Club" in data
        assert "Programming Class" in data
        assert "Gym Class" in data
        assert "Basketball Team" in data
        assert "Tennis Club" in data
        assert "Art Studio" in data
        assert "Drama Club" in data
        assert "Debate Team" in data
        assert "Science Club" in data

    def test_get_activities_response_structure(self, test_app, reset_activities):
        """
        Test: GET /activities returns correct data structure
        
        Arrange: TestClient ready
        Act: GET /activities
        Assert: Each activity has description, schedule, max_participants, participants fields
        """
        # Arrange: fixture provides test_app and reset_activities

        # Act
        response = test_app.get("/activities")

        # Assert
        assert response.status_code == 200
        data = response.json()
        
        for activity_name, activity_data in data.items():
            assert isinstance(activity_data, dict)
            assert "description" in activity_data
            assert "schedule" in activity_data
            assert "max_participants" in activity_data
            assert "participants" in activity_data
            assert isinstance(activity_data["participants"], list)

    def test_get_activities_includes_participants(self, test_app, reset_activities):
        """
        Test: GET /activities includes participants for each activity
        
        Arrange: TestClient ready
        Act: GET /activities
        Assert: Chess Club has michael@mergington.edu and daniel@mergington.edu
        """
        # Arrange: fixture provides test_app and reset_activities

        # Act
        response = test_app.get("/activities")

        # Assert
        assert response.status_code == 200
        data = response.json()
        chess_club = data["Chess Club"]
        assert "michael@mergington.edu" in chess_club["participants"]
        assert "daniel@mergington.edu" in chess_club["participants"]
        assert len(chess_club["participants"]) == 2


# ============================================================================
# Tests for POST /activities/{activity_name}/signup
# ============================================================================

class TestSignupForActivity:
    """Test suite for POST /activities/{activity_name}/signup endpoint"""

    def test_signup_success(self, test_app, reset_activities):
        """
        Test: Successfully sign up a new student
        
        Arrange: TestClient ready, initial participant count known
        Act: POST /activities/Chess Club/signup?email=newstudent@mergington.edu
        Assert: status 200, success message returned, participants increased
        """
        # Arrange
        initial_response = test_app.get("/activities")
        initial_participants = len(initial_response.json()["Chess Club"]["participants"])

        # Act
        response = test_app.post(
            "/activities/Chess Club/signup?email=newstudent@mergington.edu"
        )

        # Assert
        assert response.status_code == 200
        assert "Signed up" in response.json()["message"]
        
        # Verify participant was added
        verify_response = test_app.get("/activities")
        updated_participants = len(verify_response.json()["Chess Club"]["participants"])
        assert updated_participants == initial_participants + 1
        assert "newstudent@mergington.edu" in verify_response.json()["Chess Club"]["participants"]

    def test_signup_duplicate_email_returns_400(self, test_app, reset_activities):
        """
        Test: Prevent duplicate signups for same email/activity
        
        Arrange: TestClient ready, michael@mergington.edu already in Chess Club
        Act: POST signup with michael@mergington.edu for Chess Club
        Assert: status 400, detail message about duplicate
        """
        # Arrange: michael@mergington.edu is already in Chess Club

        # Act
        response = test_app.post(
            "/activities/Chess Club/signup?email=michael@mergington.edu"
        )

        # Assert
        assert response.status_code == 400
        assert "already signed up" in response.json()["detail"]

    def test_signup_nonexistent_activity_returns_404(self, test_app, reset_activities):
        """
        Test: Handle signup for activity that doesn't exist
        
        Arrange: TestClient ready
        Act: POST signup for "Nonexistent Activity"
        Assert: status 404, detail message about activity not found
        """
        # Arrange: fixture provides test_app and reset_activities

        # Act
        response = test_app.post(
            "/activities/Nonexistent Activity/signup?email=student@mergington.edu"
        )

        # Assert
        assert response.status_code == 404
        assert "Activity not found" in response.json()["detail"]

    def test_signup_updates_availability_count(self, test_app, reset_activities):
        """
        Test: Signup decreases available spots
        
        Arrange: TestClient ready, Tennis Club has 16 max, 1 participant initially
        Act: POST signup for Tennis Club
        Assert: Availability count decreased by 1
        """
        # Arrange
        initial_response = test_app.get("/activities")
        initial_spots = (
            initial_response.json()["Tennis Club"]["max_participants"]
            - len(initial_response.json()["Tennis Club"]["participants"])
        )

        # Act
        test_app.post("/activities/Tennis Club/signup?email=newstudent@mergington.edu")

        # Assert
        updated_response = test_app.get("/activities")
        updated_spots = (
            updated_response.json()["Tennis Club"]["max_participants"]
            - len(updated_response.json()["Tennis Club"]["participants"])
        )
        assert updated_spots == initial_spots - 1


# ============================================================================
# Tests for DELETE /activities/{activity_name}/participants/{email}
# ============================================================================

class TestRemoveParticipant:
    """Test suite for DELETE /activities/{activity_name}/participants/{email} endpoint"""

    def test_remove_participant_success(self, test_app, reset_activities):
        """
        Test: Successfully remove a participant
        
        Arrange: TestClient ready, michael@mergington.edu in Chess Club
        Act: DELETE /activities/Chess Club/participants/michael@mergington.edu
        Assert: status 200, success message, participant removed
        """
        # Arrange: michael@mergington.edu is already in Chess Club

        # Act
        response = test_app.delete(
            "/activities/Chess Club/participants/michael@mergington.edu"
        )

        # Assert
        assert response.status_code == 200
        assert "Removed" in response.json()["message"]
        
        # Verify participant was removed
        verify_response = test_app.get("/activities")
        assert "michael@mergington.edu" not in verify_response.json()["Chess Club"]["participants"]

    def test_remove_participant_updates_list(self, test_app, reset_activities):
        """
        Test: Removing participant decreases count
        
        Arrange: TestClient ready, get initial participant count
        Act: DELETE a participant from Drama Club
        Assert: Verify participant list length decreased
        """
        # Arrange
        initial_response = test_app.get("/activities")
        initial_count = len(initial_response.json()["Drama Club"]["participants"])
        email_to_remove = initial_response.json()["Drama Club"]["participants"][0]

        # Act
        response = test_app.delete(
            f"/activities/Drama Club/participants/{email_to_remove}"
        )

        # Assert
        assert response.status_code == 200
        
        verify_response = test_app.get("/activities")
        updated_count = len(verify_response.json()["Drama Club"]["participants"])
        assert updated_count == initial_count - 1

    def test_remove_nonexistent_activity_returns_404(self, test_app, reset_activities):
        """
        Test: Handle removal from activity that doesn't exist
        
        Arrange: TestClient ready
        Act: DELETE from "Nonexistent Activity"
        Assert: status 404, detail "Activity not found"
        """
        # Arrange: fixture provides test_app and reset_activities

        # Act
        response = test_app.delete(
            "/activities/Nonexistent Activity/participants/email@test.com"
        )

        # Assert
        assert response.status_code == 404
        assert "Activity not found" in response.json()["detail"]

    def test_remove_nonexistent_participant_returns_400(self, test_app, reset_activities):
        """
        Test: Handle removal of participant not in activity
        
        Arrange: TestClient ready, notinlist@test.com not in Chess Club
        Act: DELETE notinlist@test.com from Chess Club
        Assert: status 400, detail about not being signed up
        """
        # Arrange: fixture provides test_app and reset_activities

        # Act
        response = test_app.delete(
            "/activities/Chess Club/participants/notinlist@test.com"
        )

        # Assert
        assert response.status_code == 400
        assert "not signed up" in response.json()["detail"]


# ============================================================================
# Tests for GET / (root redirect)
# ============================================================================

class TestRootEndpoint:
    """Test suite for GET / endpoint"""

    def test_root_redirect_status_code(self, test_app, reset_activities):
        """
        Test: Root endpoint returns redirect status
        
        Arrange: TestClient ready
        Act: GET / with follow_redirects=False
        Assert: status 307 (Temporary Redirect)
        """
        # Arrange: fixture provides test_app and reset_activities

        # Act
        response = test_app.get("/", follow_redirects=False)

        # Assert
        assert response.status_code == 307

    def test_root_redirect_location(self, test_app, reset_activities):
        """
        Test: Root endpoint redirects to static files
        
        Arrange: TestClient ready
        Act: GET / with follow_redirects=False
        Assert: Location header contains /static/index.html
        """
        # Arrange: fixture provides test_app and reset_activities

        # Act
        response = test_app.get("/", follow_redirects=False)

        # Assert
        assert "location" in response.headers
        assert "/static/index.html" in response.headers["location"]

    def test_root_follows_redirect(self, test_app, reset_activities):
        """
        Test: Root endpoint redirect is followable
        
        Arrange: TestClient ready
        Act: GET / with follow_redirects=True
        Assert: status 200 (successful response after following redirect)
        """
        # Arrange: fixture provides test_app and reset_activities

        # Act
        response = test_app.get("/", follow_redirects=True)

        # Assert
        assert response.status_code == 200


# ============================================================================
# Integration Tests
# ============================================================================

class TestIntegrationScenarios:
    """Integration tests that chain multiple operations"""

    def test_signup_then_remove_participant(self, test_app, reset_activities):
        """
        Test: Sign up a student then remove them
        
        Arrange: TestClient ready
        Act: 1) POST signup, 2) Verify in list, 3) DELETE removal
        Assert: All operations succeed, participant added then removed
        """
        # Arrange
        email = "integration@test.com"
        activity = "Art Studio"

        # Act - Signup
        signup_response = test_app.post(
            f"/activities/{activity}/signup?email={email}"
        )
        assert signup_response.status_code == 200

        # Verify signup
        verify_response = test_app.get("/activities")
        assert email in verify_response.json()[activity]["participants"]

        # Act - Remove
        remove_response = test_app.delete(
            f"/activities/{activity}/participants/{email}"
        )
        assert remove_response.status_code == 200

        # Assert - Verify removal
        final_response = test_app.get("/activities")
        assert email not in final_response.json()[activity]["participants"]
