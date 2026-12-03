"""HELD engineering proof: actual MPFB skin deformation, not a production character."""
import bpy
import json
import math
import sys
import time
from pathlib import Path
from mathutils import Vector

OUT = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)


def material(name, color, roughness, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = roughness
    p.inputs["Metallic"].default_value = metal
    return m


def block(name, loc, scale, mat, bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    m = o.modifiers.new("Stone edge wear", "BEVEL")
    m.width, m.segments = bevel, 2
    o.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return o


def target(obj, at):
    obj.rotation_euler = (Vector(at) - obj.location).to_track_quat("-Z", "Y").to_euler()


def light(name, loc, power, color, size, at):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.color, data.shape, data.size = power, color, "DISK", size
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    o.location = loc
    target(o, at)
    return o


def positions(mesh):
    deps = bpy.context.evaluated_depsgraph_get()
    ev = mesh.evaluated_get(deps)
    temp = ev.to_mesh()
    try:
        return [v.co.copy() for v in temp.vertices]
    finally:
        ev.to_mesh_clear()


def main():
    started = time.monotonic()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    human = HumanService.create_human()
    human.name = "MPFB neutral rig test — not a deity or final character"
    rig = HumanService.add_builtin_rig(human, "default")
    if rig is None or not any(m.type == "ARMATURE" for m in human.modifiers):
        raise RuntimeError("MPFB weighted rig was not created")
    bronze = material("Neutral bronze rig-test material", (.22, .105, .045), .38, .72)
    human.data.materials.clear()
    human.data.materials.append(bronze)
    for p in human.data.polygons:
        p.use_smooth = True
        p.material_index = 0
    sub = human.modifiers.new("Smooth silhouette", "SUBSURF")
    sub.levels = sub.render_levels = 1
    # Render only a cropped upper-body study, not a finished costumed character.
    keys = {"head": (0.12, -.12, .15), "upperarm01.L": (.22, .10, -.23),
            "lowerarm01.L": (.23, -.1, .10)}
    for name, angles in keys.items():
        bone = rig.pose.bones[name]
        bone.rotation_mode = "XYZ"
        for frame, amount in ((1, 0), (15, .65), (30, 1), (45, .25), (60, 0)):
            bone.rotation_euler = tuple(a * amount for a in angles)
            bone.keyframe_insert(data_path="rotation_euler", frame=frame)
    scene = bpy.context.scene
    scene.frame_set(1)
    p0 = positions(human)
    scene.frame_set(30)
    p1 = positions(human)
    if len(p0) != len(p1) or len(p0) < 1000:
        raise RuntimeError("Invalid evaluated human geometry")
    moved = sum((a-b).length > .002 for a,b in zip(p0,p1))
    max_delta = max((a-b).length for a,b in zip(p0,p1))
    if moved < 100 or max_delta < .02:
        raise RuntimeError("Insufficient bone-driven mesh deformation")
    # Original stone set; no external downloaded texture assets.
    sandstone = material("Weathered sandstone", (.25,.15,.085), .83)
    nodes = sandstone.node_tree.nodes
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 28
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .32
    bump.inputs["Distance"].default_value = .06
    sandstone.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    sandstone.node_tree.links.new(bump.outputs["Normal"], nodes.get("Principled BSDF").inputs["Normal"])
    block("Stone floor", (0,0,-.15), (10,10,.3), sandstone)
    for x in (-1.45,1.45):
        for y in (1.1,2.8):
            block("Pillar shaft", (x,y,1.55), (.32,.32,3.1), sandstone)
            for z in (.15,2.85,3.05):
                block("Pillar carved band", (x,y,z), (.54,.54,.16), sandstone)
    block("Temple lintel", (0,1.1,3.25), (3.6,.5,.25), sandstone)
    block("Rear wall", (0,3.3,1.6), (6,.3,3.2), sandstone)
    # Fixed camera so motion cannot be attributed to camera movement.
    scene.frame_set(1)
    coords = positions(human)
    top = max((human.matrix_world @ p).z for p in coords)
    at = (0,0,top-.24)
    bpy.ops.object.camera_add(location=(.32,-2.5,top-.16))
    camera = bpy.context.object
    target(camera, at)
    camera.data.lens = 70
    scene.camera = camera
    light("Warm devotional key", (-2,-2,3.3), 580, (1,.66,.35), 2, at)
    light("Cool fill", (2,-1,2.2), 160, (.47,.62,1), 2, at)
    light("Golden rim", (0,1,3), 850, (1,.8,.45), 1.5, at)
    scene.world = bpy.data.worlds.new("Dark warm ambient")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .18
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.resolution_x, scene.render.resolution_y = 1080,1920
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.frame_start, scene.frame_end = 1,60
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    if "--setup-only" in sys.argv[sys.argv.index("--")+2:]:
        scene.frame_set(1)
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"rig-test.blend"))
        return
    scene.render.filepath = str(OUT/"keyframe.png")
    scene.frame_set(30)
    before = time.monotonic()
    bpy.ops.render.render(write_still=True)
    key_seconds = time.monotonic()-before
    scene.render.resolution_percentage = 50
    scene.render.filepath = str(OUT/"frame-")
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"rig-test.blend"))
    before = time.monotonic()
    bpy.ops.render.render(animation=True)
    render_seconds = time.monotonic()-before
    report = {"status":"HELD_ENGINEERING_ONLY", "blender":bpy.app.version_string,
              "engine":"CYCLES_CPU", "camera_fixed":True, "bone_names":list(keys),
              "bone_count":len(rig.pose.bones), "vertices":len(p0),
              "deformed_vertices":moved, "max_deformation_m":max_delta,
              "frame_count":60,"fps":30,"preview_resolution":[540,960],
              "keyframe_resolution":[1080,1920],"keyframe_seconds":key_seconds,
              "animation_seconds":render_seconds,"elapsed_seconds":time.monotonic()-started,
              "visual_style_approved":False,"publication_approved":False}
    (OUT/"motion-report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
