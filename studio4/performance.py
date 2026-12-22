"""Standalone full-body action test. Keep the 720-frame story unchanged."""
from motion import *

def reach(rig,f,prefix,first,second,last,goal,pole,end_orientation,spine=Quaternion()):
    bones=rig.data.bones
    a,b= (bones[prefix+part] for part in [first,second])
    u=(goal-a.head_local).normalized()
    v=(pole-u.dot(pole)*u).normalized()
    length=min((goal-a.head_local).length,a.length+b.length-.0001)
    along=(a.length**2-b.length**2+length**2)/(2*length)
    mid=a.head_local+along*u+v*math.sqrt(max(0,a.length**2-along**2))
    q=(a.tail_local-a.head_local).rotation_difference(mid-a.head_local)
    r=(q@(b.tail_local-b.head_local)).rotation_difference(goal-mid)@q
    rotate(rig,prefix+first,q,spine,f)
    rotate(rig,prefix+second,r,q,f)
    rotate(rig,prefix+last,end_orientation if end_orientation is not None else r,r,f)

def demo(out):
    bpy.ops.wm.open_mainfile(filepath=str(out/'Character.blend'))
    s=bpy.context.scene
    stage('Portrait')
    rig=s.objects['Alex | Body'];root=s.objects['Alex | Root']
    skin=s.objects['Alex | Dermis']
    eye=[s.objects[n] for n in ('Eye pivot','Eye pivot.001')]
    brow=[s.objects[n] for n in ('Brow control','Brow control.001')]
    a=(root,rig,skin,eye,brow,s.objects['Mandible'],s.objects['Alex | Head mount'])
    # Separate take in its own project. Preserve the mesh, materials and garment weighting.
    for o in list(s.objects):
        o.animation_data_clear()
    skin.data.shape_keys.animation_data_clear()
    for k in skin.data.shape_keys.key_blocks:k.value=0
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    s.objects['Pink gum | Stick'].hide_render=True
    s.objects['Pink gum | Stick'].hide_viewport=True
    s.timeline_markers.clear()
    s.frame_end=48
    cam=shot('Two strides',1,(0,0,.845),(.56,-1,.09),2.16,1.30)
    s.camera=cam
    for f in range(1,49):
        n=f-1;phase=n*tau/24
        travel=-n*.042
        sway=.018*sin(phase)
        height=-.033-.019*cos(2*phase)
        key(root,f,(sway,travel,height))
        view(cam,f,(0,travel-.05,.845),(.56,-1,.09),2.16)
        cam['center']=(0,travel,.845)
        cam.keyframe_insert(data_path='["center"]',frame=f)
        torso=Euler((.027,.024*sin(phase),-.067*cos(phase))).to_quaternion()
        rotate(rig,'Spine1',torso,Quaternion(),f)
        expression(a,f,.06,.38,blink=exp(-((n-19)/1.7)**2),look=(.1,-.10),tilt=(-1,0,4*cos(phase)))
        for side,k,offset in [('Right',-1,0),('Left',1,12)]:
            u=(n+offset)%24
            t=max(0,(u-12)/12)
            stride=.042*(u-6)-1.008*t*t*(3-2*t)
            clearance=.116*sin(pi*t)**2
            ankle=V((k*.100-sway,stride-.019,.073+clearance-height))
            reach(rig,f,side,'UpLeg','Leg','Foot',ankle,V((k*.12,-1,0)),Euler((.22*sin(t*tau),0,0)).to_quaternion())
            wrist=V((k*.253,-.086+.119*cos(u*tau/24),.927+.022*cos(phase*2)))
            reach(rig,f,side,'Arm','ForeArm','Hand',wrist,V((k*.49,1,0)),None,torso)
    s.frame_set(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Walk.blend'),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(out/'Walk.blend'))
    s=bpy.context.scene
    lens=Lens(360,640)
    distances=[]
    frames=[]
    for f in range(1,49):
        s.frame_set(f)
        b=s.objects['Alex | Body']
        side='Right' if (f-1)%24<12 else 'Left'
        p=b.matrix_world@b.pose.bones[side+'Foot'].head
        if (f-1)%12:distances.append((p-prev).length)
        prev=p
        if f in [1,5,9,13,17,21]:
            frames.append(np.array(Image.fromarray(lens.draw(f)).resize((218,388))))
    Image.fromarray(np.hstack(frames)).save(out/'Walk.jpg',quality=95)
    print('Maximum support ankle drift, m',max(distances))
    assert max(distances)<.001
    (out/'Stride.json').write_text(json.dumps(dict(frames=48,max_support_ankle_step_m=max(distances)),indent=2))
if __name__=='__main__':demo(Path(sys.argv[1]).resolve())
