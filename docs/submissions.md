# Evaluate your policy on UnloadBench

[简体中文](submissions.zh-CN.md) · [Paper comparison](paper-comparison.md) · [Project overview](../README.md)

Package your policy as a Linux x86-64 container. On a scheduled evaluation, the project runs a fresh copy for every episode. The policy receives camera, lidar and robot measurements, then returns its next action. The private Isaac Sim evaluator executes the action, checks delivery and damage, and audits the trajectory. To compare with the paper’s main table, request the same task families, main-track robots and 40-item workload cap across the 1,000 test scenes. [Published comparison and metrics](paper-comparison.md)

## 1. Run a policy locally

From the source checkout with Python 3.10 or newer, install the policy interface and run the included depth policy. It segments observed carton surfaces, chooses a suction point and changes its choice after a failed pick. The check starts separate processes for the truck and pallet fixtures and exercises reset, action, feedback and close.

```sh
python -m pip install ".[policy]"
python -m unloadbench_policy check -- python -m examples.policy.agent
python -m unloadbench_policy check --rgb -- python -m examples.policy.agent
```

The example reports `"check": "passed"` and a `pick` on each fixture. The fixtures contain one small synthetic camera frame (18 × 24 pixels), minimal robot metadata and synthetic executor feedback. This checks the wire interface. Real camera layouts, action timing and scores come from the evaluation run. Use `--task A` or `--task B` before `--` for a single-family policy. [Example policy](../examples/policy/agent.py) · [Public robot and sensor profiles](../robots/README.md)

## 2. Connect your method

Implement `reset(meta)`, `act(observation)` and optionally `on_result(info)` on a Python object. Call `unloadbench_policy.server.serve(your_policy)` in your entry point. Load weights once per process and reset recurrent state on each reset. Write logs to stderr. Reserve stdout for protocol replies, including during imports and startup.

| Callback | Available data or return value |
| --- | --- |
| `reset(meta)` | Task name, carrier dimensions in metres, robot plugin as dictionaries, attempt budget `horizon`, workload, policy RNG seed and shipment SKU types, sizes and counts. Robot metadata includes joint/base configuration, gripper zones and sensors. |
| `act(observation)` | `sensors[name]` and `proprio`. Camera streams carry float32 depth (H × W, optical-axis metres, NaN for missing), world points (H × W × 3), camera pose, rotation `R`, field of view in degrees, capture time `t`, `fresh`, the robot-pixel mask `own` and optional registered uint8 RGB (H × W × 3). Lidar streams have world points (N × 3), pose and time. A wrist camera can appear after a look action. |
| `observation["proprio"]` | Six measured joint angles `q` (rad), base `[x,y,lift]` (m), tool `[x,y,z,qw,qx,qy,qz]` in world coordinates, per-zone vacuum (kPa) and sealed-cup counts, six-axis wrench in the tool frame (N, N·m), simulator time in seconds. |
| `on_result(info)` | Feedback depends on the action. A pick can report status, stage, sealed count and attempt number. Low-level control can report contact, protective stops or IK failure. Return `true` to claim delivery, or `false` / `null` to make no claim. The evaluator independently verifies delivery. |

Return one of the following JSON objects from `act`. Numeric action arrays use lists. The full field definitions and validation rules are in the [public protocol module](../unloadbench_policy/protocol.py).

| Type | Example or meaning |
| --- | --- |
| `pick` | `{"type":"pick","face_point":[1.2,0.1,0.7],"face_normal":[-1,0,0]}`. The official executor plans from a world-frame point in metres and an outward unit normal. Optional hints include face dimensions, vacuum zones, pad orientation and fork use. |
| `look` | `{"type":"look","target":[0.6,0.1,0.5],"height":0.8}` requests another viewpoint. |
| `low_level` | `{"type":"low_level","ee_target":[1.2,0.1,0.7,1,0,0,0],"vacuum":{"z0":true},"dt":0.1}`. Supply a world tool pose or six absolute joint targets `q_target`. Optional `base_target` has three coordinates. Use actual zone names from the plugin. |
| `chunk` | `{"type":"chunk","actions":[{"type":"low_level","q_target":[0,0,0,0,0,0],"dt":0.1}]}`. Return 1–256 low-level commands. Feedback includes `ran`, since stops can cut a chunk short. |
| `done` | `{"type":"done","reason":"no_pickable"}` ends the episode. |

