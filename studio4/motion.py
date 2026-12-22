from direct import *
def basis(u,v):
    x=u.normalized();z=x.cross(v).normalized();y=z.cross(x)
    return Matrix([x,y,z]).transposed().to_quaternion()
def rotate(rig,name,q,parent,f):
    b=rig.pose.bones[name]
    rest=b.bone.matrix_local.to_quaternion()
    b.rotation_quaternion=rest.inverted()@parent.inverted()@q@rest
    b.keyframe_insert(data_path='rotation_quaternion',frame=f)

def perform(a,f,grip,relax,progress):
    rig=a[1];bones=rig.data.bones
    pos=lambda n:bones['Right'+n].head_local
    d=lambda n:bones['Right'+n].tail_local-pos(n)
    handBasis=basis(pos('HandMiddle1')-pos('Hand'),pos('HandIndex1')-pos('HandPinky1'))
    dst=basis(V((.54,.42,.63)),V((-.47,-.54,.75)))
    dst=dst.slerp(basis(V((.2,-.35,-1)),V((0,-1,.1))),relax)
    hand=dst@handBasis.inverted()
    wrist=V(grip)-dst@V((.121,.042,-.058))
    shoulder=pos('Arm');u=(wrist-shoulder).normalized()
    left=V((-.86,-.58,-1));v=(left-left.dot(u)*u).normalized()
    ab=d('Arm').length;bc=d('ForeArm').length;ac=min(ab+bc-.0001,(wrist-shoulder).length)
    along=(ab**2-bc**2+ac**2)/(2*ac)
    elbow=shoulder+along*u+v*math.sqrt(max(0,ab*ab-along*along))
    upper=d('Arm').rotation_difference(elbow-shoulder)
    fore=(upper@d('ForeArm')).rotation_difference(wrist-elbow)@upper
    rotate(rig,'RightArm',upper,Quaternion(),f)
    rotate(rig,'RightForeArm',fore,upper,f)
    rotate(rig,'RightHand',hand,fore,f)
    for j,finger in enumerate(['Index','Thumb','Middle','Ring','Pinky']):
        par=hand
        directions=[[(.69,.35,-.66),(-.12,.12,-1),(-.86,-.18,-.45)],[(.7,.45,-.65),(.66,.02,-.73),(1,-.23,-.03)]]
        for i in range(3):
            n='Hand'+finger+str(i+1)
            if j<2:vec=V(directions[j][i])
            else:vec=V([(.34,.07,-1),(-.83,.08,-.61),(-1,.09,.28)][i])
            target=(dst@vec.normalized()).lerp((hand@d(n)).normalized(),relax*.9)
            rot=(hand@d(n)).rotation_difference(target)@hand
            rotate(rig,'Right'+n,rot,par,f);par=rot
    joint(rig,'LeftArm',(-6+progress*9,39-progress*11,3),f)
    joint(rig,'LeftForeArm',(-12-progress*36,3,13),f)
    joint(rig,'LeftHand',(0,0,8*progress),f)
    for name in ['Middle','Index','Ring','Pinky']:
        for i in [1,2,3]:joint(rig,'LeftHand'+name+str(i),(-8*progress,0,-6),f)
    for name,sign in [('Left',1),('Right',-1)]:
        joint(rig,name+'UpLeg',(-2*sign*progress,sign*1.7,0),f)
        joint(rig,name+'Leg',(3*progress,0,0),f)
    joint(rig,'Spine1',(1.8*progress,1.9*progress,1.8*progress),f)

