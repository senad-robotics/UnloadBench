# SPDX-FileCopyrightText: 2026 The UnloadBench Authors
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Export a standalone ASCII OpenUSD stage with a camera and standard USD Physics schemas."""
import json
import os
from itertools import groupby
from math import cos, isfinite, radians, sin
from pathlib import Path

import numpy as np

from .geometry import LIGHTING, bodies, camera_for, light_for, texture_for, texture_frame, texture_tint


def _number(value):
    if not isfinite(value):
        raise ValueError("USD geometry must have finite coordinates")
    return format(float(value), ".11g")


def _vector(values):
    return "(" + ", ".join(_number(v) for v in values) + ")"


def _asset(path, output):
    try:
        ref = Path(os.path.relpath(path, output.parent)).as_posix()
    except ValueError:  # Separate Windows drives cannot share a relative path.
        ref = path.as_posix()
    delimiter = "@@@" if "@" in ref else "@"
    return delimiter + ref + delimiter


def _texture_material(texture, output):
    base = f"/World/Materials/{texture.name}"
    roughness = .45 if texture.name.startswith(("bag_", "tote_")) else .9
    lines = [f'        def Material "{texture.name}"', '        {',
             f'            token outputs:surface.connect = <{base}/Surface.outputs:surface>',
             '            def Shader "Surface"', '            {',
             '                uniform token info:id = "UsdPreviewSurface"',
             f'                color3f inputs:diffuseColor.connect = <{base}/Albedo.outputs:rgb>',
             f'                float inputs:roughness = {_number(roughness)}']
    if texture.normal:
        lines.append(f'                normal3f inputs:normal.connect = <{base}/Normal.outputs:rgb>')
    lines += ['                token outputs:surface', '            }', '            def Shader "UV"',
              '            {', '                uniform token info:id = "UsdPrimvarReader_float2"',
              '                string inputs:varname = "st"', '                float2 outputs:result', '            }',
              '            def Shader "Tint"', '            {',
              '                uniform token info:id = "UsdPrimvarReader_float4"',
              '                string inputs:varname = "albedoScale"', '                float4 inputs:fallback = (1, 1, 1, 1)',
              '                float4 outputs:result', '            }']
    for name, path, space in (("Albedo", texture.albedo, "sRGB"), ("Normal", texture.normal, "raw")):
        if path is None:
            continue
        lines += [f'            def Shader "{name}"', '            {',
                  '                uniform token info:id = "UsdUVTexture"',
                  f'                asset inputs:file = {_asset(path, output)}',
                  f'                token inputs:sourceColorSpace = "{space}"',
                  f'                float2 inputs:st.connect = <{base}/UV.outputs:result>',
                  '                token inputs:wrapS = "repeat"', '                token inputs:wrapT = "repeat"']
        if name == "Normal":
            lines += ['                float4 inputs:scale = (2, 2, 2, 1)',
                      '                float4 inputs:bias = (-1, -1, -1, 0)']
        else:
            lines.append(f'                float4 inputs:scale.connect = <{base}/Tint.outputs:result>')
        lines += ['                float3 outputs:rgb', '            }']
    return lines + ['        }']


def _material_definitions(frictions, textures, output):
    yield '    def Scope "Materials"'
    yield '    {'
    yield '        def Material "Surface"'
    yield '        {'
    yield '            token outputs:surface.connect = </World/Materials/Surface/Shader.outputs:surface>'
    yield '            def Shader "Shader"'
    yield '            {'
    yield '                uniform token info:id = "UsdPreviewSurface"'
    yield '                color3f inputs:diffuseColor.connect = </World/Materials/Surface/Color.outputs:result>'
    yield '                float inputs:roughness.connect = </World/Materials/Surface/Roughness.outputs:result>'
    yield '                token outputs:surface'
    yield '            }'
    for name, dtype, primvar, fallback in (("Color", "float3", "displayColor", "(.6, .5, .4)"),
                                          ("Roughness", "float", "roughness", ".75")):
        yield f'            def Shader "{name}"'
        yield '            {'
        yield f'                uniform token info:id = "UsdPrimvarReader_{dtype}"'
        yield f'                string inputs:varname = "{primvar}"'
        yield f'                {dtype} inputs:fallback = {fallback}'
        yield f'                {dtype} outputs:result'
        yield '            }'
    yield '        }'
    for texture in sorted(textures, key=lambda t: t.name):
        yield from _texture_material(texture, output)
    for (static, dynamic), name in frictions.items():
        yield f'        def Material "{name}" (prepend apiSchemas = ["PhysicsMaterialAPI"])'
        yield '        {'
        yield f'            float physics:staticFriction = {_number(static)}'
        yield f'            float physics:dynamicFriction = {_number(dynamic)}'
        yield '            float physics:restitution = 0'
        yield '        }'
    yield '    }'


def _mesh_faces(body):
    half = np.asarray(body.size)/2
    if body.kind == "tube":
        steps = 48
        angles = 2*np.pi*np.arange(steps)/steps
        circle = np.column_stack((np.cos(angles), np.sin(angles)))*half[0]
        lower = np.column_stack((circle, np.full(steps, -half[2])))
        upper = lower.copy()
        upper[:, 2] = half[2]
        for i in range(steps):
            j = (i+1) % steps
            points = np.asarray([lower[i], lower[j], upper[j], upper[i]])
            yield points, ((i/steps, 0), ((i+1)/steps, 0), ((i+1)/steps, 1), (i/steps, 1))
        for cap in (lower[::-1], upper):
            yield cap, cap[:, :2]/body.size[0]+.5
    else:
        for axis in range(3):
            a, b = (axis+1)%3, (axis+2)%3
            for sign in (-1, 1):
                signs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
                points = np.zeros((4, 3))
                points[:, axis] = sign*half[axis]
                points[:, [a, b]] = np.asarray(signs if sign > 0 else signs[::-1])*half[[a, b]]
                n = np.zeros_like(points)
                n[:, axis] = sign
                yield points, texture_frame(body, points, n)[0]


def _visual_mesh(body):
    faces = list(_mesh_faces(body))
    points = np.concatenate([p for p, _ in faces])
    uv = np.concatenate([st for _, st in faces])
    counts = [len(p) for p, _ in faces]
    result = ['            def Mesh "Surface"', '            {',
            '                uniform token subdivisionScheme = "none"',
            '                int[] faceVertexCounts = '+json.dumps(counts),
            '                int[] faceVertexIndices = '+json.dumps(list(range(len(points)))),
            '                point3f[] points = ['+', '.join(_vector(p) for p in points)+']',
            '                texCoord2f[] primvars:st = ['+', '.join(_vector(st) for st in uv)+'] (interpolation = "vertex")']
    if body.kind == "tube":
        normals = points.copy()
        normals[:, 2] = 0
        normals /= np.linalg.norm(normals, axis=1, keepdims=True)
        normals[-sum(counts[-2:]):] = (0, 0, -1)
        normals[-counts[-1]:] = (0, 0, 1)
        result.append('                normal3f[] normals = ['+', '.join(_vector(n) for n in normals)+'] (interpolation = "vertex")')
    return result + ['            }']


def _shape(body):
    if body.kind == "tube":
        return ['uniform token axis = "Z"', f'double radius = {_number(body.size[0]/2)}',
                f'double height = {_number(body.size[2])}']
    return ['double size = 1', f'double3 xformOp:scale = {_vector(body.size)}']


def _primitive(body, material, texture):
    api = ["MaterialBindingAPI"]
    if texture is None:
        api.append("PhysicsCollisionAPI")
    if body.mass is not None:
        api += ["PhysicsRigidBodyAPI", "PhysicsMassAPI"]
    primitive = "Cylinder" if body.kind == "tube" else "Cube"
    yield f'        def {"Xform" if texture else primitive} "{body.name}" (prepend apiSchemas = {json.dumps(api)})'
    yield '        {'
    yield f'            custom string kind = {json.dumps(body.kind)}'
    if body.mass is not None:
        yield f'            custom int cargoId = {body.cargo_id}'
        yield f'            float physics:mass = {_number(body.mass)}'
    yield f'            rel material:binding:physics = </World/Materials/{material}>'
    yield f'            color3f[] primvars:displayColor = [{_vector(body.color)}]'
    yield f'            float primvars:roughness = {_number(body.appearance.get("roughness", .75))}'
    yield f'            double3 xformOp:translate = {_vector(body.center)}'
    yield '            quatd xformOp:orient = ('+', '.join(format(float(q), ".17g") for q in body.quat)+')'
    ops = ["xformOp:translate", "xformOp:orient"]
    if texture:
        yield f'            rel material:binding = </World/Materials/{texture.name}>'
        yield f'            float4 primvars:albedoScale = {_vector((*texture_tint(body, texture), 1))}'
        yield f'            def {primitive} "Collider" (prepend apiSchemas = ["PhysicsCollisionAPI"])'
        yield '            {'
        yield '                token visibility = "invisible"'
        for prop in _shape(body):
            yield '                '+prop
        if primitive == "Cube":
            yield '                uniform token[] xformOpOrder = ["xformOp:scale"]'
        yield '            }'
        yield from _visual_mesh(body)
    else:
        for prop in _shape(body):
            yield '            '+prop
        if primitive == "Cube":
            ops.append("xformOp:scale")
    yield f'            uniform token[] xformOpOrder = {json.dumps(ops)}'
    yield '        }'


def _view_and_lights(scene):
    cam = camera_for(scene)
    matrix = np.eye(4)
    # USD uses row vectors, with local camera +Y up and -Z forward.
    matrix[:3, :3] = np.stack([cam.right, -cam.down, -cam.forward])
    matrix[3, :3] = cam.eye
    yield '    def Camera "Camera"'
    yield '    {'
    yield '        token projection = "perspective"'
    yield '        float2 clippingRange = (0.02, 50)'
    # Camera lengths use tenths of a stage unit. A 36 mm sensor is 0.36 here.
    yield '        float horizontalAperture = 0.36'
    yield f'        float verticalAperture = {_number(.36*cam.height/cam.width)}'
    yield f'        float focalLength = {_number(.36*cam.focal_px/cam.width)}'
    yield '        matrix4d xformOp:transform = ('+', '.join(_vector(row) for row in matrix)+')'
    yield '        uniform token[] xformOpOrder = ["xformOp:transform"]'
    yield '    }'
    day, ambient, ceiling, tint = LIGHTING[scene["lighting"]]
    yield '    def DomeLight "AmbientLight"'
    yield '    {'
    yield f'        float inputs:intensity = {_number(ambient)}'
    yield f'        color3f inputs:color = {_vector(tint)}'
    yield '    }'
    yield '    def SphereLight "DockLight"'
    yield '    {'
    yield f'        double3 xformOp:translate = {_vector(light_for(scene).eye)}'
    yield '        uniform token[] xformOpOrder = ["xformOp:translate"]'
    yield '        float inputs:radius = 0.5'
    yield f'        float inputs:intensity = {_number(120*day)}'
    yield f'        color3f inputs:color = {_vector(tint)}'
    yield '    }'
    if ceiling:
        carrier = scene["carrier"]["type"]
        pos = (min(3., carrier["length"]/2), 0., carrier["height"]-.1)
        yield '    def RectLight "CeilingLight"'
        yield '    {'
        yield f'        double3 xformOp:translate = {_vector(pos)}'
        yield '        uniform token[] xformOpOrder = ["xformOp:translate"]'
        yield f'        float inputs:intensity = {_number(12*ceiling)}'
        yield '        float inputs:width = 1'
        yield '        float inputs:height = 0.2'
        yield '    }'


def export_usd(scene, filename, materials=None):
    """Write complete settled solids, physical properties, floor clutter, lighting and a preview camera."""
    path = Path(filename)
    if path.suffix.lower() not in (".usda", ".usd"):
        raise ValueError("choose .usda or .usd for an ASCII USD stage")
    objects = list(bodies(scene))
    textures = {id(b): texture_for(b, materials) for b in objects}
    frictions = {v: f"Friction_{i:03d}" for i, v in enumerate(sorted({b.friction for b in objects}))}
    carrier = scene["carrier"]
    pitch, roll = (radians(float(carrier.get(k, 0.))) for k in ("pitch_deg", "roll_deg"))
    gravity = (-sin(pitch), cos(pitch)*sin(roll), -cos(pitch)*cos(roll))
    lines = ['#usda 1.0', '(', '    defaultPrim = "World"', '    metersPerUnit = 1',
             '    kilogramsPerUnit = 1', '    upAxis = "Z"', ')', '',
             'def Xform "World" (prepend apiSchemas = ["MaterialBindingAPI"])', '{',
             '    rel material:binding = </World/Materials/Surface>',
             f'    custom string sceneId = {json.dumps(scene.get("id", ""))}',
             f'    custom string carrier = {json.dumps(carrier["type"]["name"])}',
             f'    custom string lighting = {json.dumps(scene["lighting"])}',
             '    def PhysicsScene "Physics"', '    {',
             f'        vector3f physics:gravityDirection = {_vector(gravity)}',
             '        float physics:gravityMagnitude = 9.81', '    }']
    lines.extend(_material_definitions(frictions, set(textures.values())-{None}, path.resolve()))
    for group, members in groupby(objects, key=lambda body: body.group):
        lines.extend([f'    def Xform "{group}"', '    {'])
        for body in members:
            lines.extend(_primitive(body, frictions[body.friction], textures[id(body)]))
        lines.append('    }')
    lines.extend(_view_and_lights(scene))
    lines.append('}')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines)+"\n", encoding="utf-8")
    return path
