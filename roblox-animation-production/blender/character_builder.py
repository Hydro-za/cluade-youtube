from common import cube, mat

def build_character(name='Kai', x=0, y=0, outfit=(.025,.025,.04), skin=(.72,.48,.32), hair=(.06,.025,.01)):
    cloth=mat(name+'_Clothes',outfit); skinmat=mat(name+'_Skin',skin); hairmat=mat(name+'_Hair',hair); shoe=mat(name+'_Shoes',(.01,.01,.015))
    parts={}
    parts['torso']=cube(name+'_Torso',(x,y,1.65),(.85,.42,.9),cloth)
    parts['head']=cube(name+'_Head',(x,y,2.38),(.62,.58,.62),skinmat)
    parts['hair']=cube(name+'_Hair',(x,y-.01,2.72),(.67,.61,.20),hairmat)
    parts['arm_l']=cube(name+'_Arm_L',(x-.55,y,1.68),(.24,.35,.82),skinmat)
    parts['arm_r']=cube(name+'_Arm_R',(x+.55,y,1.68),(.24,.35,.82),skinmat)
    parts['leg_l']=cube(name+'_Leg_L',(x-.22,y,.72),(.30,.38,.85),cloth)
    parts['leg_r']=cube(name+'_Leg_R',(x+.22,y,.72),(.30,.38,.85),cloth)
    parts['shoe_l']=cube(name+'_Shoe_L',(x-.22,y-.1,.22),(.34,.55,.22),shoe)
    parts['shoe_r']=cube(name+'_Shoe_R',(x+.22,y-.1,.22),(.34,.55,.22),shoe)
    for k,o in parts.items():
        if k!='torso':
            mw=o.matrix_world.copy(); o.parent=parts['torso']; o.matrix_world=mw
    return parts
