# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
import argparse
import json
import math
import subprocess

from .check import check


def main():
    parser = argparse.ArgumentParser(description="Check a local UnloadBench policy using synthetic sensor frames.")
    commands = parser.add_subparsers(dest="subcommand", required=True)
    smoke = commands.add_parser("check", help="check a policy process or container")
    smoke.add_argument("--task", choices=["A", "B", "both"], default="both")
    smoke.add_argument("--rgb", action="store_true", help="include a registered RGB image")
    smoke.add_argument("--timeout", type=float, default=60., help="seconds per protocol call")
    smoke.add_argument("command", nargs=argparse.REMAINDER, help="-- followed by the policy launch command")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command or not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("supply a positive timeout and a policy command after --")
    try:
        tasks = ("A", "B") if args.task == "both" else (args.task,)
        results = [check(command, task, args.rgb, args.timeout) for task in tasks]
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"Policy check failed: {exc}\n")
    print(json.dumps({"check": "passed", "fixtures": results}))


if __name__ == "__main__":
    main()
