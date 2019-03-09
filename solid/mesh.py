"""Validate the oriented boundary before handing it to a viewer or exporter."""

from collections import Counter, defaultdict
import struct

import numpy as np

from .intent import Fault


def audit(vertices, faces):
    if (
        not faces
        or not vertices
        or any(
            len(face) != 3 or any(type(i) is not int or not 0 <= i < len(vertices) for i in face)
            for face in faces
        )
    ):
        raise Fault("mesh", "Expected indexed triangles and a nonempty vertex set.")
    points = np.array(vertices, dtype=np.int64)
    triangles = np.array(faces, dtype=np.int64)
    if len(set(vertices)) != len(vertices):
        raise Fault("mesh", "Empty boundary or duplicate point.")
    edges = Counter()
    links = defaultdict(list)
    for face in faces:
        for i, a in enumerate(face):
            b, c = face[(i + 1) % 3], face[(i + 2) % 3]
            edges[a, b] += 1
            links[a].append((b, c))
    if any(n != 1 or edges[b, a] != 1 for (a, b), n in edges.items()):
        raise Fault("edge", "Each edge needs two opposite traversals.")
    for star in links.values():
        ring = dict(star)
        cursor = star[0][0]
        for _ in range(len(star)):
            if cursor not in ring:
                raise Fault("vertex", "Disconnected vertex link.")
            cursor = ring.pop(cursor)
        if ring:
            raise Fault("vertex", "Disconnected vertex link.")
    if len(links) != len(vertices):
        raise Fault("mesh", "Unused vertex.")
    seen = {0}
    queue = [0]
    while queue:
        for b, _ in links[queue.pop()]:
            if b not in seen:
                seen.add(b)
                queue.append(b)
    if len(seen) != len(vertices):
        raise Fault("shells", "Expected a single connected shell per part.")
    a, b, c = points[triangles].transpose(1, 0, 2)
    normals = np.cross(b - a, c - a)
    if np.any(~normals.any(axis=1)):
        raise Fault("triangle", "Zero-area triangle.")
    volume6 = sum(int(x) for x in np.einsum("ij,ij->i", normals, a))
    if volume6 <= 0:
        raise Fault("orientation", "Expected positive oriented volume.")
    return {
        "bounds_um": [points.min(0).tolist(), points.max(0).tolist()],
        "volume6_um3": volume6,
        "shells": 1,
        "triangles": len(faces),
    }


def stl(parts):
    count = sum(len(faces) for _, faces in parts)
    data = bytearray(struct.pack("<80sI", b"Solid Intent | millimetres", count))
    for vertices, faces in parts:
        for face in faces:
            triangle = np.array([vertices[i] for i in face]) / 1000
            normal = np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])
            data.extend(struct.pack("<12fH", *(normal / np.linalg.norm(normal)), *triangle.flat, 0))
    return bytes(data)
