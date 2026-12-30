"""Render the case with Blender: blender -b -P render.py -- <main board .glb> <contact board .glb>"""
import math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent
OUT = H / "render"
OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(name, rgb, rough=0.55, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = (*rgb, 1), rough, metal
    return m


def stl(path, name, material):
    bpy.ops.wm.stl_import(filepath=str(path))
    o = bpy.context.object
    o.name = name
    o.data.materials.clear()
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30))
    return o


A = H / "assembly"
O = {
    "base": stl(A / "base.stl", "base", mat("base", (0.035, 0.04, 0.05))),
    "keeper": stl(A / "keeper.stl", "keeper", mat("keeper", (0.85, 0.33, 0.05))),
    "carrier": stl(A / "carrier.stl", "carrier", mat("carrier", (0.05, 0.35, 0.75))),
    "cells": stl(A / "cells.stl", "cells", mat("cells", (0.12, 0.45, 0.30), 0.35)),
    "shell": stl(H.parent / "blender/shell.stl", "shell", mat("shell", (0.75, 0.75, 0.77))),
}


def board(name, path, matrix):
    """Import a KiCad .glb (metres, board centre at 100, -100) and place it in the case frame."""
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in old]
    bpy.context.view_layer.update()
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            w = o.matrix_world.copy()
            o.parent = root
            o.matrix_world = w
    root.matrix_world = matrix @ Matrix.Translation((-100, 100, 0)) @ Matrix.Scale(1000, 4)
    bpy.context.view_layer.update()
    bb = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    print(name, "bbox", [round(min(v[i] for v in bb), 2) for i in range(3)], [round(max(v[i] for v in bb), 2) for i in range(3)])
    O[name], boards[name] = root, new


boards = {}
main_glb, contact_glb = sys.argv[sys.argv.index("--") + 1:]
board("pcb", main_glb, Matrix.Translation((0, 0, -7.8)) @ Matrix.Rotation(math.pi, 4, "Z"))
board("contact", contact_glb, Matrix(((0, 0, 1, 25.35), (-1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 0, 1))))

sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising = 48, True
try:
    bpy.context.preferences.addons["cycles"].preferences.compute_device_type = "METAL"
    bpy.context.preferences.addons["cycles"].preferences.get_devices()
    sc.cycles.device = "GPU"
except Exception:
    pass
sc.view_settings.view_transform = "Standard"
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.92, 0.95, 1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.75
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type, cam.data.clip_end = "ORTHO", 2000
key = bpy.data.objects.new("key", bpy.data.lights.new("key", "SUN"))
sc.collection.objects.link(key)
key.data.energy, key.data.angle = 3.0, 0.3


def shot(name, eye, look, scale, res, show, shift=None, up=(0, 0, 1)):
    f = (Vector(look) - Vector(eye)).normalized()
    rt = f.cross(Vector(up)).normalized()
    u = rt.cross(f)
    cam.matrix_world = Matrix.Translation(Vector(look) - f * 300) @ Matrix((rt, u, -f)).transposed().to_4x4()
    key.matrix_world = Matrix((rt, u, -(f - 0.7 * u + 0.5 * rt).normalized())).transposed().to_4x4()
    key.rotation_euler = (-(f - 0.7 * u + 0.5 * rt)).to_track_quat("Z", "Y").to_euler()
    cam.data.ortho_scale = scale
    sc.render.resolution_x, sc.render.resolution_y = res
    base = {k: o.matrix_world.copy() for k, o in O.items()}
    for k, o in O.items():
        for q in boards.get(k, [o]):
            q.hide_render = k not in show
        if shift and k in shift:
            o.matrix_world = Matrix.Translation(shift[k]) @ o.matrix_world
    sc.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    for k, o in O.items():
        o.matrix_world = base[k]


pack = {"base", "keeper", "carrier", "cells", "contact", "pcb"}
shot("exploded", (90, -120, 95), (3, 0, 24), 104, (1500, 1300), pack,
     {"pcb": (0, 0, 14), "cells": (0, 0, 33), "keeper": (0, 0, 56), "carrier": (20, 0, 8), "contact": (32, 0, 8)})
shot("assembled", (95, -110, 90), (0, -1, -2), 74, (1500, 1000), pack)
shot("base", (75, -100, 110), (0, -1, -2), 72, (1500, 1000), {"base"})
shot("installed", (-60, -90, -150), (0, -12, 0), 160, (1500, 1050), {"base", "shell"}, up=(0, 1, 0))
shot("contact_end", (130, -45, 60), (22, 0, -1), 34, (1500, 1000), pack)
shot("contact_ramps", (110, -95, 70), (25, -3, 2), 32, (1500, 1000), {"carrier", "contact", "base"})
shot("far_end", (-120, -70, 70), (-24, 0, -1), 42, (1500, 1000), pack)
shot("contact_wiring", (-90, 25, 40), (25, 0, 0), 30, (1500, 1000), {"carrier", "contact"})
