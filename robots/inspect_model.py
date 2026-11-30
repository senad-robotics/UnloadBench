# SPDX-FileCopyrightText: 2026 The UnloadBench Authors
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Load a public robot profile and resolve its URDF and referenced meshes."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as ET

PROFILES = Path(__file__).parent / "profiles"


def load_profile(profile_path):
    """Return a profile and its URDF path; resolve relative to the profile file."""
    path = Path(profile_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    return data, (path.parent / data["arm_urdf"]).resolve()


def describe(profile_path):
    profile, urdf_path = load_profile(profile_path)
    arm = ET.parse(urdf_path)
    links = {node.attrib["name"] for node in arm.findall("link")}
    frames = {profile["base_link"], profile["tool_frame"]}
    if not frames <= links:
        raise ValueError(f"URDF missing profile frames: {sorted(frames-links)}")
    meshes = {node.attrib["filename"] for node in arm.findall(".//geometry/mesh")}
    for filename in sorted(meshes):
        if not (urdf_path.parent / filename).is_file():
            raise ValueError(f"missing URDF mesh: {filename}")
    joints = [node.attrib["name"] for node in arm.findall("joint") if node.attrib["type"] != "fixed"]
    return {"id": profile["id"], "arm": profile["arm_model"], "tasks": profile["tasks"],
            "track": profile["track"], "base": profile["base_link"], "tool": profile["tool_frame"],
            "actuated_joints": joints, "mesh_files": len(meshes)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", nargs="?", help="profile ID or path to a profile JSON; defaults to all bundled profiles")
    args = parser.parse_args()
    if args.profile:
        path = Path(args.profile)
        paths = [path if path.suffix == ".json" else PROFILES / (args.profile + ".json")]
    else:
        paths = sorted(PROFILES.glob("*.json"))
    try:
        for path in paths:
            print(json.dumps(describe(path), ensure_ascii=False))
    except (OSError, KeyError, ValueError, ET.ParseError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
