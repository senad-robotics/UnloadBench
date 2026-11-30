# Baselines

English · [简体中文](README.zh-CN.md) · [Project overview](../README.md) · [Robot profiles](../robots/README.md)

The depth baseline proposes one suction target for an observed load. It implements the UnloadBench v1.7.0 world-frame point-cloud rules. For a truck, it bins the scene by lateral position and height, keeps the closest surface per cell and selects the highest face in the front 5 cm layer. For a pallet, it bins by floor position, keeps the highest surface in each cell and selects the highest face. A connected, approximately rectangular patch in the depth grid is one candidate. These paths use NumPy and work on a CPU.

```sh
python -m pip install numpy
python -m baselines.depth_pick --task A --example
python -m baselines.depth_pick --task B --example
python -m baselines.depth_pick --task A --points my_sensor_points.csv --base-x 0.0 --width 2.4 --height 2.4
```

Run from the source checkout. For measured input, pass a headerless CSV with x, y, z in metres, one observed point per row. Transform observations into a common world frame first. The truck extends in +x, its centerline is at y=0, and +z is up. For pallets, set the workspace bounds with `--x-range MIN MAX --y-range MIN MAX`. The result contains a point and outward normal, or `no_target` when the depth data yields no suitable patch. Use your own simulator or controller for motion and delivery verification.

## Running an ACT checkpoint

This adapter uses the ACT (Action Chunking Transformer) prediction path from the UnloadBench v1.7.0 LeRobot inference worker. It loads the policy and its saved pre/post-processors, applies them to one observation and returns a chunk of actions in the checkpoint's action space. Use a separate environment compatible with LeRobot 0.4.4, a local `pretrained_model` folder with weights and saved processors, and an observation encoded the same way as in training.

```sh
python -m pip install "lerobot==0.4.4"
python -m baselines.lerobot_act --checkpoint /path/to/pretrained_model --observation observation.npz --device cpu
```

To write an observation from your own camera and state arrays:

```python
import numpy as np

np.savez("observation.npz", **{
    "observation.state": measured_state,             # one numeric vector, without a batch dimension
    "observation.images.mast_rgbd": encoded_image,   # H x W x C, uint8
})
```

Use the exact feature keys, shapes, camera order, state fields and image encoding in your checkpoint's `config.json`. Where the policy was trained on depth encoded as an image, supply that encoding. The output JSON contains `actions` with shape `[steps, action_dimension]`. Weights, training data and physical execution are supplied by the user. [LeRobot 0.4.4 processor documentation](https://huggingface.co/docs/lerobot/v0.4.4/en/introduction_processors)

## Provenance

| File | Source and changes |
| --- | --- |
| `depth_pick.py` | Implements the grid-based `wall_faces` and `top_faces` perception algorithms and the `front_top` and `topdown` selection rules described in the UnloadBench v1.7.0 reference perception module. The common projection and connected-patch routines, CSV/CLI interface and two procedural example surfaces were written for this package. |
| `lerobot_act.py` | Adapts the checkpoint loading, observation tensor conversion, pre/post-processing and action-chunk prediction of the ACT path in the UnloadBench v1.7.0 LeRobot worker. The NPZ reader, validation and single-observation CLI were written for this package. Hugging Face LeRobot is installed separately under its upstream license. |
| `__init__.py` | Package marker written for this distribution. |

The team's baseline code in this distribution uses PolyForm Noncommercial 1.0.0. This document uses CC BY-NC 4.0. The earlier v1.7.0 source package identified its project code as Apache 2.0. Existing grants remain applicable to code received under that license. See the [package terms](../LICENSE) and [notices](../NOTICE).
