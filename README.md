# UnloadBench

**How much cargo can a robot unload, and what happens to the stack it leaves behind?** UnloadBench evaluates truck unloading and pallet depalletizing in closed-loop simulation. The robot acts on its own sensors. The benchmark verifies deliveries, tracks cargo movement and damage, and audits the robot's motion.

[Paper (PDF)](https://senad-robotics.github.io/UnloadBench/paper/UnloadBench.pdf) · [Project website](https://senad-robotics.github.io/UnloadBench/) · [Project film (2:31)](https://senad-robotics.github.io/UnloadBench/#video) · [Test scene guide](docs/scenes.md) · [Scoring guide](docs/scoring.md) · [Baselines](baselines/README.md) · [Robot profiles](robots/README.md)

![Isaac Sim reference render of a suction-equipped robot facing a wall of cartons at the open door of a truck.](docs/assets/dock.webp)

*Task A from the dock, rendered in NVIDIA Isaac Sim. The [mast camera](docs/assets/mast.webp) shows the same load from the robot's viewpoint.*

## Updates

- **2026-12-04** The paper and the project film are updated to the partner's real-data collection: 1,000 site photographs and 100 h of worker video. The robot gallery adds the SENAD iLoabot-M.
- **2026-12-03** Pull requests are open. We maintain UnloadBench for the long term and keep updating the benchmark, its tools and its documentation. [How to contribute](CONTRIBUTING.md)
- **2026-12-01** The paper is on arXiv: [2612.02100](https://arxiv.org/abs/2612.02100).
- **2026-11-29** First public release.

## What you can run

| Component | Input | Output |
| --- | --- | --- |
| [Official policy interface](docs/submissions.md) | Your containerized policy, running on observations from the evaluator | A local interface check and a route to request an audited run on the paper’s benchmark |
| [Scene tools](docs/scenes.md) | A local copy of the test scene geometry archive | A list of scenes, geometry views, or a USDA file for a selected scene |
| [CPU development simulator](#run-a-development-episode) | A bundled truck or pallet example and a Python policy | A physically simulated episode record, motion replay, and local scores |
| [Offline evaluator](docs/scoring.md) | Episode records from your own simulator or evaluation system, with an optional manifest | Per-episode, per-tier, per-task and overall UBS and effective cases per hour |
| [Depth pick baseline](baselines/depth_pick.py) | World-frame sensor points from the truck or pallet | A candidate suction point and surface normal |
| [LeRobot ACT adapter](baselines/lerobot_act.py) | A local ACT checkpoint and matching camera/state observations | A sequence of predicted actions |
| [Four robot profiles](robots/README.md) | A bundled profile or your own profile JSON | Resolved FANUC arm URDF, visual and collision geometry, and joint names |

## Compare your policy with the paper

Start with the example depth policy, then plug in your model and request an evaluation by container image digest. The project runs the policy on the main-track M-710iD/70 truck unloader and R-2000iC/165F pallet cell with the same workload and audit used for the paper. The interface also accepts low-level joint and gripper commands from end-to-end policies. [Policy submission guide](docs/submissions.md) · [Published results and comparison conditions](docs/paper-comparison.md)

## Explore the 1,000 test scenes

The test set contains **500 truck and container unloading scenes** (task A) and **500 pallet depalletizing scenes** (task B). Each task has 125 scenes in each of four difficulty tiers. Of the 1,000 layouts, 817 were generated procedurally and 183 were reconstructed from SCD carton annotations. The geometry archive covers the test split only.

Explore each load in isometric or top view in the catalog, or download all 1,000 geometries into the repository root. The optional material pack supplies baked colour and normal maps for textured views. [Browse all scenes](https://senad-robotics.github.io/UnloadBench/catalog.html) · [Download scenes.json.gz](https://github.com/senad-robotics/UnloadBench/releases/download/v1.7.0/scenes.json.gz) · [Download materials.zip](https://github.com/senad-robotics/UnloadBench/releases/download/v1.7.0/materials.zip) · [Scene guide](docs/scenes.md) · [Material guide](docs/materials.md)

With Python 3.10 or later, install the rendering dependencies, then list three truck scenes, render one truck scene, and export one pallet scene to USD.

```sh
python -m pip install numpy Pillow
python -m scene_tools --data scenes.json.gz list --task truck --limit 3
python -m scene_tools --data scenes.json.gz render truck-0001 --out renders/truck
python -m scene_tools --data scenes.json.gz export pallet-0001 --out pallet.usda
```

In the full Isaac Sim evaluation, task A uses a mobile FANUC M-710iD/70 unloader. Task B uses a FANUC R-2000iC/165F pallet cell. The M-20iD/35 and CRX-30iA profiles support both tasks as extensions.

## Run a development episode

The CPU development simulator uses PyBullet, a fixed-base FANUC M-20iD/35 and an overhead depth camera. It advances rigid-body dynamics and measures where cargo lands. The two bundled example scenes let you compare policies locally. Official evaluation uses the Isaac Sim protocol and its motion and cargo audits.

### 1. Load a public scene

From this checkout, use a Python 3.10 environment on Linux x86-64 and install the development dependencies. Each scene defines a source area, cartons, and a destination zone. Inspect or edit a copy of the [truck scene](examples/scenes/truck.json) or [pallet scene](examples/scenes/pallet.json).

```sh
python -m pip install -r devsim/requirements.txt
```

### 2. Choose a policy

The [bundled policy](devsim/policies.py) is ready to run. To try your own rule, save the following as `my_policy.py` in the repository root. This example uses the bundled target selector and stops if it would pick within 3 cm of the source boundary.

```python
from devsim.policies import pick as reference_pick

def pick(observation):
    action = reference_pick(observation)
    if action["type"] == "pick":
        x, y = action["point"][:2]
        cx, cy = observation["source"]["center_xy"]
        width, depth = observation["source"]["size_xy"]
        if abs(x - cx) > width / 2 - 0.03 or abs(y - cy) > depth / 2 - 0.03:
            return {"type": "stop"}
    return action
```

The runner calls the policy again after each attempt with observed world-frame points in metres, workspace bounds, joint positions, and the remaining attempt budget. A policy returns `{"type": "pick", "point": [x, y, z]}` or `{"type": "stop"}`. Select the example above with `--policy my_policy:pick`.

### 3. Simulate both tasks

Run the reference policy on both scenes. The arm moves under joint control, suction requires contact, and the evaluator checks the cargo position in the destination zone. Use a fresh output folder when comparing policies.

```sh
python -m devsim.run --scene examples/scenes/truck.json --policy devsim.policies:pick --out runs/ep_truck.json --replay runs/truck-replay.json
python -m devsim.run --scene examples/scenes/pallet.json --policy devsim.policies:pick --out runs/ep_pallet.json --replay runs/pallet-replay.json
```

### 4. Inspect the motion

Build a self-contained replay from a recorded trajectory and open `runs/truck.html` in a browser. Use `pallet.json` and `pallet-replay.json` to inspect the pallet episode.

```sh
python -m devsim.replay --scene examples/scenes/truck.json --replay runs/truck-replay.json --out runs/truck.html
```

### 5. Score the recorded episodes

```sh
python -m unloadbench score runs --manifest examples/scenes/manifest.json
```

The scorer reads the generated `ep_*.json` files and reports overall and per-task UBS and eCPH. The manifest keeps both expected scenes in the denominator if an episode is missing. [Metric definitions and record format](docs/scoring.md)

## Score two sample episodes

Run from this checkout with Python 3.10 or later. The evaluator uses the Python standard library.

```sh
python -m unloadbench score examples/episodes.json --manifest examples/manifest.json
```

The two **synthetic** records give **75.0 UBS** and **210.0 eCPH** overall. The truck example delivers six of eight items with one damaged carton, earning 50 UBS. The pallet example earns 100. Each task family contributes equally. To install the `unloadbench` command, run `python -m pip install .`. [Input format and worked calculation](docs/scoring.md)

For your own runs, UBS credits verified deliveries and deducts for disturbed or damaged items. eCPH accounts for simulated robot time, cleanup and manual completion. You supply the episode evidence and validity verdict. The scorer computes metrics from those records. Official rankings require a separate audited evaluation.

## Run a baseline or inspect an arm

The depth baseline segments observed surfaces and selects a pick. In a truck it chooses the highest face in the front layer. On a pallet it chooses the highest surface. These examples use a synthetic point cloud and run on a CPU.

```sh
python -m pip install numpy
python -m baselines.depth_pick --task A --example
python -m baselines.depth_pick --task B --example
python -m robots.inspect_model ub_mobile_m710
```

For task A the example returns `point_m = [1.4, -0.3, 0.64]` with outward normal `[-1, 0, 0]`. Replace `--example` with `--points your_cloud.csv` for measured points in metres. The model inspector checks six actuated joints and 14 referenced mesh files for the M-710iD/70.

For a learned baseline, the ACT adapter uses LeRobot 0.4.4 to apply your checkpoint's preprocessor, policy and postprocessor to one observation. Supply matching weights and an NPZ with the feature keys from your checkpoint. [Installation, command and observation example](baselines/README.md#running-an-act-checkpoint)

## Contributing

We maintain UnloadBench for the long term and keep updating the benchmark, its tools and its documentation. Pull requests are welcome. [How to contribute](CONTRIBUTING.md)

## Release scope and attribution

This checkout includes tools for the test geometry archive, the CPU simulator and its two examples, the replay tool, the offline scorer, synthetic scoring records, baseline inference code, and arm models. The project maintains the full Isaac Sim evaluation pipeline, official motion planner, training data and policy weights separately. The three reference images were rendered in Isaac Sim.

- **Project code.** The team's evaluator, baseline adapters and robot inspection tools in this distribution are licensed under PolyForm Noncommercial 1.0.0. Commercial use of this version requires separate permission from the rights holder. Existing license grants for earlier versions continue to apply. [Package terms](LICENSE) · [Notices](NOTICE) · [Baseline provenance](baselines/README.md#provenance) · [Profile provenance](robots/README.md#provenance)
- **FANUC arm descriptions and meshes** retain the Apache License 2.0. Each model directory includes FANUC's license and a notice describing the UnloadBench modifications. [Robot models](robots/README.md)
- **New documentation, synthetic example records and robot profile JSON files** are licensed under CC BY-NC 4.0. The reference renders are credited to the UnloadBench Authors under CC BY 4.0. The Barlow web font has its own license. [Example attribution](examples/NOTICE.md) · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) · [Render license](https://creativecommons.org/licenses/by/4.0/) · [Font license](docs/assets/FONT-LICENSE.txt)
- **Download terms.** The 817 project-generated scenes in this download and the newly baked material pack are for noncommercial research. Redistribution requires the rights holder’s prior written permission. The 183 SCD-derived scenes retain CC BY-NC-SA 4.0, including redistribution under its conditions. Prior valid grants remain in effect. [Scene terms and attribution](docs/scenes.md) · [Material terms](docs/materials.md)
