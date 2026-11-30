# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Exercise the policy wire protocol with small synthetic truck and pallet observations."""
import json
import subprocess
import threading
from concurrent.futures import Future, TimeoutError as FutureTimeoutError

import numpy as np

from .protocol import MAX_REPLY_BYTES, encode, parse_reply


def fixture(task, rgb):
    """A single flat visible face. The scene and feedback exist only for the interface check."""
    rows, cols = np.indices((18, 24))
    truck = task == "A"
    camera = "mast_rgbd" if truck else "overhead_rgbd"
    if truck:
        origin, axes = [-0.6, -0.3, 0.64], [[0, 0, 1], [-1, 0, 0], [0, -1, 0]]
    else:
        origin, axes = [0.32, -0.21, 2.45], [[1, 0, 0], [0, -1, 0], [0, 0, -1]]
    # Reconstruct the image from camera axes, so depth and world points agree pixel by pixel.
    focal = 200.0
    rays = np.stack([(cols + 0.5 - 12) / focal, (rows + 0.5 - 9) / focal, np.ones_like(rows)], axis=-1)
    depth = np.full(rows.shape, 2.0, dtype=np.float32)
    points = (np.asarray(origin) + (rays * depth[..., None]) @ np.asarray(axes).T).astype(np.float32)
    depth[0, 0] = np.nan
    points[0, 0] = np.nan
    fov = np.degrees(2 * np.arctan(np.array([12, 9]) / focal)).tolist()
    frame = {"points": points, "depth": depth, "pose": np.array([*origin, 0., 0., 0.]),
             "R": np.array(axes, dtype=float), "fov": fov, "t": 0., "fresh": True, "own": np.zeros(rows.shape, dtype=bool)}
    if rgb:
        frame["rgb"] = np.full((*depth.shape, 3), (132, 91, 61), dtype=np.uint8)
    task_name = "A_container_unloading" if truck else "B_pallet_depalletizing"
    sensor = {"name": camera, "kind": "rgbd", "mount": "base", "px": [24, 18], "fov_deg": fov}
    plugin = {"name": "ub_mobile_m710" if truck else "ub_cell_r2000", "sensors": [sensor],
              "end_effector": {"zones": [{"name": "z0", "cups": [[0, 0]]}]}}
    meta = {"task": task_name, "plugin": plugin, "seed": 17, "workload": 1, "horizon": 2,
            "carrier": {"kind": "container" if truck else "pallet", "length": 5.9 if truck else 1.2,
                        "width": 2.4 if truck else 1., "height": 2.4, "door_width": 2.4 if truck else 1., "door_height": 2.4},
            "skus": [{"kind": "box", "size": [0.24, 0.18, 0.2], "count": 1}]}
    proprio = {"q": np.zeros(6), "base": np.zeros(3), "vacuum": {"z0": 0.}, "sealed": {"z0": 0},
               "tool": np.array([0., 0., 1., 1., 0., 0., 0.]), "wrench": np.zeros(6), "t": 0.}
    return meta, {"sensors": {camera: frame}, "proprio": proprio}


def check(command, task, rgb, timeout):
    """Start a fresh process and exercise a real request/reply exchange with a per-call deadline."""
    meta, observation = fixture(task, rgb)
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
        def call(request_id, op, data):
            answer = Future()
            line = json.dumps({"id": request_id, "op": op, "data": encode(data)}, allow_nan=False).encode() + b"\n"
            def exchange():
                try:
                    process.stdin.write(line)
                    process.stdin.flush()
                    reply = process.stdout.readline(MAX_REPLY_BYTES + 1)
                    answer.set_result(parse_reply(reply, request_id, op))
                except Exception as exc:
                    answer.set_exception(exc)
            threading.Thread(target=exchange, daemon=True).start()
            try:
                return answer.result(timeout=timeout)
            except FutureTimeoutError as exc:
                raise ValueError(f"{op} timed out after {timeout:g} seconds") from exc
        try:
            call(1, "reset", meta)
            action = call(2, "act", observation)
            feedback = {"status": "done", "reason": action.get("reason", "no_pickable")}
            if action["type"] == "pick":
                feedback = {"status": "placed", "stage": "release", "sealed": 1, "attempt": 1}
            elif action["type"] == "look":
                feedback = {"status": "looked"}
            elif action["type"] in ("low_level", "chunk"):
                feedback = {"attempt": 0, "carrying": False, "contact": False}
                if action["type"] == "chunk":
                    feedback["ran"] = len(action["actions"])
            claim = call(3, "on_result", feedback)
            call(4, "close", None)
            process.stdin.close()
            if process.wait(timeout=timeout) != 0:
                raise ValueError("policy exited unsuccessfully")
            return {"task": task, "action": action["type"], "claim": claim}
        finally:
            if process.poll() is None:
                process.kill()
