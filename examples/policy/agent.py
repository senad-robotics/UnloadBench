# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""A closed-loop example using the public depth baseline and the official policy interface."""
import numpy as np

from baselines.depth_pick import detect_faces, select_target
from unloadbench_policy.server import serve


class DepthPolicy:
    def reset(self, meta):
        self.task = meta["task"][0]
        self.carrier = meta["carrier"]
        self.last_point = None
        self.failed_points = []

    def act(self, observation):
        camera = "mast_rgbd" if self.task == "A" else "overhead_rgbd"
        frame = observation["sensors"].get(camera)
        if frame is None:
            return {"type": "done", "reason": "no_view"}
        points = frame["points"]
        usable = np.isfinite(points).all(axis=-1)
        if frame.get("own") is not None:
            usable &= ~frame["own"]
        width = self.carrier["width"]
        faces = detect_faces(points[usable], self.task, width, self.carrier["height"],
                             observation["proprio"]["base"][0], (0, self.carrier["length"]), (-width / 2, width / 2))
        remaining = [face for face in faces if all(np.linalg.norm(np.asarray(face.point) - p) > 0.05
                                                    for p in self.failed_points)]
        target = select_target(remaining, self.task)
        if target["action"] != "pick":
            return {"type": "done", "reason": "no_pickable"}
        self.last_point = np.asarray(target["point_m"])
        return {"type": "pick", "face_point": target["point_m"], "face_normal": target["normal"]}

    def on_result(self, info):
        if info.get("status") == "placed":
            self.failed_points.clear()
            return True
        if self.last_point is not None:
            self.failed_points.append(self.last_point)
        return False


if __name__ == "__main__":
    serve(DepthPolicy())
