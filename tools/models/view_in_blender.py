"""Opens a site in Blender with its texture, in metres, its wreck and the version for afar hidden (the eye in the outliner shows them). Saves nothing.
Blender takes an .obj for the mirror image of what the game does, so it is mirrored back here.

    blender --python tools/models/view_in_blender.py -- container rx      a radar's folder in mod/assets/oth, and tx or rx; else the ROTHR's tx
"""
import os, sys
import bpy
from mathutils import Matrix

UNIT = 67.2  # metres in one unit of the game, as in common.py
MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mod", "assets", "oth")
given = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
radar = given[0] if given else "rothr"
site = given[1] if len(given) > 1 else "tx"
name = os.path.abspath(os.path.join(MODELS, radar, radar))

for thing in list(bpy.data.objects):  # the start-up cube, lamp and camera
    bpy.data.objects.remove(thing)
bpy.ops.wm.obj_import(filepath=f"{name}_{site}.obj", global_scale=UNIT)

material = bpy.data.materials.new(radar)
material.use_nodes = True
picture = material.node_tree.nodes.new("ShaderNodeTexImage")
picture.image = bpy.data.images.load(name + ".png")
shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
shader.inputs["Roughness"].default_value = 0.8
material.node_tree.links.new(picture.outputs["Color"], shader.inputs["Base Color"])
for thing in bpy.data.objects:
    thing.matrix_world = Matrix.Diagonal((-1, 1, 1, 1)) @ thing.matrix_world  # as the game shows it
    thing.data.materials.clear()
    thing.data.materials.append(material)
    thing.hide_set(("_d" in thing.name or "_lod" in thing.name))
    thing.hide_render = ("_d" in thing.name or "_lod" in thing.name)

def look():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.clip_end = 20000  # or parts vanish from afar
            space.shading.type = "SOLID"
            space.shading.color_type = "TEXTURE"
            region = next(r for r in area.regions if r.type == "WINDOW")
            with bpy.context.temp_override(window=window, area=area, region=region):
                bpy.ops.view3d.view_all()

if not bpy.app.background:
    bpy.app.timers.register(look, first_interval=0.5)
