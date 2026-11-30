# SPDX-FileCopyrightText: 2026 The UnloadBench Authors
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Observation-only examples for the public development runner."""
from math import isfinite
from statistics import median


def pick(observation):
    """Aim for the center of a connected patch on the highest observed layer.

    Each call uses the current sensor frame and the known source work surface.
    Limiting selection to a connected patch keeps the target on a visible
    carton when two separated cartons are at the same height.
    """
    surface = observation["source"]["surface_z"]
    points = [tuple(p) for p in observation["points"]
              if len(p) == 3 and all(isfinite(v) for v in p) and p[2] > surface + 0.04]
    if not points or observation["attempts_left"] < 1:
        return {"type": "stop"}

    top = max(p[2] for p in points)
    # The depth sensor samples a regular xy grid. Estimate its spacing from
    # the frame so this policy works with another sampling density.
    def pitch(axis):
        coords = sorted({round(p[axis], 6) for p in observation["points"]
                         if len(p) == 3 and isfinite(p[axis])})
        gaps = [b-a for a, b in zip(coords, coords[1:]) if b-a > 0.0001]
        return median(gaps) if gaps else 0.01

    dx, dy = pitch(0), pitch(1)
    layer = {(round(x/dx), round(y/dy)): (x,y,z) for x,y,z in points if z >= top-0.008}
    patches = []
    while layer:
        key, point = layer.popitem()
        patch = [point]
        queue = [key]
        while queue:
            x, y = queue.pop()
            for neighbor in ((x-1,y), (x+1,y), (x,y-1), (x,y+1)):
                if neighbor in layer:
                    patch.append(layer.pop(neighbor))
                    queue.append(neighbor)
        patches.append(patch)

    patch = max(patches, key=lambda g: (len(g), -min(p[0] for p in g)))
    cx, cy = (median(p[i] for p in patch) for i in (0, 1))
    target = min(patch, key=lambda p: (p[0]-cx)**2 + (p[1]-cy)**2)
    return {"type": "pick", "point": list(target)}


def stop(observation):
    """Stop immediately, providing a zero-delivery policy for comparisons."""
    return {"type": "stop"}
