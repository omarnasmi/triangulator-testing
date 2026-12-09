"""Decode PointSet and Triangles binary payloads."""

import struct


def _as_byte_view(data: bytes | bytearray | memoryview) -> memoryview:
    """Return a byte-oriented view of binary input or raise ValueError."""
    try:
        return memoryview(data).cast("B")
    except (TypeError, ValueError) as error:
        raise ValueError(
            "Binary data must be a contiguous bytes-like object"
        ) from error


def decode_point_set(
    data: bytes | bytearray | memoryview,
) -> list[tuple[float, float]]:
    """Decode binary PointSet data into a list of 2D points."""
    data = _as_byte_view(data)
    if len(data) < 4:
        raise ValueError("Missing PointSet header")

    number_of_points = struct.unpack_from("<I", data)[0]
    expected_size = 4 + number_of_points * 8

    if len(data) != expected_size:
        raise ValueError("Invalid PointSet binary size")

    return list(struct.iter_unpack("<ff", data[4:]))


def decode_triangle_set(
    data: bytes | bytearray | memoryview,
) -> tuple[list[tuple[float, float]], list[tuple[int, int, int]]]:
    """Decode binary Triangles data into vertices and index triples."""
    data = _as_byte_view(data)
    if len(data) < 4:
        raise ValueError("Missing vertices header")

    number_of_vertices = struct.unpack_from("<I", data)[0]
    vertices_size = 4 + number_of_vertices * 8

    if len(data) < vertices_size + 4:
        raise ValueError("Missing triangle count")

    vertices = decode_point_set(data[:vertices_size])

    number_of_triangles = struct.unpack_from(
        "<I", data, vertices_size
    )[0]

    expected_size = vertices_size + 4 + number_of_triangles * 12

    if len(data) != expected_size:
        raise ValueError("Invalid Triangles binary size")

    triangle_data = data[vertices_size + 4:]
    triangles = list(struct.iter_unpack("<III", triangle_data))

    for triangle in triangles:
        if any(index >= len(vertices) for index in triangle):
            raise ValueError("Invalid triangle vertex index")

        if len(set(triangle)) != 3:
            raise ValueError("Degenerate triangle indices")

    return vertices, triangles
