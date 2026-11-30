# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
import json
import sys
import unittest

try:
    import numpy as np
except ImportError:
    np = None

if np is not None:
    from examples.policy.agent import DepthPolicy
    from unloadbench_policy.check import check, fixture
    from unloadbench_policy.protocol import MAX_REPLY_BYTES, decode, encode, parse_reply, validate_action


@unittest.skipUnless(np is not None, "install the policy extra to exercise the policy protocol")
class PolicyTests(unittest.TestCase):
    def test_wire_preserves_missing_depth_rgb_and_noncontiguous_big_endian_arrays(self):
        array = np.array([[0.1, 1.], [np.nan, 3.]], dtype=">f4")[:, ::-1]
        encoded = encode({"depth": array, "rgb": np.zeros((2, 2, 3), np.uint8), "fresh": np.bool_(True)})
        self.assertEqual(encoded["depth"]["dtype"], "<f4")
        decoded = decode(json.loads(json.dumps(encoded, allow_nan=False)))
        np.testing.assert_equal(decoded["depth"], array)
        self.assertEqual(decoded["rgb"].dtype, np.uint8)
        self.assertIs(decoded["fresh"], True)
        with self.assertRaises(ValueError):
            decode({**encoded["depth"], "shape": [4, 2]})
        with self.assertRaises(ValueError):
            encode(np.array([object()]))

    def test_example_uses_feedback_and_resets_between_episodes(self):
        policy = DepthPolicy()
        for task in ("A", "B"):
            meta, observation = fixture(task, rgb=False)
            policy.reset(meta)
            action = policy.act(observation)
            self.assertEqual(validate_action(action)["type"], "pick")
            self.assertFalse(policy.on_result({"status": "no_seal"}))
            self.assertEqual(policy.act(observation)["type"], "done")

    def test_sample_worker_subprocess(self):
        for task, rgb in (("A", False), ("B", True)):
            row = check([sys.executable, "-m", "examples.policy.agent"], task, rgb, timeout=15)
            self.assertEqual(row, {"task": task, "action": "pick", "claim": True})

    def test_control_modes(self):
        actions = [{"type": "look", "target": [0, 1, 2]}, {"type": "done"},
                   {"type": "chunk", "actions": [{"type": "low_level", "q_target": [0] * 6,
                                                  "base_target": [0, 0, 0], "vacuum": {"z0": True}, "dt": .1}]},
                   {"type": "low_level", "ee_target": [0, 0, 1, 1, 0, 0, 0], "cups": [0, 1]}]
        for action in actions:
            line = (json.dumps({"id": 2, "result": action}) + "\n").encode()
            self.assertEqual(parse_reply(line, 2, "act"), action)

    def test_malformed_actions_and_mismatched_replies(self):
        for action in ({"type": "pick", "face_normal": [1, 0, 0]},
                       {"type": "pick", "face_point": [0] * 3, "face_normal": [0] * 3},
                       {"type": "low_level", "q_target": [float("nan")] * 6},
                       {"type": "low_level", "ee_target": [0] * 7},
                       {"type": "low_level", "dt": 1e308}, {"type": "look", "target": [True] * 3},
                       {"type": "look", "target": [1e308] * 3}, {"type": "done", "scene": "other"},
                       {"type": "chunk", "actions": []}, {"type": "chunk", "actions": [{"type": "done"}]},
                       {"type": "chunk", "actions": [{"type": "low_level"}] * 257}):
            with self.assertRaises(ValueError):
                validate_action(action)
        for line in (b'{"id":false,"result":null}\n', b'{"id":2,"result":null}\n',
                     b'{"id":1,"result":true}\n', b'{"id":1,"id":1,"result":null}\n',
                     b'{"id":1,"result":null}', b'{"id":1,"result":null,"extra":1}\n',
                     b' ' * MAX_REPLY_BYTES + b'\n'):
            with self.assertRaises(ValueError):
                parse_reply(line, 1, "reset")
        self.assertIs(parse_reply(b'{"id":3,"result":false}\n', 3, "on_result"), False)


if __name__ == "__main__":
    unittest.main()
