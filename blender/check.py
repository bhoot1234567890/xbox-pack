import bpy, json, math, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

H = os.path.dirname(os.path.abspath(__file__))
p = json.load(open(f"{H}/params.json"))
r, L, sep = p["D"] / 2, p["L"], p["sep"]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    return m


def imp(name, rgb):
    bpy.ops.wm.stl_import(filepath=f"{H}/{name}.stl")
    o = bpy.context.object
    o.name = name
    o.data.materials.clear()
    o.data.materials.append(mat(name, rgb))
    return o


def box(name, size, loc, rgb):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name, o.scale = name, size
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.materials.append(mat(name, rgb))
    return o


def cell(name, y):
    bpy.ops.mesh.primitive_cylinder_add(vertices=256, radius=r, depth=L, location=(0, y, 0), rotation=(0, math.pi / 2, 0))
    o = bpy.context.object
    o.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.materials.append(mat(name, (0.9, 0.45, 0.15)))
    return o


shell = imp("shell", (0.55, 0.57, 0.6))
cover = imp("cover", (0.2, 0.45, 0.8))
c1, c2 = cell("cell_near", -sep / 2), cell("cell_far", sep / 2)
h = p["h"]
pcb = box("pcb", (48, 10, 0.8), (0, 0, -(h + 0.4)), (0.1, 0.55, 0.2))
comp = box("parts", (44, 6, 1.2), (0, 0, -(h - 0.6)), (0.15, 0.15, 0.15))

dg = bpy.context.evaluated_depsgraph_get()
T = {o.name: BVHTree.FromObject(o, dg) for o in (shell, cover, c1, c2, pcb, comp)}


def mind(o, other):
    """min distance from the dense mesh `other` (scan) to object o, exact on o's surface"""
    t = T[o.name]
    best = (1e9, None)
    for v in other.data.vertices:
        if abs(v.co.x) < 32 and abs(v.co.y) < 25 and abs(v.co.z) < 16:
            loc, _, _, d = t.find_nearest(v.co, best[0])
            if loc is not None and d < best[0]:
                best = (d, tuple(round(x, 1) for x in v.co))
    return best


for o in (c1, c2, pcb, comp):
    for s in (shell, cover):
        ov = len(T[o.name].overlap(T[s.name]))
        d, at = mind(o, s)
        print(f"CHECK {o.name:9s} vs {s.name:5s} intersecting_faces={ov:5d} min_gap={d:.2f} at {at}")
for a, b in ((c1, c2), (c1, pcb), (c2, pcb), (c1, comp), (c2, comp)):
    print(f"CHECK {a.name} vs {b.name} intersecting_faces={len(T[a.name].overlap(T[b.name]))}")
print("CHECK cover vs shell intersecting_faces", len(T["cover"].overlap(T["shell"])))

# renders
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.cavity_type = "STUDIO", "MATERIAL", True, "BOTH"
sc.display.render_aa = "8"
sc.world = bpy.data.worlds.new("w")
sc.world.color = (1, 1, 1)
sc.render.film_transparent = False
sc.view_settings.view_transform = "Standard"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = "ORTHO"


def shot(name, loc, look, upv, scale, res, show, clip=(0.1, 500)):
    for o in (shell, cover, c1, c2, pcb, comp):
        o.hide_render = o.name not in show
    f = (Vector(look) - Vector(loc)).normalized()
    rt = f.cross(Vector(upv)).normalized()
    u = rt.cross(f)
    cam.matrix_world = Matrix.Translation(loc) @ Matrix((rt, u, -f)).transposed().to_4x4()
    cam.data.ortho_scale, cam.data.clip_start, cam.data.clip_end = scale, *clip
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = f"{H}/{name}.png"
    bpy.ops.render.render(write_still=True)


inner = {"cell_near", "cell_far", "pcb", "parts"}
shot("open_bay", (0, 0, -200), (0, 0, 0), (0, 1, 0), 66, (1320, 900), {"shell"})
shot("loaded_bay", (0, 0, -200), (0, 0, 0), (0, 1, 0), 66, (1320, 900), {"shell"} | inner)
shot("wall_left", (-10, 0, 0), (-100, 0, 0), (0, 0, -1), 40, (1200, 750), {"shell"})
shot("wall_right", (10, 0, 0), (100, 0, 0), (0, 0, -1), 40, (1200, 750), {"shell"})
shot("cut_loaded", (0, 0, 0), (100, 0, 0), (0, 0, -1), 50, (1200, 800), {"shell", "cover"} | inner, (0.01, 500))
shot("closed", (60, -110, -150), (0, -5, 0), (0, 1, 0), 130, (1200, 900), {"shell", "cover"})
for o in bpy.data.objects:
    o.hide_render = False
bpy.ops.wm.save_as_mainfile(filepath=f"{H}/pack_check.blend")
