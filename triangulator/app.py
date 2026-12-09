
"""Flask application for the Triangulator service."""

import logging
from uuid import UUID

from flask import Flask, Response, jsonify

from triangulator.encoder import encode_triangle_set
from triangulator.errors import (
    InvalidPointSetDataError,
    PointSetManagerBadRequestError,
    PointSetManagerUnavailableError,
    PointSetNotFoundError,
    TriangulationError,
)
from triangulator.point_set_manager import fetch_point_set
from triangulator.triangulation import triangulate

logger = logging.getLogger(__name__)


def _error_response(code: str, message: str, status: int) -> tuple[Response, int]:
    """Create the JSON error response required by the API contract."""
    return jsonify(code=code, message=message), status


def create_app(point_set_fetcher=None, triangulator_function=None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)

    if point_set_fetcher is None:
        point_set_fetcher = fetch_point_set
    if triangulator_function is None:
        triangulator_function = triangulate

    @app.get("/triangulation/<point_set_id>")
    def get_triangulation(point_set_id: str) -> Response | tuple[Response, int]:
        try:
            UUID(point_set_id)
        except (ValueError, AttributeError):
            return _error_response(
                "INVALID_UUID",
                "Invalid PointSetID format",
                400,
            )

        try:
            points = point_set_fetcher(point_set_id)
            triangles = triangulator_function(points)
            result = encode_triangle_set(points, triangles)

            return Response(
                result,
                status=200,
                mimetype="application/octet-stream",
            )

        except PointSetNotFoundError:
            return _error_response("NOT_FOUND", "PointSet not found", 404)

        except PointSetManagerBadRequestError:
            return _error_response(
                "BAD_REQUEST",
                "PointSetManager rejected the request",
                500,
            )

        except PointSetManagerUnavailableError:
            return _error_response(
                "SERVICE_UNAVAILABLE",
                "PointSetManager is unavailable",
                503,
            )

        except InvalidPointSetDataError:
            return _error_response(
                "INVALID_POINT_SET_DATA",
                "Invalid PointSet binary data",
                500,
            )

        except (TriangulationError, ValueError):
            return _error_response(
                "TRIANGULATION_FAILED",
                "Triangulation could not be computed",
                500,
            )

        except Exception:
            logger.exception(
                "Unexpected error while generating triangulation for PointSetID %s",
                point_set_id,
            )
            return _error_response(
                "INTERNAL_ERROR",
                "An internal error occurred",
                500,
            )

    return app
