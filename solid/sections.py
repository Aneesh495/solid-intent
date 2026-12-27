"""Plane sections and support analysis on exact, nonuniform cells."""

from collections import defaultdict
from itertools import pairwise

from .intent import Fault


def cross_section(planes, cells, axis, position):
    """Return unmerged rectangles at a half-open station. Use the inside at max."""
    cuts = planes[axis]
    if not cuts[0] <= position <= cuts[-1]:
        return []
    index = next((i for i, value in enumerate(cuts[1:]) if position < value), len(cuts) - 2)
    u, v = [i for i in range(3) if i != axis]
    return [
        [planes[u][cell[u]], planes[v][cell[v]], planes[u][cell[u] + 1], planes[v][cell[v] + 1]]
        for cell in sorted(cells)
        if cell[axis] == index
    ]


def volume(planes, cells):
    widths = [[b - a for a, b in pairwise(cuts)] for cuts in planes]
    return sum(widths[0][i] * widths[1][j] * widths[2][k] for i, j, k in cells)


def thickness(planes, cells):
    """Minimum occupied run on any axis. A cut plane by itself is not a thin wall."""
    shortest = float("inf")
    for axis in range(3):
        lines = defaultdict(list)
        for cell in cells:
            lines[cell[:axis] + cell[axis + 1 :]].append(cell[axis])
        coords = planes[axis]
        for spans in lines.values():
            start = last = min(spans)
            for i in sorted(spans)[1:]:
                if i != last + 1:
                    shortest = min(shortest, coords[last + 1] - coords[start])
                    start = i
                last = i
            shortest = min(shortest, coords[last + 1] - coords[start])
    return shortest


def supports(planes, cells, axis):
    """Projection of each unsupported underside onto the bed, by height."""
    regions = []
    u, v = [i for i in range(3) if i != axis]
    area = 0
    for cell in sorted(cells):
        layer = cell[axis]
        if not layer:
            continue
        lower = list(cell)
        lower[axis] -= 1
        if tuple(lower) in cells:
            continue
        x0, x1 = planes[u][cell[u] : cell[u] + 2]
        y0, y1 = planes[v][cell[v] : cell[v] + 2]
        area += (x1 - x0) * (y1 - y0)
        obstructed = any(
            tuple(lower[:axis] + [i] + lower[axis + 1 :]) in cells for i in range(layer)
        )
        regions.append(
            {
                "at_um": planes[axis][layer],
                "rect_um": [x0, y0, x1, y1],
                "blocked_from_bed": obstructed,
            }
        )
    return {"unsupported_um2": area, "regions": regions}


def analyze(planes, cells, report, profile):
    if 6 * volume(planes, cells) != report["volume6_um3"]:
        raise Fault("volume", "Boundary and occupied cells disagree.")
    minimum = thickness(planes, cells)
    if minimum < profile.nozzle:
        raise Fault("thin_fin", "A material run is thinner than one bead.", "wall", "profile")
    orientations = {}
    for axis, direction in enumerate("XYZ"):
        sizes = [coords[-1] - coords[0] for coords in planes]
        length = sizes.pop(axis)
        orientations[direction] = {
            **supports(planes, cells, axis),
            "height_um": length,
            "fits_part": all(a <= b for a, b in zip(sizes + [length], profile.bed)),
            "layers": (length + profile.layer - 1) // profile.layer,
        }
    return {
        "min_run_um": minimum,
        "orientations": orientations,
        "planes_um": planes,
        "cells": sorted(map(list, cells)),
    }
