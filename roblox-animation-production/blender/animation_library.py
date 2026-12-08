import math

def walk(torso, start=1, end=48, distance=1.5):
    base=torso.location.copy(); torso.keyframe_insert(data_path='location',frame=start)
    torso.location.x=base.x+distance; torso.keyframe_insert(data_path='location',frame=end)
    for f in range(start,end+1,6):
        torso.location.z=base.z+(.06 if (f//6)%2 else 0); torso.keyframe_insert(data_path='location',frame=f)

def reaction(torso,start=1,end=24):
    torso.rotation_euler.y=0; torso.keyframe_insert(data_path='rotation_euler',frame=start)
    torso.rotation_euler.y=math.radians(-8); torso.keyframe_insert(data_path='rotation_euler',frame=start+6)
    torso.rotation_euler.y=0; torso.keyframe_insert(data_path='rotation_euler',frame=end)

def idle(torso,start=1,end=48):
    for f,z in ((start,0),((start+end)//2,.035),(end,0)):
        torso.location.z=z; torso.keyframe_insert(data_path='location',frame=f)
