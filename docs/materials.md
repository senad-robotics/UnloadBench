# Rendering with the material pack

[简体中文](materials.zh-CN.md) · [Project overview](../README.md) · [Scene geometry](scenes.md)

The optional material pack adds carton markings, kraft fibres, parcel labels, tote lids, painted steel and worn floors to the test geometry. The authors baked 206 PNG maps from the procedural appearance model used in UnloadBench 1.7.0. Every printed label and surface pattern in this pack is synthetic. [Download materials.zip](https://github.com/senad-robotics/UnloadBench/releases/download/v1.7.0/materials.zip) · [Download scenes.json.gz](https://github.com/senad-robotics/UnloadBench/releases/download/v1.7.0/scenes.json.gz)

## Render a scene

Save both downloads in the repository root and run these commands with Python 3.10 or later.

```sh
python -m pip install numpy Pillow
python -m zipfile -e materials.zip materials
python -m scene_tools --data scenes.json.gz render truck-0001 --materials materials --out renders/truck
python -m scene_tools --data scenes.json.gz export pallet-0001 --materials materials --out pallet.usda
```

The ZIP is 738,757,063 bytes. Its SHA-256 is `06a7862808705690053cb2f5934db002d74970eb0d82a3de74f532740e1d543f`.

Open `renders/truck/rgb.png` for the CPU preview. The same folder contains depth in metres (`depth.npy`), a 16-bit depth image in millimetres (`depth.png`), and `camera.json`. Open `pallet.usda` in a USD viewer that supports textured materials. Keep the extracted maps at the paths referenced by the stage.

## Map the textures

The archive’s `manifest.json` lists each PNG, dimensions, and SHA-256. Each cargo variant has a pair of 3072 × 1024 maps. The three square panels, read left to right, correspond to the two local X faces (front/back), Y faces (sides) and Z faces (top/bottom). Read albedo as sRGB and normals as linear tangent-space data. With local face coordinates in [0, 1], the atlas coordinate is `u = (panel + u_face) / 3`, with panel 0, 1 or 2. Use the same UVs for both maps.

| Material | Pack paths | Reference assignment |
| --- | --- | --- |
| Cartons | `cargo/carton/00-albedo.png` through variant 47 | Standard cartons. Tubes use the first carton albedo. |
| Express parcels | `cargo/express/00-albedo.png` through variant 31 | Box width and height both below 0.30 m. |
| Polybags and totes | `cargo/bag/` (12 pairs), `cargo/tote/` (6 pairs) | Match the recorded kind or appearance family. The tote top has a moulded lid. |
| Carrier walls | `environment/wall-albedo.png`, `wall-ribbing-normal.png`, `wall-corrugation-normal.png` | Use the fine ribbing for the painted steel wall, tiled once per ⅓ m. Coarse corrugation is an alternative. |
| Floor and conveyor | `environment/floor-{albedo,normal}.png`, `equipment/belt-{u,v}-{albedo,normal}.png` | The reference floor tile spans 3 m. Choose the belt pair matching its running direction in UV space. |
| Safety markings | `equipment/hazard-stripes-albedo.png` | Yellow and black diagonal stripes. |

For each cargo family, select the zero-based variant by taking `appearance.seed` modulo the number of variants. Normal files use the same stem and the suffix `-normal.png`. The reference shader uses roughness 0.90 for cardboard, 0.45 for bags and totes, and normal strength 0.70 for cargo.

## Reference lighting and cameras

The scene’s `lighting` field selects the following relative light intensities in the Isaac Sim reference renderer. In a truck, daylight enters through a door-sized area light outside the opening. Enabled ceiling strips run along both roof edges. A dome supplies soft sky light. The robot’s work lights travel with its base. Pallet cells use neutral overhead lamps.

| Preset | Daylight | Dome | Truck ceiling strips |
| --- | ---: | ---: | ---: |
| `dock_standard` | 1.00 | 1.00 | 0 |
| `interior_led` | 0.70 | 0.70 | 1.00 |
| `dim_interior` | 0.45 | 0.45 | 0.35 |
| `door_backlight` | 3.00 | 0.60 | 0 |
| `low_light` | 0.25 | 0.25 | 0 |

These are the reference robot camera settings. Field of view is horizontal. The M-710iD/70 also carries a top-mounted lidar. The profiles give each sensor’s mounting pose and acquisition parameters. [Truck robot profile](../robots/profiles/ub_mobile_m710.json) · [Pallet cell profile](../robots/profiles/ub_cell_r2000.json)

| Task and camera | Resolution | Field of view | Modelled depth range |
| --- | ---: | ---: | ---: |
| Truck mast | 1200 × 1000 | 53.1° | 1.2–3.5 m |
| Truck wrist | 1280 × 800 | 90° | 0.26–3.0 m |
| Truck front and front corners | 1280 × 800 | 90° | 0.25–6.0 m |
| Pallet overhead | 1280 × 960 | 60° | 0.8–4.5 m |

The RTX camera path uses histogram autoexposure, then mild optical blur, vignetting and gain-dependent noise. The reference depth model includes range limits, occlusion and material-dependent dropouts. The CPU preview uses its own 640 × 480 inspection camera, simplified lighting and ideal geometric depth. The three Isaac Sim reference images on the project site show the full rendering setup.

## Preparation, optional assets and terms

The material pack was baked afresh for this download with the UnloadBench 1.7.0 generator, seed 7 and 1024 pixels per cargo face. The bake used Python 3.10.12, NumPy 1.26.4, Pillow 9.0.1 and DejaVu Sans on Ubuntu 22.04. The original renderer’s lid treatment was baked into both maps for each tote. The published reference runtime used Isaac Sim 6.1.0. Shader implementations, lighting, camera pose, post-processing and renderer versions affect the images.

For a warehouse background in Isaac Sim, obtain NVIDIA’s Full Warehouse separately through the Content Browser. Its asset path is `/Isaac/Environments/Simple_Warehouse/full_warehouse.usd`. Import it as visual scenery with its own asset terms. The material pack contains only the generated textures. SCD contributes carton layout annotations to the relevant test scenes. [NVIDIA environment assets](https://docs.isaacsim.omniverse.nvidia.com/latest/assets/usd_assets_environments.html) · [Scene sources and terms](scenes.md)

Copyright 2026 The UnloadBench Authors. The team-owned baked material pack is offered for noncommercial research only. Redistribution of the pack or its texture maps, including repackaged copies, requires prior written permission from the rights holder. Existing valid grants for earlier copies continue to apply. The archive includes the full asset notice in `TERMS.txt`.
