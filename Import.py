bl_info = {
    "name": "Import Rigid Body JSON",
    "author": "Assistant",
    "version": (1, 0),
    "blender": (3, 2, 0),
    "location": "File > Import > Rigid Body Scene (.json)",
    "description": "Imports a JSON file containing objects with rigid body physics",
    "category": "Import-Export",
}

import bpy
import json
import math
from bpy_extras.io_utils import ImportHelper
from bpy.props import StringProperty
from bpy.types import Operator

def get_view3d_area():
    """Helper function to find the 3D Viewport.
    Rigid Body operators require a 3D view context to run properly."""
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                return window, area
    return None, None

def import_rigid_body_json(filepath):
    # Load the JSON data
    with open(filepath, 'r') as file:
        data = json.load(file)

    window, area = get_view3d_area()
    if not window or not area:
        print("Error: A 3D Viewport is required to add Rigid Bodies.")
        return {'CANCELLED'}

    # Use context override to bypass context errors when running from File Browser
    with bpy.context.temp_override(window=window, area=area):
        
        # 1. Ensure a Rigid Body World exists in the scene
        if bpy.context.scene.rigidbody_world is None:
            bpy.ops.rigidbody.world_add()

        # 2. Iterate over the JSON items and spawn objects
        for item in data:
            obj_name = item.get("name", "PhysicsObject")
            obj_type = item.get("type", "CUBE").upper()
            
            # Location, Rotation (converted from degrees to radians), and Scale
            loc = item.get("location",[0.0, 0.0, 0.0])
            rot_deg = item.get("rotation", [0.0, 0.0, 0.0])
            rot_rad =[math.radians(r) for r in rot_deg]
            scale = item.get("scale",[1.0, 1.0, 1.0])

            # Spawn the base geometry
            if obj_type == "CUBE":
                bpy.ops.mesh.primitive_cube_add(location=loc)
            elif obj_type == "SPHERE":
                bpy.ops.mesh.primitive_uv_sphere_add(location=loc)
            elif obj_type == "PLANE":
                bpy.ops.mesh.primitive_plane_add(location=loc)
            else:
                print(f"Unsupported shape type: {obj_type}")
                continue

            # Grab the newly created object to configure it
            obj = bpy.context.active_object
            obj.name = obj_name
            obj.rotation_euler = rot_rad
            obj.scale = scale

            # 3. Add Rigid Body Component
            bpy.ops.rigidbody.object_add()

            # 4. Apply Physics Parameters
            phys = item.get("physics", {})
            if obj.rigid_body:
                # ACTIVE (falls with gravity) or PASSIVE (static collision)
                obj.rigid_body.type = phys.get("type", "ACTIVE").upper()
                
                # Collision shape: BOX, SPHERE, CONVEX_HULL, MESH, etc.
                obj.rigid_body.collision_shape = phys.get("shape", "CONVEX_HULL").upper()
                
                # Mass (Only applies to ACTIVE bodies)
                if obj.rigid_body.type == "ACTIVE":
                    obj.rigid_body.mass = phys.get("mass", 1.0)
                
                # Surface Response
                obj.rigid_body.friction = phys.get("friction", 0.5)
                obj.rigid_body.restitution = phys.get("restitution", 0.0) # Restitution = bounciness

    return {'FINISHED'}


class IMPORT_OT_rigid_body_json(Operator, ImportHelper):
    """Import a JSON file with Rigid Body Physics data"""
    bl_idname = "import_scene.rigid_body_json"
    bl_label = "Import Rigid Body JSON"
    bl_options = {'REGISTER', 'UNDO'}

    # Filter to only show .json files in the file browser
    filename_ext = ".json"
    filter_glob: StringProperty(
        default="*.json",
        options={'HIDDEN'},
        maxlen=255,
    )

    def execute(self, context):
        return import_rigid_body_json(self.filepath)


def menu_func_import(self, context):
    self.layout.operator(IMPORT_OT_rigid_body_json.bl_idname, text="Rigid Body Scene (.json)")


def register():
    bpy.utils.register_class(IMPORT_OT_rigid_body_json)
    bpy.types.TOPBAR_MT_file_import.append(menu_func_import)


def unregister():
    bpy.utils.unregister_class(IMPORT_OT_rigid_body_json)
    bpy.types.TOPBAR_MT_file_import.remove(menu_func_import)


if __name__ == "__main__":
    register()
