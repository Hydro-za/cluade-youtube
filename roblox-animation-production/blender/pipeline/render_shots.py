import bpy
from pathlib import Path

scene = bpy.context.scene
root = Path(bpy.data.filepath).resolve().parents[1] if bpy.data.filepath else Path.cwd()
render_dir = root / "output" / "frames"
render_dir.mkdir(parents=True, exist_ok=True)
scene.render.image_settings.file_format = "PNG"
scene.render.resolution_percentage = 100
scene.render.filepath = str(render_dir / "frame_")
bpy.ops.render.render(animation=True)
print("Rendered image sequence to:", render_dir)