For a learned controller, map the selected camera images and proprioception to the checkpoint’s saved feature keys and preprocessing. Convert its output back to physical units, resolve joint order and gripper zones against the robot profile, and return the resulting actions. For example, a model that predicts six absolute joint positions in radians and a gripper command at 10 Hz can return one `low_level` action per prediction step inside a `chunk`. Request rendered RGB in the issue if the model consumes colour. The local ACT inference example documents checkpoint preprocessing. [LeRobot adapter](../baselines/README.md#running-an-act-checkpoint)

## 3. Build and check the image

The example Dockerfile uses the repository root as its build context. Replace the example policy with your entry point and include your inference dependencies and licensed weights in the image. Test offline under an unprivileged user with a read-only root filesystem. Podman commands below target Linux x86-64.

```sh
podman build --platform linux/amd64 -f examples/policy/Dockerfile -t localhost/unloadbench-policy:check .
python -m unloadbench_policy check --rgb -- podman run --rm -i --pull=never --network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges --user 65534:65534 --tmpfs /tmp localhost/unloadbench-policy:check
```

Policy inference uses CPU on the default worker. The evaluator can render RGB on an RTX GPU while the policy runs on CPU. If your model needs GPU inference, include its VRAM and runtime requirements when arranging the run. The image receives no credentials, host directories or network access. [Example Dockerfile](../examples/policy/Dockerfile)

## 4. Request the official evaluation

Open an evaluation request with the method name and revision, container image reference pinned by registry digest (`registry/owner/policy@sha256:…`), task scope, control level, camera requirements and hardware needs. Obtain the digest from the registry after pushing your image. For a proprietary model, use the form to arrange private transfer and keep weights, access tokens and registry credentials out of the public issue. A maintainer confirms access, runner capacity and scope before scheduling. The issue is the intake channel. [Open an evaluation request](https://github.com/senad-robotics/UnloadBench/issues/new?template=evaluation-request.yml)

For a paper comparison, check the returned report’s evaluated image digest, robot, task, workload, audit status and scene coverage. Compare per-family UBS and eCPH on the matched cohort. Local fixture checks, PyBullet episodes and scores computed from author-supplied records serve development purposes. [Paper comparison](paper-comparison.md) · [Score definitions](scoring.md)

## Wire format for other languages

The evaluator writes UTF-8 JSON Lines to stdin. Send exactly one newline-terminated reply to stdout and flush. IDs start at 1 for each process. An episode exchanges `reset`, then repeated `act` and `on_result`, then `close`. A compact example of the termination exchange follows.

```json
{"id":8,"op":"close","data":null}
{"id":8,"result":null}
```

Each request has `id`, `op`, `data`. Reset data is the metadata object, act data is the observation object, on_result data is the feedback object and close data is null. Replies have the matching integer ID and `result`. Return null for reset and close. A policy can report a failure with `{"id":2,"error":"missing camera"}`.

Array-valued input uses `{"dtype":"<f4","shape":[18,24],"data":"…"}` with base64-encoded, C-order, little-endian bytes. Common dtypes are `<f4` for depth and points, `|u1` for RGB and `|b1` for masks. Array encoding preserves NaNs in sensor data. Action values must be finite JSON numbers. The wire validator accepts coordinates and joint targets with absolute value ≤1,000, physical extents ≤20 m, unit normals, axes and quaternions within 0.01 of unit length, and low-level durations in (0, 1] s. Omit unused fields to obtain simulator defaults. Requests are capped at 256 MiB and replies at 256 KiB, including the newline.
