"""Tests for PointSetManager client status, transport, and payload handling."""

import struct
import urllib.error
from unittest.mock import MagicMock, patch

import pytest

import triangulator.point_set_manager as point_set_manager
from triangulator.errors import (
    InvalidPointSetDataError,
    PointSetManagerBadRequestError,
    PointSetManagerUnavailableError,
    PointSetNotFoundError,
)
from triangulator.point_set_manager import fetch_point_set

POINT_SET_ID = "123e4567-e89b-12d3-a456-426614174000"
POINT_SET_MANAGER_URL = "http://point-set-manager"


@pytest.fixture(autouse=True)
def use_test_point_set_manager_url(monkeypatch):
    """Keep every test request pointed at the mock service URL."""
    monkeypatch.setattr(
        point_set_manager,
        "POINT_SET_MANAGER_URL",
        POINT_SET_MANAGER_URL,
    )


def encode_point_set(points):
    """Build valid PointSet binary data for tests."""
    data = bytearray(struct.pack("<I", len(points)))

    for x, y in points:
        data.extend(struct.pack("<ff", x, y))

    return bytes(data)


def mock_response(status, content=b""):
    """Build a urllib-compatible mocked HTTP response."""
    response = MagicMock()
    response.__enter__.return_value = response
    response.status = status
    response.read.return_value = content
    return response


def mock_http_error(status):
    """Build the HTTPError raised by urllib for an unsuccessful status."""
    return urllib.error.HTTPError(
        f"{POINT_SET_MANAGER_URL}/pointset/{POINT_SET_ID}",
        status,
        "Mocked HTTP error",
        hdrs=None,
        fp=None,
    )


@patch("triangulator.point_set_manager.urllib.request.urlopen")
def test_fetch_point_set_returns_points_on_success(mock_urlopen):
    """Test test fetch point set returns points on success."""
    points = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)]
    mock_urlopen.return_value = mock_response(200, encode_point_set(points))

    result = fetch_point_set(POINT_SET_ID)

    assert result == points
    mock_urlopen.assert_called_once()


@patch("triangulator.point_set_manager.urllib.request.urlopen")
def test_fetch_point_set_handles_not_found(mock_urlopen):
    """Test test fetch point set handles not found."""
    mock_urlopen.side_effect = mock_http_error(404)

    with pytest.raises(PointSetNotFoundError):
        fetch_point_set(POINT_SET_ID)


@patch("triangulator.point_set_manager.urllib.request.urlopen")
def test_fetch_point_set_handles_bad_request(mock_urlopen):
    """Test test fetch point set handles bad request."""
    mock_urlopen.side_effect = mock_http_error(400)

    with pytest.raises(PointSetManagerBadRequestError):
        fetch_point_set(POINT_SET_ID)


@patch("triangulator.point_set_manager.urllib.request.urlopen")
def test_fetch_point_set_handles_service_unavailable(mock_urlopen):
    """Test test fetch point set handles service unavailable."""
    mock_urlopen.side_effect = mock_http_error(503)

    with pytest.raises(PointSetManagerUnavailableError):
        fetch_point_set(POINT_SET_ID)


@patch("triangulator.point_set_manager.urllib.request.urlopen")
def test_fetch_point_set_handles_connection_failure(mock_urlopen):
    """Test test fetch point set handles connection failure."""
    mock_urlopen.side_effect = urllib.error.URLError("Connection failed")

    with pytest.raises(PointSetManagerUnavailableError):
        fetch_point_set(POINT_SET_ID)


@patch("triangulator.point_set_manager.urllib.request.urlopen")
def test_fetch_point_set_handles_timeout(mock_urlopen):
    """Test test fetch point set handles timeout."""
    mock_urlopen.side_effect = TimeoutError("Request timed out")

    with pytest.raises(PointSetManagerUnavailableError):
        fetch_point_set(POINT_SET_ID)


@patch("triangulator.point_set_manager.urllib.request.urlopen")
def test_fetch_point_set_rejects_incomplete_binary_data(mock_urlopen):
    """Test test fetch point set rejects incomplete binary data."""
    # Declares one point but contains no point coordinates.
    mock_urlopen.return_value = mock_response(200, struct.pack("<I", 1))

    with pytest.raises(InvalidPointSetDataError):
        fetch_point_set(POINT_SET_ID)


@patch("triangulator.point_set_manager.urllib.request.urlopen")
def test_fetch_point_set_rejects_inconsistent_point_count(mock_urlopen):
    """Test test fetch point set rejects inconsistent point count."""
    # Declares two points but contains coordinates for only one.
    data = struct.pack("<Iff", 1, 2.0, 3.0)[:-1]
    mock_urlopen.return_value = mock_response(200, data)

    with pytest.raises(InvalidPointSetDataError):
        fetch_point_set(POINT_SET_ID)


@patch("triangulator.point_set_manager.urllib.request.urlopen")
def test_fetch_point_set_requests_the_correct_point_set(mock_urlopen):
    """Test test fetch point set requests the correct point set."""
    mock_urlopen.return_value = mock_response(
        200,
        encode_point_set([(2.0, 3.0)]),
    )

    fetch_point_set(POINT_SET_ID)

    args = mock_urlopen.call_args.args
    assert args[0].full_url == f"{POINT_SET_MANAGER_URL}/pointset/{POINT_SET_ID}"


@patch("triangulator.point_set_manager.urllib.request.urlopen")
def test_fetch_point_set_uses_getcode_when_status_is_missing(mock_urlopen):
    """Use getcode as a fallback for urllib responses without status."""
    response = MagicMock(
        spec=["__enter__", "__exit__", "getcode", "read"],
    )
    response.__enter__.return_value = response
    response.getcode.return_value = 200
    response.read.return_value = encode_point_set([(2.0, 3.0)])
    mock_urlopen.return_value = response

    assert fetch_point_set(POINT_SET_ID) == [(2.0, 3.0)]


@patch("triangulator.point_set_manager.urllib.request.urlopen")
def test_fetch_point_set_rejects_unexpected_success_status(mock_urlopen):
    """Reject an unexpected non-200 response from urlopen."""
    mock_urlopen.return_value = mock_response(201)

    with pytest.raises(PointSetManagerUnavailableError):
        fetch_point_set(POINT_SET_ID)


@patch("triangulator.point_set_manager.urllib.request.urlopen")
def test_fetch_point_set_maps_unexpected_http_error(mock_urlopen):
    """Map unspecified HTTP errors to PointSetManager unavailability."""
    mock_urlopen.side_effect = mock_http_error(500)

    with pytest.raises(PointSetManagerUnavailableError):
        fetch_point_set(POINT_SET_ID)
