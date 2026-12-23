"""Opens a site in Blender with its texture, in metres, its wreck and the version for afar hidden (the eye in the outliner shows them). Saves nothing.

    blender --python tools/models/view_in_blender.py -- tx                              the ROTHR, or rx
    blender --python tools/models/view_in_blender.py -- tx mods/rothr/container/container    any other: its folder and name, without _tx
"""
import os, sys
import bpy

UNIT = 67.2  # metres in one unit of the game, as in make_models.py
FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mods", "rothr", "rothr")
given = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
site = given[0] if given else "tx"
name = os.path.abspath(given[1] if len(given) > 1 else os.path.join(FOLDER, "rothr"))

for thing in list(bpy.data.objects):  # the start-up cube, lamp and camera
    bpy.data.objects.remove(thing)
bpy.ops.wm.obj_import(filepath=f"{name}_{site}.obj", global_scale=UNIT)

material = bpy.data.materials.new("rothr")
material.use_nodes = True
picture = material.node_tree.nodes.new("ShaderNodeTexImage")
picture.image = bpy.data.images.load(name + ".png")
shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
shader.inputs["Roughness"].default_value = 0.8
material.node_tree.links.new(picture.outputs["Color"], shader.inputs["Base Color"])
for thing in bpy.data.objects:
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
