import bpy, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path: sys.path.append(str(HERE))
from common import clear_scene,set_profile,mat,cube,camera,area_light
from character_builder import build_character
from face_library import set_emotion
from animation_library import walk,idle
clear_scene(); set_profile(); s=bpy.context.scene; s.frame_start=1; s.frame_end=144
floor=mat('Ground',(.18,.22,.27)); wall=mat('SchoolWall',(.36,.42,.52)); glass=mat('WindowBlue',(.1,.32,.5),.25)
cube('Ground',(0,0,-.12),(16,12,.2),floor); cube('SchoolBuilding',(0,3,2.5),(12,.5,5),wall)
for x in (-4,-2,0,2,4): cube('Window',(x,2.72,2.8),(1.3,.08,1.6),glass)
kai=build_character('Kai',-1.2,0,(.025,.025,.04)); bully=build_character('Bully',1.2,0,(.35,.04,.035))
set_emotion('Kai','sad'); set_emotion('Bully','angry'); walk(kai['torso'],1,72,1.0); idle(bully['torso'],1,144)
area_light('KeyLight',(0,-5,8),(0,0,1.5),1500,7); area_light('RimLight',(4,3,6),(0,0,1.5),1100,5)
camera('Camera_Main',(4,-11,4),(0,0,1.7),48); s.frame_set(1)
print('Demo scene created. Press F12 for still render or Render > Render Animation.')
