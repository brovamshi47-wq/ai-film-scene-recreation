from actor import *
from world import joint
from PIL import Image
from photo import Lens
def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.render.fps=24;sc.frame_end=720
    sc.render.engine='CYCLES';sc.cycles.samples=10
    sc.render.resolution_x=720;sc.render.resolution_y=1280;sc.render.resolution_percentage=100
    sc.world=bpy.data.worlds.new('Daylight');sc.world.color=(.62,.86,1.)
    for code in [HAIR,'393134','5D5353','211A1E','4F3933','C3B8B3','322426']:mat(code,.36,mode=2)
    for code in ['F6EDE4','673616','190E0E',GUM]:mat(code,.74,mode=3)
    mat(TOP,mode=4);mat(SKIN,.18,mode=1);mat('FFFFFF',emit=.8,mode=6)
    return sc
def shot(name,f,target,angle,size,span=.42):
    c=bpy.data.cameras.new(name);c.sensor_fit='VERTICAL';c.sensor_height=36;c.lens=72;c.clip_start=.005;c.clip_end=5
    cam=item(name,c);cam['center']=target;cam['span']=span
    view(cam,f,target,angle,size)
    s=bpy.context.scene
    s.timeline_markers.new(name,frame=f).camera=cam
    if not s.camera:s.camera=cam
    return cam
def view(cam,f,target,angle,size):
    aim=V(angle).normalized()
    key(cam,f,V(target)+aim*size*2,(-aim).to_track_quat('-Z','Y').to_euler())
def expression(actor,f,open=0,smile=0,puff=0,swallow=0,blink=0,brow=0,look=(0,0),tilt=(0,0,0),purse=0,chewing=0):
    root,rig,ob,eyes,brows,lower,skull=actor
    def setval(name,v):
        b=ob.data.shape_keys.key_blocks[name];b.value=v;b.keyframe_insert(data_path='value',frame=f)
    for n,v in [('Masticate',chewing),('Seal',max(0,1-open*9)),('mouth-open',open),('mouth-corner-puller',smile),('mouth-pursing',purse),('Bolus -1',max(0,puff)),('Bolus 1',max(0,-puff)),('Swallow',swallow)]:setval(n,v)
    for j,side in enumerate(['right','left']):
        setval('eye-'+side+'-closure',blink)
        setval('eyebrows-'+side+'-up',brow)
        key(brows[j],f,(0,0,.006*brow))
        key(eyes[j],f,p=(eyes[j].location.x,-.130+.003*blink,1.640),r=(-look[1],0,look[0]+(.042 if j==0 else -.042)))
    key(lower,f,(-.003*chewing,.01*open+.002*chewing,-.023*open-.0068*chewing))
    joint(rig,'Head',tilt,f)
def test(out):
    sc=setup()
    actor=make()
    for i,(angle,values) in enumerate([((.64,-1,0),dict(puff=1,look=(-.24,0))),((0,-1,.05),dict(look=(0,-.3),brow=1,tilt=(5,0,0))),((.35,-1,.08),dict(open=.30,smile=1,tilt=(2,-9,0))),((.58,-1,0),dict(open=.46,smile=.35)),((0,-1,0),dict(blink=1)),((0,-1,.12),dict())]):
        shot(str(i),i+1,(0,-.082,1.606 if i!=5 else 1.484),angle,.41 if i!=5 else .74)
        expression(actor,i+1,**values)
    render=Lens(360,640)
    images=[render.draw(f) for f in range(1,7)]
    Image.fromarray(np.vstack([np.hstack(images[:3]),np.hstack(images[3:])])).save(out/'Test.jpg',quality=94)
if __name__=='__main__':test(Path('build/gum'))
