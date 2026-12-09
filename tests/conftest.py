from uuid import uuid4

import pytest

from triangulator.app import create_app


class InMemoryPointSetManager:
    """Keep test PointSets in memory without making HTTP requests."""

    def __init__(self):
        self._point_sets = {}

    def create_point_set(self, points):
        point_set_id = str(uuid4())
        self._point_sets[point_set_id] = list(points)
        return point_set_id

    def fetch_point_set(self, point_set_id):
        return self._point_sets[point_set_id]


@pytest.fixture
def fake_point_set():
    return [
        (0.0, 0.0),
        (1.0, 0.0),
        (1.0, 1.0),
        (0.0, 1.0),
    ]


@pytest.fixture
def point_set_manager():
    return InMemoryPointSetManager()


@pytest.fixture
def triangulator_client(point_set_manager):
    app = create_app(
        point_set_fetcher=point_set_manager.fetch_point_set,
    )

    app.config["TESTING"] = True

    return app.test_client()
