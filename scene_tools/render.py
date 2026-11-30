# SPDX-FileCopyrightText: 2026 The UnloadBench Authors
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Portable perspective RGB-D rendering of a frozen load using NumPy and Pillow."""
import json
from functools import lru_cache
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image

from .geometry import LIGHTING, bodies, camera_for, light_for, rotation, texture_for, texture_frame, texture_span, texture_tint


_CORNERS = np.array(list(product((-1., 1.), repeat=3)))
NEAR, FAR = .02, 50.


def _box_depth(origin, rays, half):
    # Parallel rays inside a slab impose no constraint on the interval.
    parallel = np.abs(rays) < 1e-9
    reciprocal = 1. / np.where(parallel, 1., rays)
    a, b = (-half-origin)*reciprocal, (half-origin)*reciprocal
    entry = np.where(parallel, -np.inf, np.minimum(a, b)).max(axis=-1)
    exit_ = np.where(parallel, np.inf, np.maximum(a, b)).min(axis=-1)
    hit = np.where(entry >= NEAR, entry, exit_)
    misses = np.any(parallel & (np.abs(origin) > half), axis=-1) | (exit_ < entry) | (hit < NEAR)
    return np.where(misses, np.inf, hit)


def _tube_depth(origin, rays, half):
    """First positive intersection with a capped local-Z circular cylinder."""
    dx, dy, dz = np.moveaxis(rays, -1, 0)
    ox, oy, oz = origin
    a = dx*dx + dy*dy
    b = ox*dx + oy*dy
    c = ox*ox + oy*oy - half[0]**2
    disc = b*b - a*c
    root = np.sqrt(np.maximum(disc, 0))
    denom = np.where(a > 1e-10, a, 1.)
    depth = np.full(dx.shape, np.inf, dtype=np.float32)
    for t in ((-b-root)/denom, (-b+root)/denom):
        valid = (a > 1e-10) & (disc >= 0) & (t >= NEAR) & (np.abs(oz+t*dz) <= half[2])
        depth = np.where(valid, np.minimum(t, depth), depth)
    for z in (-half[2], half[2]):
        t = (z-oz) / np.where(np.abs(dz) > 1e-10, dz, 1.)
        valid = (np.abs(dz) > 1e-10) & (t >= NEAR) & ((ox+t*dx)**2 + (oy+t*dy)**2 <= half[0]**2)
        depth = np.where(valid, np.minimum(t, depth), depth)
    return depth


def _trace(objects, camera):
    h, w = camera.height, camera.width
    u, v = np.meshgrid((np.arange(w)-(w-1)/2)/camera.focal_px, (np.arange(h)-(h-1)/2)/camera.focal_px)
    rays = (camera.forward + u[..., None]*camera.right + v[..., None]*camera.down).astype(np.float32)
    depth = np.full((h, w), FAR, dtype=np.float32)
    identity = np.full((h, w), -1, dtype=np.int32)
    # Restrict each primitive's ray tests to its projected bounding box.
    for index, (body, rot, half) in enumerate(objects):
        center = np.asarray(body.center)
        corners = ((_CORNERS*half) @ rot.T + (center-camera.eye)) @ camera.axes
        z = corners[:, 2]
        if z.max() < NEAR or z.min() > FAR:
            continue
        x0, y0, x1, y1 = 0, 0, w, h
        if z.min() >= NEAR:
            uv = camera.focal_px*corners[:, :2]/z[:, None] + ((w-1)/2, (h-1)/2)
            x0, y0 = np.maximum(0, np.floor(uv.min(axis=0)).astype(int))
            x1, y1 = np.minimum((w, h), np.ceil(uv.max(axis=0)).astype(int)+1)
        if x0 >= x1 or y0 >= y1:
            continue
        region = np.s_[y0:y1, x0:x1]
        current = depth[region]
        if z.min() > current.max():
            continue
        origin = ((camera.eye-center) @ rot).astype(np.float32)
        local = rays[region] @ rot
        hit = (_tube_depth if body.kind == "tube" else _box_depth)(origin, local, half)
        nearer = hit < current
        current[nearer] = hit[nearer]
        identity[region][nearer] = index
    return rays, depth, identity


def _normals(body, points, half):
    if body.kind == "tube":
        normal = points.copy()
        normal[:, 2] = 0.
        cap = np.abs(np.abs(points[:, 2])-half[2]) < 1e-5
        normal[cap] = 0.
        normal[cap, 2] = np.sign(points[cap, 2])
        return normal/np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
    axis = np.abs(points/half).argmax(axis=1)
    normal = np.zeros_like(points)
    idx = np.arange(len(points))
    normal[idx, axis] = np.sign(points[idx, axis])
    return normal


def _surface(body, p, n, half):
    """Simple surface marks follow the item's local pose and recorded appearance."""
    color = np.broadcast_to(body.color, (len(p), 3)).copy()
    if body.kind == "box":
        unit = p/(2*half)
        face = np.abs(n).argmax(axis=1)
        u = np.where(face == 0, unit[:, 1], unit[:, 0])
        v = np.where(face == 2, unit[:, 1], unit[:, 2])
        edge = .5-np.maximum(np.abs(u), np.abs(v))
        color *= (.81+.19*np.clip(edge/.013, 0, 1))[:, None]
        ap = body.appearance
        if ap.get("tape", "none") != "none":
            tape = (np.abs(unit[:, 1])*2*half[1] < .024) & ((face == 2) | ((face == 0) & (v > .21)))
            tone = (.58, .43, .26) if ap["tape"] == "brown" else (.85, .82, .70)
            color[tape] = color[tape]*.55 + np.asarray(tone)*.45
        if ap.get("label"):
            seed = int(ap.get("seed", 0))
            uc, vc = ((seed % 91)/90.-.5)*.43, ((seed//97 % 83)/82.-.5)*.34
            sign = np.where((face == 0) & (n[:, 0] < 0), -1., 1.)
            du, dv = (sign*u-uc)*np.where(face == 0, 2*half[1], 2*half[0]), (v-vc)*2*half[2]
            label = (face != 2) & (np.abs(du) < .054) & (np.abs(dv) < .035)
            color[label] = (.91, .90, .84)
            bars = (dv < -.004) & (dv > -.024) & (np.abs(du) < .042) & (np.mod(du*791, 3.) < 1.1)
            lines = (dv > .006) & (dv < .021) & (np.abs(du+.013) < .027) & (np.mod(dv*450, 2.) < .65)
            color[label & (bars | lines)] = (.18, .18, .16)
    elif body.kind in ("deck", "floor"):
        x, y = p[:, 0], p[:, 1]
        boards = (y+half[1])/.15
        line = np.minimum(np.mod(boards, 1), 1-np.mod(boards, 1))
        grain = np.sin(171*y + .45*np.sin(8*x)) + .32*np.sin(337*y+3*x)
        color *= (1+.023*grain-.2*(line < .012)+.033*np.sin(13*np.floor(boards)))[:, None]
    elif body.kind in ("wall", "roof"):
        axis = p[:, 1] if body.name == "front_wall" else p[:, 0]
        rib = np.sin(2*np.pi*axis/.26)
        color *= (.975+.065*np.clip(2*rib, -1, 1))[:, None]
    elif body.kind == "plate":
        a = np.mod((p[:, 0]+p[:, 1])/.06, 1.)
        b = np.mod((p[:, 0]-p[:, 1])/.06, 1.)
        color *= (1+.07*((a < .11) | (b < .11)))[:, None]
    return color


@lru_cache(maxsize=32)
def _load_map(path, height):
    with Image.open(path) as original:
        image = original.convert("RGB")
        image.thumbnail((round(height*image.width/image.height), height), Image.Resampling.LANCZOS)
        return np.array(image)


def _sample_map(path, uv, height):
    pixels = _load_map(path, height)
    h, w = pixels.shape[:2]
    x, y = uv[:, 0]*w-.5, (1-uv[:, 1])*h-.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    dx, dy = (x-x0)[:, None], (y-y0)[:, None]
    top = pixels[y0%h, x0%w]*(1-dx) + pixels[y0%h, (x0+1)%w]*dx
    bottom = pixels[(y0+1)%h, x0%w]*(1-dx) + pixels[(y0+1)%h, (x0+1)%w]*dx
    return (top*(1-dy)+bottom*dy)/255.


def _visibility(world, camera, depth, normal):
    local = (world-camera.eye) @ camera.axes
    z = local[:, 2]
    pix = np.rint(local[:, :2]*camera.focal_px/np.maximum(z, NEAR)[:, None]+((camera.width-1)/2, (camera.height-1)/2)).astype(int)
    slope = np.abs(np.sum(normal*(world-camera.eye), axis=1))/np.maximum(np.linalg.norm(world-camera.eye, axis=1), NEAR)
    bias = .01 + .9*np.maximum(z, NEAR)/(camera.focal_px*np.maximum(slope, .07))
    total = np.zeros(len(world))
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (0, 0)):
        x, y = pix[:, 0]+dx, pix[:, 1]+dy
        valid = (z > NEAR) & (x >= 0) & (x < camera.width) & (y >= 0) & (y < camera.height)
        lit = np.ones(len(z), dtype=bool)
        lit[valid] = z[valid] < depth[y[valid], x[valid]]+bias[valid]
        total += lit
    return total/5


def render_scene(scene, output_directory, materials=None):
    """Write RGB, axial depth in metres (.npy) and millimetres (16-bit PNG), and camera calibration."""
    directory = Path(output_directory)
    directory.mkdir(parents=True, exist_ok=True)
    camera = camera_for(scene)
    objects = [(b, rotation(b.quat).astype(np.float32), np.asarray(b.size, dtype=np.float32)/2) for b in bodies(scene)]
    rays, depth, owner = _trace(objects, camera)
    light = light_for(scene)
    _, shadow, _ = _trace(objects, light)
    day, ambient, ceiling, tint = LIGHTING[scene["lighting"]]
    h, w = owner.shape
    backdrop = np.linspace((.62, .68, .71), (.84, .85, .83), h)
    rgb = np.broadcast_to(backdrop[:, None, :], (h, w, 3)).copy()
    for index in np.unique(owner):
        if index < 0:
            continue
        body, rot, half = objects[index]
        rows, cols = np.nonzero(owner == index)
        world = camera.eye + rays[rows, cols]*depth[rows, cols, None]
        local = (world-body.center) @ rot
        normal = _normals(body, local, half)
        geometric_normal = normal @ rot.T
        texture = texture_for(body, materials)
        if texture:
            uv, tangent, bitangent = texture_frame(body, local, normal)
            # Prefilter high-frequency print to roughly its projected pixel size.
            projected = texture_span(body)*camera.focal_px/np.median(depth[rows, cols])
            level = 2**int(np.clip(np.ceil(np.log2(projected)), 4, 9))
            albedo = _sample_map(texture.albedo, uv, level)*texture_tint(body, texture)
            if texture.normal:
                mapped = 2*_sample_map(texture.normal, uv, level)-1
                normal = (.7*mapped[:, 0, None]*tangent + .7*mapped[:, 1, None]*bitangent
                          + mapped[:, 2, None]*normal)
                normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
        else:
            albedo = _surface(body, local, normal, half)
        n_world = normal @ rot.T
        to_light = light.eye-world
        to_light /= np.linalg.norm(to_light, axis=1, keepdims=True)
        lambert = np.maximum(0, np.sum(n_world*to_light, axis=1))
        visibility = _visibility(world, light, shadow, geometric_normal)
        exposure = .30+.37*np.sqrt(ambient) + .59*np.sqrt(day)*visibility*lambert + .24*ceiling*np.maximum(n_world[:, 2], 0)
        rgb[rows, cols] = albedo*np.sqrt(exposure[:, None])*np.asarray(tint)
    Image.fromarray(np.rint(np.clip(rgb, 0, 1)*255).astype(np.uint8)).save(directory/"rgb.png")
    depth[owner < 0] = 0.
    np.save(directory/"depth.npy", depth)
    Image.fromarray(np.rint(depth*1000).astype(np.uint16)).save(directory/"depth.png")
    transform = np.eye(4)
    transform[:3, :3], transform[:3, 3] = camera.axes, camera.eye
    info = {
        "scene": scene.get("id"), "width": w, "height": h, "projection": "pinhole",
        "intrinsic_matrix": [[camera.focal_px, 0., (w-1)/2], [0., camera.focal_px, (h-1)/2], [0., 0., 1.]],
        "camera_to_world": transform.tolist(), "camera_axes": ["right", "down", "forward"],
        "pixel_coordinates": "Integer coordinates are pixel centers. Origin is the upper left.",
        "depth": "Optical-axis distance. depth.npy is float32 metres. depth.png is uint16 millimetres. Zero means no hit.",
        "clipping_metres": [NEAR, FAR], "lighting": scene["lighting"],
        "geometry": "Settled cargo solids and carrier surfaces. Declared floor clutter uses fixed-size proxies.",
        "materials": "Published albedo and normal maps" if materials is not None else "Procedural preview colors",
    }
    (directory/"camera.json").write_text(json.dumps(info, indent=2)+"\n", encoding="utf-8")
    return directory
