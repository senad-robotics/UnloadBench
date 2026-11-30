[English](README.md) | [简体中文](README.zh-CN.md)

# UnloadBench

**How much cargo can a robot unload, and what happens to the stack it leaves behind?** UnloadBench evaluates truck unloading and pallet depalletizing in closed-loop simulation. The robot acts on its own sensors. The benchmark verifies deliveries, tracks cargo movement and damage, and audits the robot's motion.

[Project website](https://senad-robotics.github.io/UnloadBench/?lang=en) · [Scoring guide](docs/scoring.md) · [Baselines](baselines/README.md) · [Robot profiles](robots/README.md)

![Isaac Sim reference render of a suction-equipped robot facing a wall of cartons at the open door of a truck.](docs/assets/dock.webp)

*Task A from the dock, rendered in NVIDIA Isaac Sim. The [mast camera](docs/assets/mast.webp) shows the same load from the robot's viewpoint.*

## What you can run

| Component | Input | Output |
| --- | --- | --- |
| [Offline evaluator](docs/scoring.md) | Episode records from your own simulator or evaluation system, with an optional manifest | Per-episode, per-tier, per-task and overall UBS and effective cases per hour |
| [Depth pick baseline](baselines/depth_pick.py) | World-frame sensor points from the truck or pallet | A candidate suction point and surface normal |
| [LeRobot ACT adapter](baselines/lerobot_act.py) | A local ACT checkpoint and matching camera/state observations | A sequence of predicted actions |
| [Four robot profiles](robots/README.md) | A bundled profile or your own profile JSON | Resolved FANUC arm URDF, visual and collision geometry, and joint names |

The full benchmark defines **1,000 frozen simulated test scenes** across two task families and four difficulty tiers. Task A uses a mobile FANUC M-710iD/70 unloader for trucks and containers. Task B uses a FANUC R-2000iC/165F pallet cell. The M-20iD/35 and CRX-30iA profiles support both tasks as extensions.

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

## Release scope and attribution

This distribution includes the offline scorer, synthetic examples, baseline inference code and public arm models. The full simulator, official motion planner, held-out scenes, training data and policy weights are outside this distribution. The reference renders depict simulated scenes. The sample scores illustrate arithmetic and carry no claim of measured robot performance.

- **Project code.** The team's evaluator, baseline adapters and robot inspection tools in this distribution are licensed under PolyForm Noncommercial 1.0.0. Commercial use of this version requires separate permission from the rights holder. Existing license grants for earlier versions continue to apply. [Package terms](LICENSE) · [Notices](NOTICE) · [Baseline provenance](baselines/README.md#provenance) · [Profile provenance](robots/README.md#provenance)
- **FANUC arm descriptions and meshes** retain the Apache License 2.0. Each model directory includes FANUC's license and a notice describing the UnloadBench modifications. [Robot models](robots/README.md)
- **New documentation, synthetic example records and robot profile JSON files** are licensed under CC BY-NC 4.0. The reference renders are credited to the UnloadBench Authors under CC BY 4.0. The Barlow web font has its own license. [Example attribution](examples/NOTICE.md) · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) · [Render license](https://creativecommons.org/licenses/by/4.0/) · [Font license](docs/assets/FONT-LICENSE.txt)
- The full benchmark uses some carton layouts derived from SCD annotations. The source photographs and those derived layouts are outside this distribution.
