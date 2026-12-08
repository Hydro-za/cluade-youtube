import bpy
s=bpy.context.scene; issues=[]
if s.camera is None: issues.append('No active camera')
if not any(o.type=='LIGHT' for o in s.objects): issues.append('No lights in scene')
if s.frame_end<=s.frame_start: issues.append('Invalid frame range')
if s.render.resolution_x<720 or s.render.resolution_y<1280: issues.append('Below 720x1280 preview resolution')
print('BASIC SCENE CHECK')
for i in issues: print('CHECK:',i)
if not issues: print('Basic checks passed. Manually review motion, faces, audio, and licences.')
