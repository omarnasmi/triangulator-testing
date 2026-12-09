"""Encode PointSet and Triangles binary payloads."""

import struct
from collections.abc import Sequence

_UINT32_MAX = (1 << 32) - 1


def encode_point_set(points: Sequence[Sequence[float]]) -> bytes:
    """Encode 2D points as a little-endian PointSet payload."""
    point_count = len(points)
    if point_count > _UINT32_MAX:
        raise ValueError("Point count exceeds the unsigned 32-bit limit")

    data = bytearray(struct.pack("<I", point_count))
    for point in points:
        try:
            x, y = point
        except (TypeError, ValueError) as error:
            raise ValueError(
                "Each point must contain exactly two coordinates"
            ) from error

        try:
            data.extend(struct.pack("<ff", x, y))
        except (OverflowError, struct.error, TypeError) as error:
            raise ValueError(
                "Point coordinates must be representable as 32-bit floats"
            ) from error

    return bytes(data)


def encode_triangle_set(
    vertices: Sequence[Sequence[float]],
    triangles: Sequence[Sequence[int]],
) -> bytes:
    """Encode vertices and triangle indices as a little-endian Triangles payload."""
    triangle_count = len(triangles)
    if triangle_count > _UINT32_MAX:
        raise ValueError("Triangle count exceeds the unsigned 32-bit limit")

    data = bytearray(encode_point_set(vertices))
    data.extend(struct.pack("<I", triangle_count))

    for triangle in triangles:
        try:
            indices = tuple(triangle)
        except TypeError as error:
            raise ValueError(
                "Each triangle must contain three vertex indices"
            ) from error

        if len(indices) != 3 or any(
            type(index) is not int for index in indices
        ):
            raise ValueError("Each triangle must contain three integer vertex indices")
        if len(set(indices)) != 3:
            raise ValueError("Triangle vertex indices must be distinct")
        if any(
            index < 0 or index >= len(vertices) for index in indices
        ):
            raise ValueError("Triangle vertex index is outside the vertex array")

        try:
            data.extend(struct.pack("<III", *indices))
        except (OverflowError, struct.error) as error:
            raise ValueError(
                "Triangle indices must fit in unsigned 32-bit integers"
            ) from error

    return bytes(data)
