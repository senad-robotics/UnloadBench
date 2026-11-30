# SPDX-FileCopyrightText: 2026 The UnloadBench Authors
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Propose a suction target from observed world-frame points.

Adapted from the grid-based wall_faces/top_faces and front_top/topdown rules
in UnloadBench v1.7.0. Coordinates are metres: +x into the truck, +z up.
"""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np


@dataclass
class Face:
    point: list
    normal: list
    top: float
    count: int


def connected_patches(raster, threshold):
    """Four-connected observed cells separated by less than threshold in range."""
    remaining = np.isfinite(raster)
    height, width = raster.shape
    for row, col in zip(*np.nonzero(remaining)):
        if not remaining[row, col]:
            continue
        remaining[row, col] = False
        stack = [(row, col)]
        patch = []
        while stack:
            r, c = stack.pop()
            patch.append((r, c))
            for nr, nc in ((r-1,c), (r+1,c), (r,c-1), (r,c+1)):
                if not (0 <= nr < height and 0 <= nc < width and remaining[nr, nc]):
                    continue
                if abs(raster[nr, nc] - raster[r, c]) < threshold:
                    remaining[nr, nc] = False
                    stack.append((nr, nc))
        yield np.asarray(patch)


def detect_faces(points, task, width, height, base_x, x_range, y_range):
    """Project front surfaces on y/z bins (A), or top surfaces on x/y bins (B)."""
    cell = 0.01
    x, y, z = points.T
    if task == "A":
        keep = (x > base_x + 0.5) & (np.abs(y) < width / 2 - 0.02) & (z > 0.02) & (z < height - 0.02)
        u, v, depth = y[keep], z[keep], x[keep]
        left, right, bottom, top = -width/2, width/2, 0, height
        threshold = 0.008
    else:
        keep = (x > x_range[0]) & (x < x_range[1]) & (y > y_range[0]) & (y < y_range[1]) & (z > 0.15)
        u, v, depth = x[keep], y[keep], z[keep]
        left, right = x_range
        bottom, top = y_range
        threshold = 0.012
    if len(depth) < 50:
        return []
    shape = (int((top-bottom)/cell)+1, int((right-left)/cell)+1)
    rows = ((v-bottom)/cell).astype(int)
    cols = ((u-left)/cell).astype(int)
    raster = np.full(shape, np.inf if task == "A" else -np.inf)
    reduce_depth = np.minimum if task == "A" else np.maximum
    reduce_depth.at(raster, (rows, cols), depth)

    faces = []
    for patch in connected_patches(raster, threshold):
        if len(patch) * cell**2 < 0.012:
            continue
        (r0, c0), (r1, c1) = patch.min(axis=0), patch.max(axis=0) + 1
        if len(patch) < 0.75 * (r1-r0) * (c1-c0):
            continue
        uc = left + (c0+c1)*cell/2
        vc = bottom + (r0+r1)*cell/2
        d = float(np.median(raster[patch[:, 0], patch[:, 1]]))
        if task == "A":
            faces.append(Face([d, uc, vc], [-1, 0, 0], bottom+r1*cell, len(patch)))
        else:
            faces.append(Face([uc, vc, d], [0, 0, 1], d, len(patch)))
    return faces


def select_target(faces, task):
    if not faces:
        return {"action": "no_target", "candidates": 0}
    choices = faces
    if task == "A":
        front = min(f.point[0] for f in faces)
        choices = [f for f in faces if f.point[0] <= front + 0.05]
    selected = max(choices, key=lambda f: (round(f.top, 2), -f.point[0], f.count))
    return {"action": "pick", "point_m": np.round(selected.point, 4).tolist(),
            "normal": selected.normal, "candidates": len(faces)}


def example_points(task):
    """Two synthetic rectangles sampled where a depth camera could see them."""
    i, j = np.meshgrid(np.arange(24), np.arange(18))
    u = (i.ravel()+0.5)*0.01
    v = (j.ravel()+0.5)*0.01
    if task == "A":
        return np.vstack((np.column_stack((np.full_like(u, 1.4), u-0.42, v+0.55)),
                          np.column_stack((np.full_like(u, 1.6), u+0.12, v+0.85))))
    return np.vstack((np.column_stack((u+0.2, v-0.3, np.full_like(u, 0.45))),
                      np.column_stack((u+0.6, v+0.1, np.full_like(u, 0.65)))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", required=True, choices=("A","B"))
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", action="store_true", help="use synthetic visible surface points")
    source.add_argument("--points", type=Path, help="world-frame x,y,z in metres, headerless CSV")
    parser.add_argument("--base-x", type=float, default=0, help="A: base position (m)")
    parser.add_argument("--width", type=float, default=2.4, help="A: internal width (m)")
    parser.add_argument("--height", type=float, default=2.4, help="A: internal height (m)")
    parser.add_argument("--x-range", type=float, nargs=2, default=(0,1.5), help="B: pallet x bounds (m)")
    parser.add_argument("--y-range", type=float, nargs=2, default=(-0.8,0.8), help="B: pallet y bounds (m)")
    args = parser.parse_args()
    if not (0 < args.width and 0 < args.height and args.x_range[0] < args.x_range[1] and args.y_range[0] < args.y_range[1]):
        parser.error("width, height and both range spans must be positive")
    try:
        points = example_points(args.task) if args.example else np.loadtxt(args.points, delimiter=",", ndmin=2)
        if points.shape[1] != 3:
            raise ValueError("point cloud must have three columns (x,y,z)")
        points = points[np.isfinite(points).all(axis=1)]
        faces = detect_faces(points, args.task, args.width, args.height, args.base_x, args.x_range, args.y_range)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(select_target(faces, args.task), allow_nan=False))


if __name__ == "__main__":
    main()
