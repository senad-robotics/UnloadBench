# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Wire values and action validation for the v1 policy protocol."""
import base64
import json
import math

import numpy as np


MAX_REPLY_BYTES = 256 * 1024  # Includes the final newline.
MAX_REQUEST_BYTES = 256 * 1024 * 1024
DTYPES = {"|b1", "|i1", "|u1", "<i2", "<i4", "<i8", "<u2", "<u4", "<u8", "<f2", "<f4", "<f8"}


def encode(value):
    """Preserve observation array shapes, dtypes, and missing returns on the wire."""
    if isinstance(value, np.ndarray):
        dtype = value.dtype.newbyteorder("<")
        if dtype.str not in DTYPES:
            raise ValueError(f"unsupported sensor array dtype {dtype}")
        raw = value.astype(dtype, copy=False).tobytes(order="C")
        return {"dtype": dtype.str, "shape": list(value.shape), "data": base64.b64encode(raw).decode("ascii")}
    if isinstance(value, np.generic):
        return encode(value.item())
    if isinstance(value, dict):
        if not all(isinstance(key, str) for key in value):
            raise ValueError("wire object keys must be strings")
        return {key: encode(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [encode(item) for item in value]
    if type(value) in (int, bool, str) or value is None or (type(value) is float and math.isfinite(value)):
        return value
    raise ValueError(f"unsupported wire value of type {type(value).__name__}")


def decode(value):
    """Decode input from the evaluator into dictionaries and read-only NumPy arrays."""
    if isinstance(value, list):
        return [decode(item) for item in value]
    if not isinstance(value, dict):
        return value
    if set(value) == {"dtype", "shape", "data"}:
        shape = value["shape"]
        if value["dtype"] not in DTYPES or not isinstance(shape, list) or len(shape) > 8:
            raise ValueError("invalid sensor array dtype or shape")
        if not all(type(dim) is int and 0 <= dim <= MAX_REQUEST_BYTES for dim in shape):
            raise ValueError("invalid sensor array dimension")
        dtype = np.dtype(value["dtype"])
        raw = base64.b64decode(value["data"], validate=True)
        if math.prod(shape) * dtype.itemsize != len(raw):
            raise ValueError("sensor array byte length disagrees with shape")
        return np.frombuffer(raw, dtype=dtype).reshape(shape)
    return {key: decode(item) for key, item in value.items()}


def _finite(value):
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _coordinate(value):
    return _finite(value) and abs(value) <= 1000


def _extent(value):
    return _finite(value) and 0 <= value <= 20


def _vector(size):
    return lambda value: isinstance(value, list) and len(value) == size and all(_coordinate(i) for i in value)


def _optional(check):
    return lambda value: value is None or check(value)


def _name(value):
    return isinstance(value, str) and 0 < len(value) <= 256


def _bool(value):
    return type(value) is bool


def _index(value):
    return type(value) is int and 0 <= value <= 2**31 - 1


def _direction(value):
    return _vector(3)(value) and math.isclose(math.hypot(*value), 1, abs_tol=0.01)


def _quaternion(value):
    return _vector(4)(value) and math.isclose(math.hypot(*value), 1, abs_tol=0.01)


_PICK = {
    "face_point": _vector(3), "face_normal": _direction,
    "tool_quat": _optional(_quaternion), "zones": _optional(lambda v: isinstance(v, list) and all(_name(i) for i in v)),
    "long_axis": _optional(_direction), "cup_mode": lambda v: v in ("zones", "face"),
    "declared_target": _optional(_index), "pad_up": _optional(_bool),
    "forks": _bool, "weigh": _bool, "watch": _bool, "pad_shift": _optional(_vector(3)),
    "depth": _extent, "face_h": _extent, "face_w": _extent, "load_h": _extent, "load_w": _extent,
    "clear_z": _coordinate, "weigh_min": lambda v: _coordinate(v) and v >= 0, "base_limit_x": _coordinate, "stand_off": _extent,
}
_LOOK = {"target": _vector(3), "height": lambda v: _extent(v) and v > 0, "drive_x": _optional(_coordinate),
         "lift_z": _optional(_coordinate), "base_limit_x": _coordinate}
_LOW = {
    "q_target": _optional(_vector(6)), "base_target": _optional(_vector(3)),
    "ee_target": _optional(lambda v: _vector(7)(v) and _quaternion(v[3:])),
    "vacuum": lambda v: isinstance(v, dict) and all(_name(k) and _bool(b) for k, b in v.items()),
    "dt": lambda v: _finite(v) and 0 < v <= 1, "claim": _bool, "stand_off": _extent,
    "cups": _optional(lambda v: isinstance(v, list) and all(_index(i) for i in v)),
}
_FIELDS = {"pick": _PICK, "look": _LOOK, "low_level": _LOW, "done": {"reason": _name}}
_REQUIRED = {"pick": {"face_point", "face_normal"}, "look": {"target"}}


def validate_action(action):
    """Check an untrusted JSON action before constructing simulator action objects."""
    if not isinstance(action, dict) or not isinstance(action.get("type"), str):
        raise ValueError("action requires a string type")
    kind = action["type"]
    if kind == "chunk":
        steps = action.get("actions")
        if set(action) != {"type", "actions"} or not isinstance(steps, list) or not 1 <= len(steps) <= 256:
            raise ValueError("chunk requires 1 to 256 low_level actions")
        for step in steps:
            if not isinstance(step, dict) or step.get("type") != "low_level":
                raise ValueError("chunk accepts only low_level actions")
            validate_action(step)
        return action
    if kind not in _FIELDS:
        raise ValueError(f"unknown action type {kind!r}")
    if missing := _REQUIRED.get(kind, set()) - action.keys():
        raise ValueError(f"{kind} requires {', '.join(sorted(missing))}")
    for key, value in action.items():
        if key == "type":
            continue
        if key not in _FIELDS[kind] or not _FIELDS[kind][key](value):
            raise ValueError(f"invalid {kind} field {key!r}")
    return action


def parse_reply(line, request_id, op):
    """Read one bounded, matching JSON reply. Only act returns an action."""
    if not line.endswith(b"\n") or len(line) > MAX_REPLY_BYTES:
        raise ValueError("policy reply is incomplete or exceeds 256 KiB")
    def unique_fields(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate field in policy reply")
        return result
    try:
        reply = json.loads(line.decode("utf-8"), object_pairs_hook=unique_fields)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("invalid policy reply encoding or nesting") from exc
    if not isinstance(reply, dict) or type(reply.get("id")) is not int or reply["id"] != request_id:
        raise ValueError("policy reply has the wrong request ID")
    if set(reply) == {"id", "error"} and isinstance(reply["error"], str):
        raise ValueError(f"policy reported an error: {reply['error'][:256]}")
    if set(reply) != {"id", "result"}:
        raise ValueError("expected a policy result")
    result = reply["result"]
    if op == "act":
        return validate_action(result)
    if result is not None and not (op == "on_result" and type(result) is bool):
        raise ValueError(f"invalid {op} reply")
    return result
