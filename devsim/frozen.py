# SPDX-FileCopyrightText: 2026 The UnloadBench Authors
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Run an excerpt of a frozen scene on the fixed public workcell by translating selected cartons.

The resulting workcell has its own scene ID and item count. Use these in
development scores. Full-scene benchmark manifests describe a different workload.
"""
import argparse
import gzip
import json
import math
from pathlib import Path

ARCHIVE_URL = "https://github.com/senad-robotics/UnloadBench/releases/download/v1.7.0/scenes.json.gz"


def half_extents(cargo):
    """World-aligned half-extents of the stored oriented box (quaternion is w,x,y,z)."""
    w, x, y, z = (float(v) for v in cargo["quat"])
    norm = math.sqrt(w*w + x*x + y*y + z*z)
    if not math.isfinite(norm) or norm < 1e-8:
        raise ValueError("invalid frozen box quaternion")
    w, x, y, z = (v/norm for v in (w,x,y,z))
    rotation = (
        (1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)),
        (2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)),
        (2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)),
    )
    dimensions = [float(cargo[k]) for k in ("d","w","h")]
    return [sum(abs(a)*s/2 for a,s in zip(row, dimensions)) for row in rotation]


def make_workcell(scene, item_ids=(), *, attribution):
    """Keep rigid poses relative to one another; apply a common translation to the source tray."""
    source = {"center_xy": [1.05, 0.36], "size_xy": [0.72, 0.66], "surface_z": 0.2}
    destination = {"center_xy": [1.0, -0.56], "size_xy": [0.72, 0.66], "surface_z": 0.2}
    fit = [min(a, b) - 0.02 for a, b in zip(source["size_xy"], destination["size_xy"])]
    selected = []
    ids = set(item_ids)
    if len(ids) != len(item_ids):
        raise ValueError("each --item-id must identify a distinct carton")
    for cargo in sorted(scene["cargo"], key=lambda item: int(item["id"])):
        if ids and int(cargo["id"]) not in ids:
            continue
        if cargo["kind"] != "box":
            continue
        ex, ey, ez = half_extents(cargo)
        bottom = float(cargo["z"]) - ez
        # A nearly level bottom face must rest at the original carrier's floor.
        # Enforce the same fit for the target conveyor and the source tray.
        if (abs(bottom) > 0.008 or abs(cargo["roll_deg"]) > 3 or abs(cargo["pitch_deg"]) > 3
                or 2*ex > fit[0] or 2*ey > fit[1]):
            continue
        selected.append((cargo, [ex,ey,ez]))
        if not ids:
            break
    if not selected or (ids and ids != {int(c["id"]) for c,_ in selected}):
        raise ValueError("choose a floor-supported, near-level box that fits the source and destination footprints")
    low = [min(c[axis]-half[i] for c,half in selected) for i,axis in enumerate(("x","y","z"))]
    high = [max(c[axis]+half[i] for c,half in selected) for i,axis in enumerate(("x","y","z"))]
    if any(high[i]-low[i] > source["size_xy"][i]-0.02 for i in (0,1)):
        raise ValueError("selected cartons do not fit together without changing their relative positions")
    shift = [source["center_xy"][i] - (low[i]+high[i])/2 for i in (0,1)]
    shift.append(source["surface_z"] - low[2])
    boxes = []
    for c,_ in selected:
        qw,qx,qy,qz = c["quat"]
        boxes.append({"id": str(c["id"]), "center": [c[a]+d for a,d in zip(("x","y","z"),shift)],
                      "size": [c["d"],c["w"],c["h"]], "mass": c["mass"],
                      "orientation_xyzw": [qx,qy,qz,qw],
                      "friction": c["friction"]})
    identity = scene["id"]
    return {"scene": identity + "-workcell-" + "-".join(b["id"] for b in boxes),
            "task": scene["task"][0], "tier": scene["tier"],
            "license": scene["license"],
            "robot": "ub_mobile_m20", "source": source, "destination": destination, "boxes": boxes,
            "provenance": {"source_scene": identity,
                           "carrier": scene["carrier"]["type"]["name"], "native_items": len(scene["cargo"]),
                           "selected_ids": [c["id"] for c,_ in selected], "translation_m": shift,
                           "archive_url": ARCHIVE_URL, "source": scene["source"],
                           "license": scene["license"], "archive_attribution": attribution,
                           "scope": "Selected floor-supported cartons translated together to the fixed public workcell. "
                                    "Original dimensions, masses and orientations are preserved. Other cargo, original "
                                    "carrier, lighting and official ranked conditions are omitted."}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("scenes.json.gz"),
                        help="downloaded public scene archive (default: scenes.json.gz)")
    parser.add_argument("--scene", required=True, help="published scene ID, e.g. truck-0001")
    parser.add_argument("--item-id", type=int, action="append", default=[],
                        help="one or more fitting, floor-supported carton IDs; defaults to first fitting ID")
    parser.add_argument("--out", required=True, type=Path, help="output workcell scene JSON")
    args = parser.parse_args()
    try:
        with gzip.open(args.archive, "rt", encoding="utf-8") as f:
            archive = json.load(f)
        key = args.scene
        scene = next((s for s in archive["scenes"] if s["id"] == key), None)
        if scene is None:
            raise ValueError(f"scene {key} is missing from {args.archive}")
        converted = make_workcell(scene, args.item_id, attribution=archive["attribution"])
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(converted, indent=2, allow_nan=False)+"\n", encoding="utf-8")
        print(f"{key}: {len(converted['boxes'])} of {len(scene['cargo'])} boxes -> {args.out}")
    except (OSError, KeyError, ValueError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
