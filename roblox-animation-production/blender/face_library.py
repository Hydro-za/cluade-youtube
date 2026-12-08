import bpy
# Colour-coded emotion marker placeholder. Replace with licensed face decals/textures for production.
EMOTIONS={'neutral':(.1,.1,.1,1),'happy':(.95,.72,.08,1),'sad':(.1,.25,.75,1),'angry':(.8,.05,.03,1),'surprised':(.75,.2,.7,1),'scared':(.15,.55,.75,1)}

def set_emotion(character_prefix, emotion='neutral'):
    name=character_prefix+'_EmotionMarker'; obj=bpy.data.objects.get(name)
    if obj is None:
        bpy.ops.mesh.primitive_plane_add(size=.22,location=(0,-.296,2.38),rotation=(1.5708,0,0)); obj=bpy.context.object; obj.name=name
    m=bpy.data.materials.get(name+'_Mat') or bpy.data.materials.new(name+'_Mat'); m.diffuse_color=EMOTIONS.get(emotion,EMOTIONS['neutral'])
    obj.data.materials.clear(); obj.data.materials.append(m); return obj
