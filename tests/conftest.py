"""Shared fixtures for the Triangulator test suite."""

from uuid import uuid4

import pytest

from triangulator.app import create_app


class InMemoryPointSetManager:
    """Keep test PointSets in memory without making HTTP requests."""

    def __init__(self):
        """Initialize an empty in-memory point-set store."""
        self._point_sets = {}

    def create_point_set(self, points):
        """Store points and return their generated identifier."""
        point_set_id = str(uuid4())
        self._point_sets[point_set_id] = list(points)
        return point_set_id

    def fetch_point_set(self, point_set_id):
        """Return the points stored for the given identifier."""
        return self._point_sets[point_set_id]


@pytest.fixture
def fake_point_set():
    """Provide a square point set for tests."""
    return [
        (0.0, 0.0),
        (1.0, 0.0),
        (1.0, 1.0),
        (0.0, 1.0),
    ]


@pytest.fixture
def point_set_manager():
    """Provide an isolated in-memory point-set manager."""
    return InMemoryPointSetManager()


@pytest.fixture
def triangulator_client(point_set_manager):
    """Provide a test client wired to the in-memory point-set manager."""
    app = create_app(
        point_set_fetcher=point_set_manager.fetch_point_set,
    )

    app.config["TESTING"] = True

    return app.test_client()