def cast(a):
    gum=block('Pink gum | Stick',(0,0,0),(.024,.052,.009),GUM,None,'box',.0028)
    gum.rotation_euler=(.19,-.5,-.53)
    for f,grip,relax,progress,scale in [
        (1,(-.095,-.271,1.493),0,0,1),(11,(-.068,-.246,1.525),0,0,1),
        (21,(-.028,-.196,1.548),0,0,1),(26,(-.015,-.174,1.559),0,0,.89),
        (29,(-.014,-.18,1.561),0,0,.0),(41,(-.128,-.28,1.43),.16,0,0),
        (63,(-.219,-.26,1.05),.91,0,0),(80,(-.234,-.192,.872),1,.08,0),
        (100,(-.225,-.191,.87),1,.28,0),(148,(-.23,-.15,.86),1,.12,0),
        (563,(-.235,-.18,.886),1,0,0),(605,(-.222,-.20,.959),1,.34,0),
        (628,(-.244,-.37,1.22),.51,1,0),(654,(-.235,-.28,1.13),.61,.57,0),
        (692,(-.219,-.193,.95),1,.14,0),(720,(-.222,-.191,.949),1,.22,0)]:
        perform(a,f,grip,relax,progress)
        key(gum,f,V(grip)+V((.006,.012,.003)),scale=(scale,)*3)
    for f in range(1,721,1):
        if 151<f<556:continue
        def at(*pairs):return float(np.interp(f,*zip(*pairs)))
        def bell(m,w):return exp(-((f-m)/w)**2)
        blink=sum(bell(m,1.62) for m in (24,69,94,123,580,627,656,706))
        chew=at((27,0),(33,1),(59,1),(67,0))
        gulp=bell(72,4)
        opening=at((1,.21),(12,.36),(21,.58),(25,.61),(30,0),(645,0),(664,.15),(680,.2),(720,.27))
        smile=at((1,.48),(14,.34),(24,.08),(30,0),(570,0),(607,.12),(629,.51),(651,.39),(680,.84),(720,.96))
        puff=chew*(.64+.29*cos((f-34)*.565))
        lookx=at((1,-.185),(24,-.09),(29,-.125),(51,-.10),(55,.14),(68,.11),(79,0),(568,0),(585,.25),(607,-.09),(644,.17),(720,.127))
        lookz=at((1,-.20),(18,-.22),(25,-.09),(53,-.05),(57,.02),(74,-.12),(81,-.175),(568,-.23),(593,-.07),(645,-.065),(720,-.115))
        pitch=at((1,1),(11,0),(23,0),(30,0),(55,3),(65,0),(71,-6),(80,0),(87,8),(112,10),(563,8),(603,0),(653,1),(720,-3))
        nod=at((1,0),(35,2),(56,-4),(86,1),(567,0),(629,4),(665,-3),(710,-8))
        yaw=at((1,0),(29,0),(58,-6),(79,2),(565,0),(604,0),(612,-12),(619,10),(627,-8),(638,0),(675,4),(720,6))
        expression(a,f,opening,smile,puff,gulp,min(1,blink),.32+bell(86,10)*.66+bell(615,12)*.39,
                   (lookx,lookz),(pitch+chew*1.6*sin(.565*f),nod,yaw),chew*(.125+.1*sin(f*.565))+.21*gulp,chew*(.5+.5*sin((f-34)*.565)))

def hero(r):
    first,last=r['start'],r['end']
    start,end={
        'offer':(((-.054,-.147,1.50),(.46,-1,.04),.71),((-.024,-.135,1.577),(.51,-1,.01),.47)),
        'chew':(((0,-.115,1.597),(.67,-1,.07),.416),((0,-.108,1.61),(.36,-1,.06),.417)),
        'gulp':(((0,-.106,1.58),(.17,-1,-.04),.422),((0,-.103,1.553),(-.17,-1,.12),.55)),
        'myth':(((0,-.064,1.433),(-.22,-1,.1),.849),((0,-.09,1.345),(0,-1,0),.91)),
        'days':(((0,-.1,1.38),(-.22,-1,.18),.99),((0,-.12,1.48),(.1,-1,0),.74)),
        'shake':(((0,-.09,1.431),(-.28,-1,0),.975),((0,-.064,1.42),(.04,-1,0),.962)),
        'smile':(((0,-.089,1.563),(.46,-1,0),.548),((0,-.09,1.607),(.33,-1,.02),.446))
    }[r['kind']]
    cam=shot(r['kind'],first,*start,span=.604)
    view(cam,last,*end)
def proof(out):
    sc=setup();a=make();cast(a)
    plan=json.loads((out/'beats.json').read_text())
    for row in plan[:4]+plan[-3:]:hero(row)
    lens=Lens(288,512)
    pics=[lens.draw(f) for f in [1,12,22,26,40,73,88,120,580,620,671,720]]
    Image.fromarray(np.vstack([np.hstack(pics[i:i+4]) for i in range(0,12,4)])).save(out/'pose.jpg',quality=94)
if __name__=='__main__':proof(Path('build/gum'))
