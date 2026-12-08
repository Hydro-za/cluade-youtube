import bpy
from mathutils import Vector

def aim_camera(camera_obj, target):
    direction = Vector(target) - camera_obj.location
    camera_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

def animate_push_in(camera_obj, start_frame, end_frame, distance=0.5):
    original = camera_obj.location.copy()
    direction = (camera_obj.rotation_euler.to_matrix() @ Vector((0, 0, -1))).normalized()
    camera_obj.location = original
    camera_obj.keyframe_insert(data_path="location", frame=start_frame)
    camera_obj.location = original + direction * distance
    camera_obj.keyframe_insert(data_path="location", frame=end_frame)
