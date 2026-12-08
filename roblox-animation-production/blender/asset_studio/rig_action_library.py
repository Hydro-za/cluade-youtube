"""Pose-based actions for rigs created by rig_characters.py."""
import math
import bpy

def animate_rig(rig, action="idle", start=1, end=24, distance=0.0):
    if rig.type!="ARMATURE": raise TypeError("Expected an armature object")
    pb=rig.pose.bones
    required=("spine","head","upper_arm.L","upper_arm.R","thigh.L","thigh.R")
    missing=[n for n in required if n not in pb]
    if missing: raise ValueError("Rig missing bones: "+", ".join(missing))
    scene=bpy.context.scene
    initial_location=rig.location.copy()
    scene.frame_set(start)
    for f in range(start,end+1):
        t=(f-start)/max(1,end-start)*2*math.pi
        phase=(f-start)/max(1,end-start)
        for b in pb: b.rotation_mode="XYZ"; b.rotation_euler=(0,0,0)
        if action in ("walk","run"):
            rate=2 if action=="run" else 1
            amp=.62 if action=="run" else .42
            for side,sign in (("L",1),("R",-1)):
                pb["upper_arm."+side].rotation_euler.x=amp*math.sin(t*rate+ (math.pi if sign<0 else 0))
                pb["thigh."+side].rotation_euler.x=-amp*math.sin(t*rate+ (math.pi if sign<0 else 0))
            pb["spine"].location.z=.035*abs(math.sin(t*rate))
            rig.location.x=initial_location.x+distance*phase
        elif action=="jump":
            lift=math.sin(math.pi*phase)
            rig.location=initial_location.copy(); rig.location.z=initial_location.z+1.15*lift
            pb["upper_arm.L"].rotation_euler.x=-1.25
            pb["upper_arm.R"].rotation_euler.x=-1.25
            pb["thigh.L"].rotation_euler.x=.35
            pb["thigh.R"].rotation_euler.x=.35
        elif action=="talk":
            pb["upper_arm.R"].rotation_euler.x=-.75+.12*math.sin(t*2)
            pb["head"].rotation_euler.x=.06*math.sin(t*2)
            pb["head"].rotation_euler.z=.035*math.sin(t)
        elif action=="celebrate":
            pb["upper_arm.L"].rotation_euler.x=math.pi
            pb["upper_arm.R"].rotation_euler.x=math.pi
            rig.location=initial_location.copy(); rig.location.z=initial_location.z+.10*abs(math.sin(t*2))
        elif action=="fall":
            pb["spine"].rotation_euler.y=1.35*math.sin(math.pi*phase)
            rig.location=initial_location.copy(); rig.location.z=initial_location.z-.35*math.sin(math.pi*phase)
        elif action=="react":
            pb["head"].rotation_euler.x=-.20*math.sin(math.pi*phase)
            pb["upper_arm.L"].rotation_euler.x=-.85*math.sin(math.pi*phase)
            pb["upper_arm.R"].rotation_euler.x=-.85*math.sin(math.pi*phase)
        elif action=="idle":
            pb["spine"].location.z=.025*math.sin(t)
            pb["head"].rotation_euler.z=.025*math.sin(t)
        else: raise ValueError("Unsupported action: "+action)
        for b in pb:
            b.keyframe_insert(data_path="rotation_euler",frame=f,group=b.name)
            if b.name=="spine": b.keyframe_insert(data_path="location",frame=f,group=b.name)
        rig.keyframe_insert(data_path="location",frame=f,group="Root Motion")
    if rig.animation_data and rig.animation_data.action:
        for fc in rig.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation="BEZIER"
    return {"action":action,"start":start,"end":end}
