# Copyright 2026 The UnloadBench Authors
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""A small, fixed-base PyBullet workcell. Every moving object uses rigid-body dynamics."""
from __future__ import annotations

import math
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import pybullet
from pybullet_utils.bullet_client import BulletClient

ROOT = Path(__file__).resolve().parents[1]
STEP = 1 / 240
PAD_LENGTH = 0.12
HOME = (0.74, -0.12, 0.90)
GRID = 64
PAD_XML = """<robot>
<link name="dev_pad"><inertial><mass value="0.15"/><inertia ixx="0.0002" iyy="0.0002" izz="0.0002" ixy="0" ixz="0" iyz="0"/></inertial>
<collision><geometry><cylinder radius=".03" length=".12"/></geometry></collision><visual><geometry><cylinder radius=".03" length=".12"/></geometry></visual></link>
<joint name="dev_pad_mount" type="fixed"><parent link="flange"/><child link="dev_pad"/><origin xyz=".06 0 0" rpy="0 1.5707963267948966 0"/></joint>
</robot>"""


def _pad_urdf(destination):
    source = ROOT / "robots/models/fanuc_m20id35/m20id35.urdf"
    tree = ET.parse(source)
    for mesh in tree.iter("mesh"):
        mesh.set("filename", str((source.parent / mesh.attrib["filename"]).resolve()))
    tree.getroot().extend(ET.fromstring(PAD_XML))
    tree.write(destination, encoding="utf-8", xml_declaration=True)


def _inside(xy, area, margin=0):
    return all(abs(v - c) <= s / 2 - margin + 1e-6
               for v, c, s in zip(xy, area["center_xy"], area["size_xy"]))


class Workcell:
    def __init__(self, scene, record_frames=False):
        self.scene = scene
        self.p = BulletClient(connection_mode=pybullet.DIRECT)
        self.tmp = TemporaryDirectory()
        self.record_frames = record_frames
        self.frames = []
        self.boxes, self.start = {}, {}
        self.held = None
        self.disturbed, self.damaged = set(), set()
        self.unwanted_penetration = 0.0
        self.steps = 0
        self.ready = False
        try:
            self._build()
        except Exception:
            self.close()
            raise

    def close(self):
        self.p.disconnect()
        self.tmp.cleanup()

    def _box(self, center, size, mass, rgba, quat=(0, 0, 0, 1)):
        p = self.p
        half = [v/2 for v in size]
        collision = p.createCollisionShape(p.GEOM_BOX, halfExtents=half)
        visual = p.createVisualShape(p.GEOM_BOX, halfExtents=half, rgbaColor=rgba)
        return p.createMultiBody(mass, collision, visual, center, quat)

    def _platform(self, region, color):
        z = region["surface_z"]
        return self._box([*region["center_xy"], z/2], [*region["size_xy"], z], 0, color)

    def _build(self):
        p, scene = self.p, self.scene
        p.setPhysicsEngineParameter(fixedTimeStep=STEP, numSolverIterations=80, deterministicOverlappingPairs=1)
        p.setGravity(0, 0, -9.81)
        self.floor = self._box([0, 0, -.055], [5, 5, .1], 0, [.3,.3,.3,1])
        self.source = self._platform(scene["source"], [.37,.33,.30,1])
        self.destination = self._platform(scene["destination"], [.18,.40,.53,1])
        model_path = Path(self.tmp.name) / "m20_with_pad.urdf"
        _pad_urdf(model_path)
        self.robot = p.loadURDF(str(model_path), useFixedBase=True, flags=p.URDF_IGNORE_VISUAL_SHAPES)
        self.joints = []
        names = {}
        for index in range(p.getNumJoints(self.robot)):
            info = p.getJointInfo(self.robot, index)
            names[info[12].decode()] = index
            if info[2] == p.JOINT_REVOLUTE:
                self.joints.append(index)
        self.flange, self.pad = names["flange"], names["dev_pad"]
        self.orientation = p.getQuaternionFromEuler([0, math.pi/2, 0])
        for joint, angle in zip(self.joints, self._ik(HOME)):
            p.resetJointState(self.robot, joint, angle)
        self._command(self._ik(HOME))
        for box in scene["boxes"]:
            uid = self._box(box["center"], box["size"], box["mass"], [.78,.48,.23,1], box.get("orientation_xyzw", [0,0,0,1]))
            self.boxes[uid] = box["id"]
            p.changeDynamics(uid, -1, lateralFriction=box.get("friction", .7), restitution=0.0)
        self.advance(240)
        for uid in self.boxes:
            self.start[uid] = p.getBasePositionAndOrientation(uid)[0]
        self.steps = 0
        self.ready = True
        self.frame()

    def _ik(self, tip):
        flange = [tip[0], tip[1], tip[2] + PAD_LENGTH]
        return self.p.calculateInverseKinematics(self.robot, self.flange, flange, self.orientation,
                                                  maxNumIterations=90, residualThreshold=.0001)

    def _command(self, angles):
        self.p.setJointMotorControlArray(self.robot, self.joints, self.p.POSITION_CONTROL,
                                         targetPositions=angles, forces=[2200,2600,2300,380,320,220],
                                         positionGains=[.22]*6, velocityGains=[1]*6)

    def tip(self):
        pos, orientation = self.p.getLinkState(self.robot, self.flange, computeForwardKinematics=True)[4:6]
        return self.p.multiplyTransforms(pos, orientation, [PAD_LENGTH,0,0], [0,0,0,1])[0]

    def joints_rad(self):
        return [v[0] for v in self.p.getJointStates(self.robot, self.joints)]

    def frame(self):
        if not self.record_frames:
            return
        boxes = []
        for uid, name in self.boxes.items():
            center, quat = self.p.getBasePositionAndOrientation(uid)
            boxes.append(dict(id=name, center=center, orientation_xyzw=quat))
        link_states = self.p.getLinkStates(self.robot, self.joints, computeForwardKinematics=True)
        self.frames.append(dict(time_s=self.steps*STEP, joints_rad=self.joints_rad(),
                                link_poses=[state[4:6] for state in link_states], tool_xyz=self.tip(), boxes=boxes))

    def advance(self, steps):
        for _ in range(steps):
            self.p.stepSimulation()
            self.steps += 1
            if self.ready and self.steps % 8 == 0:
                self._audit()
            if self.ready and self.steps % 24 == 0:
                self.frame()

    def _audit(self):
        p = self.p
        for contact in p.getContactPoints(bodyA=self.robot):
            other = contact[2]
            if other in (self.source, self.destination, self.floor) and contact[3] in self.joints+[self.pad]:
                self.unwanted_penetration = max(self.unwanted_penetration, -contact[8])
            if other in self.boxes and -contact[8] > .02:
                self.damaged.add(other)
        for uid, start in self.start.items():
            pos, quat = p.getBasePositionAndOrientation(uid)
            if not all(map(math.isfinite, (*pos,*quat))):
                raise RuntimeError("nonfinite state from physics solver")
            if uid not in self.handled:
                if math.dist(start, pos) > .05:
                    self.disturbed.add(uid)
                if pos[2] < start[2] - .15:
                    self.damaged.add(uid)
            up = p.getMatrixFromQuaternion(quat)[8]
            if up < math.cos(math.radians(30)):
                self.damaged.add(uid)

    def move(self, target, speed=.70):
        start = self.tip()
        segments = max(1, math.ceil(math.dist(start, target) / (speed*STEP*4)))
        for i in range(1, segments+1):
            point = [a+(b-a)*i/segments for a,b in zip(start,target)]
            self._command(self._ik(point))
            self.advance(4)
        self.advance(20)

    def observe(self, left):
        source = self.scene["source"]
        cx,cy = source["center_xy"]
        sx,sy = source["size_xy"]
        scan_top = self.clearance + .30
        rays = [(cx+((ix+.5)/GRID-.5)*sx, cy+((iy+.5)/GRID-.5)*sy, scan_top)
                for ix in range(GRID) for iy in range(GRID)]
        results = self.p.rayTestBatch(rays, [(x,y,.001) for x,y,_ in rays], numThreads=1)
        # A first return is sensor geometry. The policy receives no simulator object or class IDs.
        points = [r[3] for r in results if r[0] >= 0]
        observation = dict(schema_version=1, task=self.scene["task"], points=points, source=deepcopy(source),
                           destination=deepcopy(self.scene["destination"]), joints=self.joints_rad(), attempts_left=left)
        if "seed" in self.scene:
            observation["seed"] = self.scene["seed"]
        return observation

    def _seal(self):
        p = self.p
        for contact in p.getContactPoints(bodyA=self.robot, linkIndexA=self.pad):
            uid = contact[2]
            if uid not in self.boxes or contact[9] < .01 or contact[7][2] < .80:
                continue
            if not _inside(contact[6][:2], self.scene["source"]):
                continue
            # Only the physical bottom face of the cup may seal.
            if abs(contact[5][2] - self.tip()[2]) > .009:
                continue
            pad = p.getLinkState(self.robot, self.pad)[:2]
            inv = p.invertTransform(*pad)
            offset, rotation = p.multiplyTransforms(*inv, *p.getBasePositionAndOrientation(uid))
            self.held = p.createConstraint(self.robot, self.pad, uid, -1, p.JOINT_FIXED, [0,0,0], offset,
                                           [0,0,0], parentFrameOrientation=rotation)
            p.changeConstraint(self.held, maxForce=500)
            self.handled.add(uid)
            return uid
        return None

    def delivered(self):
        result = set()
        area = self.scene["destination"]
        for uid in self.boxes:
            lo,hi = self.p.getAABB(uid)
            vel, spin = self.p.getBaseVelocity(uid)
            if _inside(lo[:2],area) and _inside(hi[:2],area) and lo[2] >= area["surface_z"]-.012 and math.hypot(*vel) < .05 and math.hypot(*spin) < .35:
                if self.p.getContactPoints(bodyA=uid, bodyB=self.destination):
                    result.add(uid)
        return result

    def pick(self, point):
        if len(point) != 3 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in point):
            raise ValueError("pick.point must be three finite world coordinates, in metres")
        x,y,z = point
        if not _inside([x,y],self.scene["source"]) or not self.scene["source"]["surface_z"]-.01 <= z < self.clearance:
            return "outside_pick_region"
        self.move([x,y,self.clearance])
        self.move([x,y,z-.003], speed=.45)
        uid = self._seal()
        self.move([x,y,self.clearance], speed=.55)
        if uid is None:
            self.move(HOME)
            return "no_contact"
        area = self.scene["destination"]
        cx,cy = area["center_xy"]
        lo, hi = self.p.getAABB(uid)
        width = hi[0] - lo[0]
        thickness = self.tip()[2] - lo[2]
        slot = len(self.delivered()) % 2
        spacing = min(area["size_xy"][0]*.23, max(0, (area["size_xy"][0]-width)/2-.04))
        dx = spacing*(-1 if slot == 0 else 1)
        self.move([cx+dx,cy,self.clearance])
        self.move([cx+dx,cy,area["surface_z"]+thickness+.04], speed=.45)
        self.p.removeConstraint(self.held)
        self.held = None
        self.advance(64)
        self.move([cx+dx,cy,self.clearance])
        self.move(HOME)
        self.advance(120)
        return "delivered" if uid in self.delivered() else "released_outside_or_unsettled"

    def begin(self):
        self.handled = set()
        self.clearance = max(.76, max(self.p.getAABB(uid)[1][2] for uid in self.boxes)+.22)
