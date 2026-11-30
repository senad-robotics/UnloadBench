# Copyright 2026 The UnloadBench Authors
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Run a policy on a fixed FANUC M-20iD/35 workcell and write an unranked development ledger."""
import argparse
from importlib import import_module
from importlib.metadata import version
import json
import math
from pathlib import Path
import time

from .world import STEP, Workcell


def _save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def evaluate(scene, policy, policy_name, frames=False):
    if scene.get("task") not in ("A","B") or not scene.get("boxes"):
        raise ValueError("scene requires task A or B and a nonempty boxes array")
    if scene.get("robot", "ub_mobile_m20") != "ub_mobile_m20":
        raise ValueError("the development workcell supports only the fixed FANUC M-20iD/35 arm")
    if len({b["id"] for b in scene["boxes"]}) != len(scene["boxes"]):
        raise ValueError("carton ids must be unique")
    world = Workcell(scene, record_frames=frames)
    try:
        world.begin()
        n_items = len(scene["boxes"])
        limit = math.ceil(1.5*min(n_items,40))
        actions, decision_s = [], 0.0
        end = "attempt_budget"
        for i in range(limit):
            observation = world.observe(limit-i)
            before = time.perf_counter()
            action = policy(observation)
            decision_s += time.perf_counter()-before
            if not isinstance(action, dict):
                raise ValueError("policy must return an action object")
            if action.get("type") == "stop":
                end = "agent_stop"
                break
            if action.get("type") != "pick":
                raise ValueError("action.type must be pick or stop")
            outcome = world.pick(action["point"])
            actions.append(dict(point=action["point"], outcome=outcome, time_s=world.steps*STEP))
            if len(world.delivered()) >= min(n_items,40):
                end = "workload_complete"
                break
        delivered = world.delivered()
        valid = world.unwanted_penetration < .02
        ledger = dict(scene=scene["scene"], task=scene["task"], tier=scene["tier"],
                      horizon=40, items=n_items, delivered=len(delivered), disturbed=len(world.disturbed),
                      damaged=len(world.damaged), duration_s=world.steps*STEP, decision_s=decision_s,
                      valid=valid, attempts=len(actions), end_reason=end, agent=policy_name, ranked=False,
                      simulator="PyBullet "+version("pybullet"), track="public_development",
                      audit={"max_arm_fixture_penetration_m":world.unwanted_penetration},
                      delivered_ids=sorted(world.boxes[i] for i in delivered),
                      disturbed_ids=sorted(world.boxes[i] for i in world.disturbed),
                      damaged_ids=sorted(world.boxes[i] for i in world.damaged), actions=actions)
        if "seed" in scene:
            ledger["seed"] = scene["seed"]
        if "provenance" in scene:
            ledger["scene_provenance"] = scene["provenance"]
        if frames and world.frames[-1]["time_s"] != ledger["duration_s"]:
            world.frame()
        replay = dict(schema_version=1, scene=scene, policy=policy_name, frames=world.frames, episode=ledger)
        return ledger,replay
    finally:
        world.close()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, required=True)
    parser.add_argument("--policy", default="devsim.policies:pick", help="importable module:function")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--replay", type=Path)
    args=parser.parse_args(argv)
    scene=json.loads(args.scene.read_text(encoding="utf-8-sig"))
    module, name=args.policy.split(":",1)
    policy=getattr(import_module(module),name)
    ledger,replay=evaluate(scene, policy, args.policy, bool(args.replay))
    _save(args.out, ledger)
    if args.replay:
        _save(args.replay,replay)
    print(f"{ledger['scene']}: {ledger['delivered']}/{ledger['items']} delivered; "
          f"{ledger['attempts']} attempts; {ledger['duration_s']:.2f} simulated seconds; valid={ledger['valid']}")


if __name__ == "__main__":
    main()
