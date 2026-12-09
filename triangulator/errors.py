"""Application exceptions raised by the Triangulator service."""


class TriangulatorError(Exception):
    """Base exception for the Triangulator application."""


class PointSetNotFoundError(TriangulatorError):
    """Raised when the requested PointSet does not exist."""


class PointSetManagerBadRequestError(TriangulatorError):
    """Raised when the PointSetManager returns a bad request."""


class PointSetManagerUnavailableError(TriangulatorError):
    """Raised when the PointSetManager cannot be reached."""


class InvalidPointSetDataError(TriangulatorError):
    """Raised when the PointSet binary data is invalid."""


class TriangulationError(TriangulatorError):
    """Raised when triangulation cannot be computed."""
