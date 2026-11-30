# SPDX-FileCopyrightText: 2026 The UnloadBench Authors
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Build a standalone, offline HTML viewer for one recorded development episode."""
import argparse
import html
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "robots/models/fanuc_m20id35"


def indexed_mesh(path):
    """Store a display copy of a binary STL as indexed vertices in millimetres."""
    data = path.read_bytes()
    triangles = struct.unpack_from("<I", data, 80)[0]
    if len(data) != 84 + triangles * 50:
        raise ValueError(f"invalid binary STL: {path.name}")
    vertices = {}
    faces = []
    for record in struct.iter_unpack("<12fH", data[84:]):
        for i in (3, 6, 9):
            vertex = tuple(round(v * 1000) for v in record[i:i + 3])
            faces.append(vertices.setdefault(vertex, len(vertices)))
    return {"vertices_mm": list(vertices), "triangles": faces}


def script_json(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")


def render(scene, replay):
    if replay.get("schema_version") != 1 or scene != replay.get("scene"):
        raise ValueError("supply the same scene JSON used to record this replay")
    if not replay.get("frames"):
        raise ValueError("replay contains no frames")
    meshes = []
    if "link_poses" in replay["frames"][0]:
        names = ["base", *(f"j{i}" for i in range(1, 7))]
        meshes = [indexed_mesh(MODEL / "meshes/collision" / f"{name}.stl") for name in names]
    notice = (MODEL / "NOTICE.md").read_text(encoding="utf-8")
    terms = (ROOT / "LICENSES/Apache-2.0.txt").read_text(encoding="utf-8")
    template = Path(__file__).with_name("replay.html").read_text(encoding="utf-8")
    return (template.replace("<!-- MODEL_NOTICE -->", html.escape(notice + "\n" + terms))
            .replace("/* MESH_DATA */", script_json(meshes))
            .replace("/* EPISODE_DATA */", script_json(replay)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", required=True, type=Path, help="scene JSON used for the run")
    parser.add_argument("--replay", required=True, type=Path, help="trajectory JSON from devsim.run")
    parser.add_argument("--out", required=True, type=Path, help="standalone HTML output")
    args = parser.parse_args(argv)
    try:
        scene = json.loads(args.scene.read_text(encoding="utf-8-sig"))
        replay = json.loads(args.replay.read_text(encoding="utf-8-sig"))
        page = render(scene, replay)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(page, encoding="utf-8")
    except (ValueError, KeyError, OSError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")
    print(f"{len(replay['frames'])} trajectory frames -> {args.out}")


if __name__ == "__main__":
    main()
