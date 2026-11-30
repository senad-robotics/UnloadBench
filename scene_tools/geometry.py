# SPDX-FileCopyrightText: 2026 The UnloadBench Authors
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Geometry in metres. X points into the carrier, Y to the left and Z up."""
from dataclasses import dataclass, field
from functools import lru_cache
from math import cos, radians, sin, tan
from pathlib import Path

import numpy as np


IDENTITY = (1., 0., 0., 0.)
DECK_HEIGHT = 0.144

# Issued clutter records specify a kind and floor location. These dimensions
# describe the simple solid used to visualize each kind in the portable scene.
CLUTTER = {
    "slip_sheet": ((1.1, .9, .003), (.59, .46, .31)),
    "strap": ((1.8, .016, .0015), (.16, .25, .34)),
    "dunnage_bag": ((.8, .5, .05), (.83, .73, .53)),
    "loose_wrap": ((.45, .35, .06), (.73, .78, .80)),
}

# Daylight, ambient light, ceiling light, and illuminant tint for the preview.
LIGHTING = {
    "dock_standard": (1., 1., 0., (.92, .96, 1.)),
    "interior_led": (.7, .7, 1., (.92, .96, 1.)),
    "dim_interior": (.45, .45, .35, (1., .88, .72)),
    "door_backlight": (3., .6, 0., (1., .96, .90)),
    "low_light": (.25, .25, 0., (1., .90, .78)),
}


@dataclass(frozen=True)
class Texture:
    name: str
    albedo: Path
    normal: Path | None


def texture_for(body, materials):
    """Select the published texture pair for this object."""
    if materials is None:
        return None
    root = Path(materials)
    if body.group == "Cargo":
        family = body.appearance.get("family")
        if body.kind == "tube":
            family, index = "carton", 0
        else:
            if body.kind == "polybag" or family == "polybag":
                family = "bag"
            elif body.kind == "tote" or family == "tote":
                family = "tote"
            else:
                family = "express" if max(body.size[1:]) < .30 else "carton"
            counts = {"carton": 48, "express": 32, "bag": 12, "tote": 6}
            index = int(body.appearance.get("seed", body.cargo_id)) % counts[family]
        name = f"{family}_{index:02d}"
        base = root/"cargo"/family/f"{index:02d}"
        albedo = base.with_name(base.name+"-albedo.png")
        normal = base.with_name(base.name+"-normal.png") if body.kind != "tube" else None
    elif body.kind in ("wall", "roof"):
        name = "wall"
        albedo, normal = root/"environment/wall-albedo.png", root/"environment/wall-ribbing-normal.png"
    elif body.kind in ("floor", "deck"):
        name = "wood_floor"
        albedo, normal = root/"environment/floor-albedo.png", root/"environment/floor-normal.png"
    else:
        return None
    for path in (albedo, normal):
        if path is not None and not path.is_file():
            raise FileNotFoundError(f"missing texture {path}. Use the extracted material pack directory.")
    return Texture("tube" if body.kind == "tube" else name, albedo.resolve(), normal.resolve() if normal else None)


@lru_cache(maxsize=18)
def _mean_color(path):
    from PIL import Image
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB").resize((96, 32)), dtype=float).mean(axis=(0, 1))/255


def texture_tint(body, texture):
    if texture.name.startswith(("bag_", "tote_")):
        return np.clip(np.asarray(body.color)/np.maximum(_mean_color(texture.albedo), .001), .03, 1.8)
    return (1., 1., 1.)


def texture_span(body):
    if body.group == "Cargo":
        return max(body.size)
    return 3. if body.kind in ("floor", "deck") else 1./3.


def texture_frame(body, points, normals):
    """UVs plus local tangent/bitangent for atlas faces and tiling carrier surfaces."""
    if body.kind == "tube":
        angle = np.arctan2(points[:, 1], points[:, 0])
        uv = np.column_stack(((angle/(2*np.pi))%1, points[:, 2]/body.size[2]+.5))
        caps = np.abs(normals[:, 2]) > .99
        uv[caps] = points[caps, :2]/body.size[0]+.5
        return uv, None, None
    axis = np.abs(normals).argmax(axis=1)
    i = np.arange(len(axis))
    ua = np.where(axis == 0, 1, 0)
    va = np.where(axis == 2, 1, 2)
    sign = np.where(axis == 0, normals[:, 0], np.where(axis == 1, -normals[:, 1], 1))
    tangent, bitangent = np.zeros_like(points), np.zeros_like(points)
    tangent[i, ua], bitangent[i, va] = sign, 1
    u, v = sign*points[i, ua], points[i, va]
    if body.group == "Cargo":
        size = np.asarray(body.size)
        u, v = (axis + u/size[ua] + .5)/3, v/size[va]+.5
    else:
        tile = texture_span(body)
        u, v = u/tile, v/tile
    return np.column_stack((u, v)), tangent, bitangent


@dataclass
class Body:
    group: str
    name: str
    kind: str
    center: tuple
    size: tuple                  # local X, Y, Z extents, cylinder axis along Z
    color: tuple
    quat: tuple = IDENTITY       # local-to-world, scalar first
    friction: tuple = (.50, .40) # static, dynamic
    mass: float | None = None
    cargo_id: int | None = None
    appearance: dict = field(default_factory=dict)


def quaternion(yaw, pitch=0., roll=0.):
    y, p, r = (radians(float(v)) / 2 for v in (yaw, pitch, roll))
    cy, sy, cp, sp, cr, sr = cos(y), sin(y), cos(p), sin(p), cos(r), sin(r)
    return (cy*cp*cr + sy*sp*sr, cy*cp*sr - sy*sp*cr,
            cy*sp*cr + sy*cp*sr, sy*cp*cr - cy*sp*sr)


def rotation(quat):
    w, x, y, z = quat
    return np.array([
        [1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)],
        [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)],
        [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)],
    ])


def carrier_bodies(carrier):
    c = carrier["type"]
    length, width, height = (float(c[k]) for k in ("length", "width", "height"))
    wood, steel, concrete = (.53, .42, .31), (.78, .80, .80), (.55, .57, .58)
    deck_mu, steel_mu = (.50, .42), (.35, .30)
    if c["kind"] == "pallet":
        yield Body("Carrier", "pallet_deck", "deck", (length/2, 0, DECK_HEIGHT/2),
                   (length, width, DECK_HEIGHT), wood, friction=deck_mu)
        yield Body("Carrier", "ground", "concrete", (length/2, 0, -.025), (8., 8., .05), concrete)
        return

    thickness = .06
    door_h, door_w = c.get("door_height") or height, c.get("door_width") or width
    if door_h < height - .02:
        yield Body("Carrier", "door_header", "frame", (-.06, 0, (door_h+height+thickness)/2),
                   (.12, width+2*thickness, height+thickness-door_h), steel, friction=steel_mu)
    if door_w < width - .04:
        post = (width-door_w)/2
        for name, sign in (("left", 1), ("right", -1)):
            yield Body("Carrier", "door_post_"+name, "frame", (-.06, sign*(door_w+post)/2, height/2),
                       (.12, post, height), steel, friction=steel_mu)
    for name, sign in (("left", 1), ("right", -1)):
        yield Body("Carrier", "wall_"+name, "wall", (length/2, sign*(width+thickness)/2, height/2),
                   (length, thickness, height), steel, friction=steel_mu)
    yield Body("Carrier", "roof", "roof", (length/2, 0, height+thickness/2),
               (length, width+2*thickness, thickness), steel, friction=steel_mu)
    yield Body("Carrier", "floor", "floor", (length/2, 0, -thickness/2),
               (length, width+2*thickness, thickness), wood)
    yield Body("Carrier", "front_wall", "wall", (length+thickness/2, 0, height/2),
               (thickness, width+2*thickness, height), steel, friction=steel_mu)
    extras = carrier.get("extras") or {}
    dock_z, plate = float(extras.get("dock_z", 0.)), float(extras.get("plate_len", 2.4))
    dock_width = max(6., width+2)
    bottom = min(dock_z, 0.) - thickness
    yield Body("Carrier", "dock_plate", "plate", (-plate/2, 0, -thickness/2),
               (plate, dock_width, thickness), (.43, .46, .47))
    yield Body("Carrier", "dock", "concrete", (-(6+plate)/2, 0, (dock_z+bottom)/2),
               (6-plate, dock_width, dock_z-bottom), concrete)


def bodies(scene):
    carrier = scene["carrier"]
    yield from carrier_bodies(carrier)
    support = DECK_HEIGHT if carrier["type"]["kind"] == "pallet" else 0.
    for item in scene["cargo"]:
        kind, identifier = item["kind"], int(item["id"])
        d, w, h = (float(item[k]) for k in ("d", "w", "h"))
        pos = (float(item["x"]), float(item["y"]), float(item["z"])+support)
        quat = item.get("quat")
        if quat is None:
            pitch = float(item.get("pitch_deg", 0.)) + (90. if kind == "tube" else 0.)
            quat = quaternion(item.get("yaw_deg", 0.), pitch)
        else:
            norm = np.linalg.norm(quat)
            if not np.isfinite(norm) or norm < 1e-10:
                raise ValueError(f"cargo {identifier} has an invalid quaternion")
            quat = tuple(np.asarray(quat, dtype=float)/norm)
        ap = item.get("appearance") or {}
        dynamic = float(item.get("friction", .5))
        yield Body("Cargo", f"item_{identifier:04d}", kind, pos, (h, h, d) if kind == "tube" else (d, w, h),
                   tuple(ap.get("rgb", (.62, .46, .30))), quat,
                   (float(item.get("friction_static", dynamic+.10)), dynamic), float(item["mass"]), identifier, ap)
    for index, record in enumerate(scene.get("clutter") or []):
        kind = record["kind"]
        size, color = CLUTTER[kind]
        # Orient the proxy deterministically when the record has no explicit yaw.
        yaw = record.get("yaw_deg", (int(record.get("seed", 0)) % 18000) / 100.)
        yield Body("Clutter", f"{kind}_{index:03d}", kind, (record["x"], record["y"], size[2]/2),
                   size, color, quaternion(yaw))


@dataclass
class Camera:
    eye: np.ndarray
    right: np.ndarray
    down: np.ndarray
    forward: np.ndarray
    width: int
    height: int
    focal_px: float

    @property
    def axes(self):
        """Columns of the camera-to-world rotation, using optical X right, Y down, Z forward."""
        return np.column_stack((self.right, self.down, self.forward))


def camera_for(scene, width=640, height=480):
    c = scene["carrier"]["type"]
    if c["kind"] == "pallet":
        top = max((float(i["z"])+float(i["h"])/2 for i in scene["cargo"]), default=.7) + DECK_HEIGHT
        aim = np.array((float(c["length"])/2, 0, .48*top))
        eye = aim + np.array((-2.25, -1.44, 1.12))
        fov_y = 46.
    else:
        eye = np.array((-1.55, -.10, float(c["height"])*.57))
        aim = np.array((max(1.5, float(scene["carrier"].get("load_start_x", 1.))), 0, float(c["height"])*.47))
        fov_y = 59.
    forward = aim-eye
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, (0, 0, 1))
    right /= np.linalg.norm(right)
    return Camera(eye, right, np.cross(forward, right), forward, width, height,
                  .5*height/tan(radians(fov_y)/2))


def light_for(scene):
    """Shadow camera at the preview's key light."""
    if scene["carrier"]["type"]["kind"] == "pallet":
        target, offset, focal = (.6, 0, .5), (-2.8, -2.3, 4.2), 300
    else:
        target, offset, focal = (2., 0, 1.), (-6., -.85, 1.55), 365
    eye = np.add(target, offset)
    forward = -np.asarray(offset)/np.linalg.norm(offset)
    right = np.cross(forward, (0, 0, 1))
    right /= np.linalg.norm(right)
    return Camera(eye, right, np.cross(forward, right), forward, 384, 384, focal)
