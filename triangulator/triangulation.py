"""Delaunay triangulation for 2D point sets using original input indices."""

import math
from collections.abc import Sequence

Point = tuple[float, float]
Triangle = tuple[int, int, int]
_PREDICATE_TOLERANCE = 1e-12


def _orientation(a: Point, b: Point, c: Point) -> float:
    """Return twice the signed area of the triangle a-b-c."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _orientation_tolerance(a: Point, b: Point, c: Point) -> float:
    """Scale the area tolerance to the magnitude of the determinant terms."""
    first = (b[0] - a[0]) * (c[1] - a[1])
    second = (b[1] - a[1]) * (c[0] - a[0])
    return _PREDICATE_TOLERANCE * max(1.0, abs(first) + abs(second))


def _contains_in_circumcircle(
    point: Point,
    triangle: Triangle,
    vertices: Sequence[Point],
) -> bool:
    """Test whether a point is inside or numerically on a CCW circumcircle."""
    a, b, c = (vertices[index] for index in triangle)
    ax, ay = a[0] - point[0], a[1] - point[1]
    bx, by = b[0] - point[0], b[1] - point[1]
    cx, cy = c[0] - point[0], c[1] - point[1]
    first = (ax * ax + ay * ay) * (bx * cy - by * cx)
    second = (bx * bx + by * by) * (ax * cy - ay * cx)
    third = (cx * cx + cy * cy) * (ax * by - ay * bx)
    determinant = first - second + third
    tolerance = _PREDICATE_TOLERANCE * max(
        1.0,
        abs(first) + abs(second) + abs(third),
    )
    return determinant >= -tolerance


def _make_counterclockwise_triangle(
    first: int,
    second: int,
    third: int,
    vertices: Sequence[Point],
) -> Triangle | None:
    """Return a non-degenerate CCW triangle, or None for a near-zero area."""
    a, b, c = vertices[first], vertices[second], vertices[third]
    area = _orientation(a, b, c)
    if abs(area) <= _orientation_tolerance(a, b, c):
        return None
    if area < 0:
        return first, third, second
    return first, second, third


def _prepare_points(
    points: Sequence[Sequence[float]],
) -> tuple[list[Point], list[int]]:
    """Normalize finite points and retain the first index for each duplicate."""
    unique_points: list[Point] = []
    original_indices: list[int] = []
    seen: set[Point] = set()

    for index, point in enumerate(points):
        try:
            x, y = point
            coordinate = float(x), float(y)
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError(
                "Each point must contain two numeric coordinates"
            ) from error

        if not math.isfinite(coordinate[0]) or not math.isfinite(coordinate[1]):
            raise ValueError("Point coordinates must be finite")
        if coordinate not in seen:
            seen.add(coordinate)
            unique_points.append(coordinate)
            original_indices.append(index)

    if len(unique_points) < 2:
        return [], original_indices

    magnitude = max(
        max(abs(x), abs(y))
        for x, y in unique_points
    )
    scaled = [(x / magnitude, y / magnitude) for x, y in unique_points]
    minimum_x = min(point[0] for point in scaled)
    minimum_y = min(point[1] for point in scaled)
    span = max(
        max(point[0] for point in scaled) - minimum_x,
        max(point[1] for point in scaled) - minimum_y,
    )
    normalized = [
        ((x - minimum_x) / span, (y - minimum_y) / span)
        for x, y in scaled
    ]
    return normalized, original_indices


def _all_collinear(points: Sequence[Point]) -> bool:
    """Return whether all points lie on one line within the predicate tolerance."""
    first = points[0]
    second = max(
        points[1:],
        key=lambda point: (point[0] - first[0]) ** 2
        + (point[1] - first[1]) ** 2,
    )
    return all(
        abs(_orientation(first, second, point))
        <= _orientation_tolerance(first, second, point)
        for point in points
    )


def triangulate(points: Sequence[Sequence[float]]) -> list[Triangle]:
    """Return a Delaunay triangulation as triples of original point indices.

    Exact duplicate coordinates are represented by their first input index.
    Predicate checks use a scale-relative tolerance of 1e-12 after coordinate
    normalization; this improves stability for ordinary floating-point inputs
    but is not an exact-arithmetic guarantee.
    """
    normalized, original_indices = _prepare_points(points)
    if len(normalized) < 3 or _all_collinear(normalized):
        return []

    point_count = len(normalized)
    vertices = normalized + [(-20.0, -1.0), (21.0, -1.0), (0.5, 21.0)]
    super_triangle = (point_count, point_count + 1, point_count + 2)
    triangles = [super_triangle]

    for point_index, point in enumerate(normalized):
        bad_triangles = [
            triangle
            for triangle in triangles
            if _contains_in_circumcircle(point, triangle, vertices)
        ]
        bad_set = set(bad_triangles)
        boundary_edges: dict[tuple[int, int], int] = {}

        for first, second, third in bad_triangles:
            for edge in ((first, second), (second, third), (third, first)):
                key = (min(edge), max(edge))
                boundary_edges[key] = boundary_edges.get(key, 0) + 1

        triangles = [triangle for triangle in triangles if triangle not in bad_set]
        for (first, second), count in boundary_edges.items():
            if count != 1:
                continue
            triangle = _make_counterclockwise_triangle(
                first,
                second,
                point_index,
                vertices,
            )
            if triangle is not None:
                triangles.append(triangle)

    result: list[Triangle] = []
    for triangle in triangles:
        if any(index >= point_count for index in triangle):
            continue

        result.append(
            (
                original_indices[triangle[0]],
                original_indices[triangle[1]],
                original_indices[triangle[2]],
            )
        )

    return result