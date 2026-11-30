# Robot profiles

English · [简体中文](README.zh-CN.md) · [Project overview](../README.md) · [Baselines](../baselines/README.md)

Each profile names the robot's task families, arm URDF, base and tool frames, base type, end effector, place target, and sensor names and mounts. Model files include the arm's kinematics, visual meshes and collision meshes. Cell descriptors describe the benchmark mounting and sensor setup. The included arm URDFs can be loaded in a URDF-compatible viewer.

```sh
python -m robots.inspect_model
python -m robots.inspect_model ub_mobile_m710
```

The inspector loads each file, verifies that its base and tool frames exist, checks each mesh reference, and lists the actuated joints. Import `robots.inspect_model.load_profile(path)` to obtain the profile dictionary and its resolved URDF path. Run from the source checkout. These reduced profiles describe the open interface. They omit closed-loop controller tuning and full-cell simulation dynamics.

| Profile | Arm | Task family |
| --- | --- | --- |
| [ub_mobile_m710](profiles/ub_mobile_m710.json) | FANUC M-710iD/70 | A, main |
| [ub_cell_r2000](profiles/ub_cell_r2000.json) | FANUC R-2000iC/165F | B, main |
| [ub_mobile_m20](profiles/ub_mobile_m20.json) | FANUC M-20iD/35 | A and B, extension |
| [ub_mobile_crx30](profiles/ub_mobile_crx30.json) | FANUC CRX-30iA | A and B, extension |

Each model directory contains FANUC's Apache 2.0 license and an UnloadBench modification notice. [Upstream FANUC descriptions](https://github.com/FANUC-CORPORATION/fanuc_description) · [Package notices](../NOTICE)

## Provenance

| Files | Source and changes |
| --- | --- |
| `profiles/ub_mobile_m710.json`, `profiles/ub_cell_r2000.json`, `profiles/ub_mobile_m20.json`, `profiles/ub_mobile_crx30.json` | Selected public arm and sensor identifiers from the four corresponding UnloadBench v1.7.0 robot configurations. Profiles use a new JSON format and updated relative asset paths. |
| `models/fanuc_m710id70/`, `models/fanuc_r2000ic165f/`, `models/fanuc_m20id35/`, `models/fanuc_crx30ia/` | The expanded URDFs, referenced visual/collision meshes, licenses and modification notices from the corresponding UnloadBench v1.7.0 FANUC descriptions. Each directory's NOTICE documents its upstream source and edits. These assets retain Apache 2.0. |
| `inspect_model.py`, `__init__.py` | Profile loading, mesh/frame validation, CLI and package marker written for this distribution. |

The team's inspection tools use PolyForm Noncommercial 1.0.0. The new profile JSON files and this document use CC BY-NC 4.0. The third-party FANUC arm descriptions and meshes retain Apache 2.0. [Package terms](../LICENSE)

The sensor records include the original mount-relative position and orientation, model and available lens, range, timing and stereo geometry. For RGB-D sensors, `px` is width and height, `fov_deg` is horizontal and vertical field of view in degrees, `range` and `baseline` use metres, and time fields use seconds.
