"""
pytest configuration and fixtures for API tests.

Fixtures provide:
- test_app: FastAPI TestClient instance
- reset_activities: Restores activities to initial state before/after each test
"""

import pytest
from fastapi.testclient import TestClient
from copy import deepcopy
import sys
from pathlib import Path

# Add src directory to path so we can import app
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from app import app, activities


@pytest.fixture
def test_app():
    """
    Fixture: Return a TestClient for the FastAPI app.
    
    Allows tests to make HTTP requests to endpoints without running a server.
    """
    return TestClient(app)


@pytest.fixture
def reset_activities():
    """
    Fixture: Reset activities to initial state before and after each test.
    
    This ensures test isolation by:
    1. Saving the initial activities state
    2. Restoring it after each test
    
    This allows tests to modify the in-memory activities dict without affecting other tests.
    """
    # Save initial state
    initial_activities = deepcopy(activities)
    
    # Yield to let the test run
    yield
    
    # Restore after test
    activities.clear()
    activities.update(initial_activities)
