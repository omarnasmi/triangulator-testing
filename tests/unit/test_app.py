"""Tests for the Flask application and its error mappings."""

import logging
from unittest.mock import Mock

import pytest

import triangulator.app as app_module
from triangulator.app import create_app
from triangulator.errors import (
    InvalidPointSetDataError,
    PointSetManagerBadRequestError,
    PointSetManagerUnavailableError,
    PointSetNotFoundError,
    TriangulationError,
)

POINT_SET_ID = "123e4567-e89b-12d3-a456-426614174000"


def test_create_app_uses_default_dependencies(monkeypatch):
    """Use module defaults when no injected functions are provided."""
    points = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)]
    fetcher = Mock(return_value=points)
    triangulator = Mock(return_value=[(0, 1, 2)])
    monkeypatch.setattr(app_module, "fetch_point_set", fetcher)
    monkeypatch.setattr(app_module, "triangulate", triangulator)

    response = create_app().test_client().get(
        f"/triangulation/{POINT_SET_ID}",
    )

    assert response.status_code == 200
    fetcher.assert_called_once_with(POINT_SET_ID)
    triangulator.assert_called_once_with(points)


def test_invalid_uuid_returns_400_without_fetching():
    """Reject invalid identifiers before calling the point-set fetcher."""
    fetcher = Mock()
    response = create_app(point_set_fetcher=fetcher).test_client().get(
        "/triangulation/not-a-uuid",
    )

    assert response.status_code == 400
    assert set(response.json) == {"code", "message"}
    fetcher.assert_not_called()


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (PointSetNotFoundError("private detail"), 404, "NOT_FOUND"),
        (
            PointSetManagerBadRequestError("private detail"),
            500,
            "BAD_REQUEST",
        ),
        (
            PointSetManagerUnavailableError("private detail"),
            503,
            "SERVICE_UNAVAILABLE",
        ),
        (
            InvalidPointSetDataError("private detail"),
            500,
            "INVALID_POINT_SET_DATA",
        ),
        (TriangulationError("private detail"), 500, "TRIANGULATION_FAILED"),
        (ValueError("private detail"), 500, "TRIANGULATION_FAILED"),
    ],
)
def test_domain_errors_return_safe_json(error, status, code):
    """Map known failures to their expected status and safe JSON body."""
    fetcher = Mock(side_effect=error)
    response = create_app(point_set_fetcher=fetcher).test_client().get(
        f"/triangulation/{POINT_SET_ID}",
    )

    assert response.status_code == status
    assert response.json["code"] == code
    assert set(response.json) == {"code", "message"}
    assert "private detail" not in response.get_data(as_text=True)


def test_unexpected_error_is_logged_and_hidden(caplog):
    """Log unexpected failures without including them in the client response."""
    fetcher = Mock(side_effect=RuntimeError("private backend details"))

    with caplog.at_level(logging.ERROR, logger="triangulator.app"):
        response = create_app(point_set_fetcher=fetcher).test_client().get(
            f"/triangulation/{POINT_SET_ID}",
        )

    assert response.status_code == 500
    assert response.json == {
        "code": "INTERNAL_ERROR",
        "message": "An internal error occurred",
    }
    assert "private backend details" not in response.get_data(as_text=True)
    assert "private backend details" in caplog.text
