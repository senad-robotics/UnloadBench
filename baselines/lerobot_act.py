# SPDX-FileCopyrightText: 2026 The UnloadBench Authors
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Run the ACT inference path from the UnloadBench LeRobot worker on one local observation."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys


def read_observation(path, features, device):
    import numpy as np
    import torch

    batch = {}
    with np.load(path, allow_pickle=False) as arrays:
        for key, feature in features.items():
            if key not in arrays:
                raise ValueError(f"observation is missing {key}")
            data = arrays[key]
            if feature.type.value == "VISUAL":
                channels, height, width = feature.shape
                if data.shape != (height, width, channels) or data.dtype != np.uint8:
                    raise ValueError(f"{key} must be uint8 HWC with shape {(height, width, channels)}")
                data = np.moveaxis(data, -1, 0).astype(np.float32) / 255.0
            else:
                if data.shape != tuple(feature.shape) or not np.isfinite(data).all():
                    raise ValueError(f"{key} must have shape {feature.shape} and finite numeric values")
                data = data.astype(np.float32)
            batch[key] = torch.from_numpy(np.ascontiguousarray(data)).unsqueeze(0).to(device)
    return batch


def infer(checkpoint, observation, device):
    """Apply the checkpoint's saved transforms before and after ACT inference."""
    import torch
    from lerobot.configs.policies import PreTrainedConfig
    from lerobot.policies.factory import get_policy_class, make_pre_post_processors

    cfg = PreTrainedConfig.from_pretrained(checkpoint, local_files_only=True)
    if cfg.type != "act":
        raise ValueError(f"expected an ACT checkpoint, got {cfg.type!r}")
    cfg.device = device
    policy = get_policy_class(cfg.type).from_pretrained(checkpoint, config=cfg, local_files_only=True)
    policy.to(device).eval()
    preprocess, postprocess = make_pre_post_processors(
        cfg, pretrained_path=checkpoint, preprocessor_overrides={"device_processor": {"device": device}}
    )
    batch = read_observation(observation, cfg.input_features, device)
    policy.reset()
    with torch.inference_mode():
        chunk = postprocess(policy.predict_action_chunk(preprocess(batch)))
    return chunk[0].float().cpu().tolist()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True, help="local ACT pretrained_model directory")
    parser.add_argument("--observation", type=Path, required=True, help="NPZ keyed by checkpoint feature names")
    parser.add_argument("--device", default="cpu", help="PyTorch device, e.g. cpu or cuda")
    args = parser.parse_args()
    if not (args.checkpoint / "config.json").is_file() or not args.observation.is_file():
        parser.error("supply a local checkpoint directory containing config.json and an observation NPZ")
    try:
        with redirect_stdout(sys.stderr):
            actions = infer(args.checkpoint, args.observation, args.device)
        print(json.dumps({"actions": actions}, allow_nan=False))
    except (OSError, ImportError, KeyError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
