# Copyright 2026 The UnloadBench Authors.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Inspect, render or export the supplied UnloadBench scene archive."""
import argparse
import gzip
import json
from pathlib import Path

FAMILIES = {"truck": "A_container_unloading", "pallet": "B_pallet_depalletizing"}


def load_archive(path):
    with gzip.open(path, "rt", encoding="utf-8") as file:
        records = json.load(file)["scenes"]
    if not isinstance(records, list) or not records:
        raise ValueError("expected a nonempty scenes array")
    ids = [record["id"] for record in records]
    if len(set(ids)) != len(ids):
        raise ValueError("the archive contains duplicate scene IDs")
    return records


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, type=Path, help="path to scenes.json.gz")
    actions = parser.add_subparsers(dest="action", required=True)
    listing = actions.add_parser("list", help="list scene IDs, tiers, item counts and origins")
    manifest = actions.add_parser("manifest", help="write a manifest for the offline scorer")
    for cmd in (listing, manifest):
        cmd.add_argument("--task", choices=FAMILIES, help="select one task family")
        cmd.add_argument("--tier", type=int, choices=range(4), help="select one difficulty tier")
    listing.add_argument("--limit", type=int, help="maximum number of rows to display")
    manifest.add_argument("--out", required=True, type=Path)
    for name, description in (("render", "write RGB and metric depth images"), ("export", "write a standalone USDA stage")):
        cmd = actions.add_parser(name, help=description)
        cmd.add_argument("--materials", type=Path, help="directory with extracted research textures")
        cmd.add_argument("scene", help="scene ID shown by list")
        cmd.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        records = load_archive(args.data)
        if args.action in ("list", "manifest"):
            selected = [s for s in records if (args.task is None or s["task"] == FAMILIES[args.task])
                        and (args.tier is None or s["tier"] == args.tier)]
            if args.action == "list":
                if args.limit is not None and args.limit < 0:
                    raise ValueError("--limit must be zero or greater")
                print("scene\ttask\ttier\titems\tsource")
                for s in selected[:args.limit]:
                    print(s["id"], s["task"], s["tier"], len(s["cargo"]), s["source"]["kind"], sep="\t")
            else:
                rows = [{"scene":s["id"], "task":s["task"], "tier":s["tier"], "items":len(s["cargo"])} for s in selected]
                if not rows:
                    raise ValueError("no matching scenes")
                args.out.parent.mkdir(parents=True, exist_ok=True)
                args.out.write_text(json.dumps({"scenes":rows}, indent=2)+"\n", encoding="utf-8")
                print(f"Wrote {len(rows)} entries to {args.out}")
            return
        scene = next((s for s in records if s["id"] == args.scene), None)
        if scene is None:
            raise ValueError(f"unknown scene {args.scene!r}; use the list command")
        if args.action == "export":
            if args.out.suffix.lower() != ".usda":
                raise ValueError("choose a .usda output file")
            from .usd import export_usd
            args.out.parent.mkdir(parents=True, exist_ok=True)
            export_usd(scene, args.out, materials=args.materials)
        else:
            from .render import render_scene
            args.out.mkdir(parents=True, exist_ok=True)
            render_scene(scene, args.out, materials=args.materials)
        print(args.out)
    except (OSError, ImportError, KeyError, TypeError, ValueError, EOFError) as e:
        parser.exit(2, f"{parser.prog}: {e}\n")


if __name__ == "__main__":
    main()
