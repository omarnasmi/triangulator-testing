
"""HTTP client for retrieving point sets from the PointSetManager service."""

import http.client
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Final

from triangulator.decoder import decode_point_set
from triangulator.errors import (
    InvalidPointSetDataError,
    PointSetManagerBadRequestError,
    PointSetManagerUnavailableError,
    PointSetNotFoundError,
)


POINT_SET_MANAGER_URL: Final = os.environ.get(
    "POINT_SET_MANAGER_URL",
    "http://localhost:5001",
).rstrip("/")
TIMEOUT_SECONDS: Final = 5


def fetch_point_set(point_set_id: str) -> list[tuple[float, float]]:
    """Fetch and decode a PointSet from the configured PointSetManager."""
    encoded_point_set_id = urllib.parse.quote(str(point_set_id), safe="")
    url = f"{POINT_SET_MANAGER_URL}/pointset/{encoded_point_set_id}"

    request = urllib.request.Request(
        url,
        method="GET",
    )

    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            status = getattr(response, "status", None)
            if status is None:
                status = response.getcode()
            if status != 200:
                raise PointSetManagerUnavailableError(
                    "PointSetManager returned an unexpected response"
                )
            data = response.read()

    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise PointSetNotFoundError("PointSet not found") from error

        if error.code == 400:
            raise PointSetManagerBadRequestError(
                "PointSetManager rejected the PointSet request"
            ) from error

        if error.code == 503:
            raise PointSetManagerUnavailableError(
                "PointSetManager is unavailable"
            ) from error

        raise PointSetManagerUnavailableError(
            "PointSetManager returned an unexpected HTTP error"
        ) from error

    except (
        urllib.error.URLError,
        TimeoutError,
        OSError,
        http.client.HTTPException,
    ) as error:
        raise PointSetManagerUnavailableError(
            "Could not communicate with PointSetManager"
        ) from error

    try:
        return decode_point_set(data)
    except ValueError as error:
        raise InvalidPointSetDataError(
            "PointSetManager returned invalid PointSet data"
        ) from error
