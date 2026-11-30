# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Run a Python policy as the entry point of its own container."""
import json
import os
import sys
import traceback

from .protocol import MAX_REPLY_BYTES, MAX_REQUEST_BYTES, decode, validate_action


def serve(policy):
    """Call reset(meta), act(observation) and optional on_result(info) on one policy instance."""
    # Reserve the original stdout for the protocol, including when a dependency prints via C stdio.
    sys.stdout.flush()
    with os.fdopen(os.dup(sys.stdout.fileno()), "wb") as replies:
        os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
        while True:
            line = sys.stdin.buffer.readline(MAX_REQUEST_BYTES + 1)
            if not line:
                return
            request_id = None
            try:
                if not line.endswith(b"\n") or len(line) > MAX_REQUEST_BYTES:
                    raise ValueError("incomplete or oversized request")
                request = json.loads(line)
                request_id = request["id"]
                op, data = request["op"], decode(request["data"])
                if op == "act":
                    result = validate_action(policy.act(data))
                elif op == "reset":
                    policy.reset(data)
                    result = None
                elif op == "on_result":
                    callback = getattr(policy, "on_result", None)
                    result = callback(data) if callback else None
                    if result is not None and type(result) is not bool:
                        raise ValueError("on_result must return a boolean or None")
                elif op == "close":
                    result = None
                else:
                    raise ValueError("unknown operation")
                reply = json.dumps({"id": request_id, "result": result}, allow_nan=False, separators=(",", ":")).encode() + b"\n"
                if len(reply) > MAX_REPLY_BYTES:
                    raise ValueError("reply exceeds 256 KiB")
            except Exception as exc:
                traceback.print_exc(file=sys.stderr)
                reply = json.dumps({"id": request_id, "error": str(exc)[:256]}).encode() + b"\n"
                replies.write(reply)
                replies.flush()
                return
            replies.write(reply)
            replies.flush()
            if op == "close":
                return
