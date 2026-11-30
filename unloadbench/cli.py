# Copyright 2026 The UnloadBench Authors.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Score saved UnloadBench episode JSONs on the CPU."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .scoring import ITEM_CAP, score_run


def _load(path, field):
    if path.is_dir():
        if field != "episodes":
            raise ValueError("manifest must be a JSON file")
        files = sorted(path.glob("ep_*.json"))
        return [row for file in files for row in _load(file, field)]
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(data, dict):
        if field in data:
            data = data[field]
        elif field == "episodes":
            data = [data]
    if not isinstance(data, list):
        raise ValueError(f"{path} must contain a list or an object with a {field!r} list")
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(prog="unloadbench", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    score = commands.add_parser("score", help="score episode records for one method")
    score.add_argument("records", type=Path, help="JSON file or directory of ep_*.json files")
    score.add_argument("--manifest", type=Path, help="JSON list of expected scenes or object with a scenes list")
    score.add_argument("--horizon", type=int, default=ITEM_CAP, help="workload cap of the evaluated track (default 40)")
    args = parser.parse_args(argv)
    try:
        manifest = _load(args.manifest, "scenes") if args.manifest else None
        result = score_run(_load(args.records, "episodes"), manifest, args.horizon)
    except (KeyError, ValueError, OSError) as exc:
        parser.exit(2, f"unloadbench: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0
