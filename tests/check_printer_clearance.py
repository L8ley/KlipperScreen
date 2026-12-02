"""Check the editable printer models with Blender's world-space mesh intersection test."""

from itertools import combinations
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

ASSETS = Path(__file__).resolve().parents[1] / "ks_includes" / "assets"
LEAD_SCREW = {"Lead screw cores", "Lead screw threads"}
COMMON_SHAFTS = {"Y guide shafts", "Z guide shafts"} | LEAD_SCREW
CHECKED_PARTS = {
    "corexy": COMMON_SHAFTS | {"Timing belts"},
    "bedslinger": COMMON_SHAFTS | {"X guide shafts", "belt"},
    "delta": {"Delta arm tubes", "Hinge pins"},
}
# The belts touch their pulleys and clamps. The GLBs group these surfaces by material.
BELT_CONTACTS = {
    "corexy": ({"Timing belts", "graphite"}, {"Timing belts", "gunmetal"}),
    "bedslinger": ({"belt", "dark"}, {"belt", "gunmetal"}),
}


def world_surface(obj):
    vertices = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    faces = [tuple(face.vertices) for face in obj.data.polygons]
    return BVHTree.FromPolygons(vertices, faces)


def check_clearance(model, scene):
    meshes = {obj.name: obj for obj in scene.objects if obj.type == "MESH"}
    checked = CHECKED_PARTS[model]
    missing = checked.difference(meshes)
    if missing:
        raise ValueError(f"{model} is missing motion hardware: {', '.join(sorted(missing))}")

    surfaces = {name: world_surface(obj) for name, obj in meshes.items()}
    collisions = []
    for first, second in combinations(surfaces, 2):
        pair = {first, second}
        # The thread root and the screw body are two surfaces of the same physical screw.
        if pair.isdisjoint(checked) or pair == LEAD_SCREW or pair in BELT_CONTACTS.get(model, ()):
            continue
        if surfaces[first].overlap(surfaces[second]):
            collisions.append(f"{first} intersects {second}")
    if collisions:
        raise ValueError(f"{model}: " + ", ".join(collisions))


if __name__ == "__main__":
    for model in CHECKED_PARTS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(ASSETS / model / f"{model}.glb"))
        check_clearance(model, bpy.context.scene)
