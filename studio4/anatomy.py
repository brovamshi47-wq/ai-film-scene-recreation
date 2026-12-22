"""Original explanatory sections. Distances, time and the bolus are enlarged."""
from direct import *
from mathutils import noise
WALL='E67265';LINING='C74554';RIM='FFB393';MUSCLE='E99081'
def path(nodes,n=12):
    return spline(np.array(nodes)*.001,n)
def tube(name,guide,color,axis=(0,1,0),inside=False,section=False,folds=0,seg=34):
    v=[];f=[]
    pts=guide[:,:3]
    d=np.gradient(pts,axis=0)
    x=np.cross(d,axis);x=x/np.linalg.norm(x,axis=1)[:,None]
    y=np.cross(d,x);y=y/np.linalg.norm(y,axis=1)[:,None]
    # x is lateral and y points toward the viewer. Expose the rear wall.
    angles=np.linspace(-pi,0,seg+1) if section else np.linspace(-pi,pi,seg+1)
    for j,p in enumerate(pts):
        rr=guide[j,3]
        for k,u in enumerate(angles):
            r=rr
            if inside:r*=.838+folds*.07*sin(17*u+.95*sin(j*.17+u*3))+.018*cos(j*.5)
            v.append(p+r*(x[j]*cos(u)+y[j]*sin(u)))
            idx=len(v)-1
            if k*j:
                face=(idx-seg-2,idx-seg-1,idx,idx-1)
                f.append(face[::-1] if inside else face)
    ob=mesh(name,(0,0,0),v,f,color)
    if section and not inside:
        for sign in [-1,1]:
            edges=[]
            for j,p in enumerate(pts):
                for off in [.78,.89,1.0]:
                    edges.append(p+x[j]*sign*guide[j,3]*off-y[j]*.0002)
            mesh(name+' | Cross section',(0,0,0),edges,[(i,i+1,i+4,i+3) for i in range(len(edges)-3) if i%3!=2],RIM)
    return ob
def section(name,guide,c=WALL):
    tube(name+' | Muscular wall',guide,c,section=True,seg=24)
    return tube(name+' | Mucosa',guide,LINING,inside=True,section=True,folds=1,seg=60)
def gum(name='Gum base',radius=.012):
    ob=block(name,(0,0,0),(2.1*radius,1.5*radius,1.58*radius),GUM,None)
    for v in ob.data.vertices:
        k=v.co/radius
        v.co*=1+.16*noise.noise(k*2.4)+.052*sin(k.z*12+k.x*4)
    surface(ob,2)
    return ob
def diagram(plan):
    for code in [WALL,LINING,RIM,MUSCLE,'F48E6F','EA596F','B5374E','FFCB70','FB9978','C65764','C33467','FF9A71']:
        mat(code,.58,mode=5)
    stage('GI')
    # Patient's left appears on screen right. Stomach empties to the right via
    # the pylorus, then the duodenum sweeps back across the midline.
    es=path([(-8,0,390,11),(-8,0,309,12),(-4,0,232,11),(6,0,172,12),(20,0,145,14)])
    st=path([(20,0,145,14),(46,0,125,39),(52,0,84,48),(38,0,52,41),(7,0,43,29),(-27,0,54,14),(-38,0,53,11)])
    du=path([(-38,0,53,11),(-59,0,50,12),(-68,0,32,11),(-56,0,9,11),(-21,0,6,11),(10,0,4,11),(25,0,-9,11)])
    combined=np.vstack([es[:-1],st[:-1],du])
    for _ in range(7):
        combined[1:-1]=.25*combined[:-2]+.5*combined[1:-1]+.25*combined[2:]
    section('Esophagus, stomach and duodenum',combined)
    # Folded small bowel, then cecum, ascending, transverse, descending,
    # sigmoid colon and rectum. Only selected loops are shown.
    small=path([(25,0,-9,11),(28,2,-29,12),(2,4,-47,12),(-47,6,-45,12),(-61,3,-61,12),(-35,2,-75,12),(25,3,-72,12),(58,0,-61,12),(66,1,-85,12),(21,-5,-101,12),(-35,0,-103,12),(-59,2,-116,12),(-43,5,-130,12),(14,6,-127,12),(53,3,-124,12),(53,2,-152,12),(20,2,-156,12),(-47,1,-156,12),(-89,0,-153,11)])
    colon=path([(-84,-8,-171,17),(-97,-8,-154,18),(-99,-8,-90,18),(-98,-12,-16,19),(-77,-24,-1,18),(-35,-33,-11,18),(11,-33,-20,18),(69,-27,2,17),(101,-12,9,18),(104,-9,-57,17),(95,-9,-128,16),(82,-10,-175,16),(45,-13,-189,15),(10,-10,-177,14),(-14,-9,-197,13),(-6,-9,-222,14),(0,-8,-250,12)])
    arc=np.cumsum(np.r_[0,np.linalg.norm(np.diff(colon[:,:3],axis=0),axis=1)])
    colon[:,3]*=1+.102*np.sin(arc*291)
    section('Jejunum and ileum',small,'FB9978')
    section('Large intestine | haustra',colon,'C65764')
    appendix=path([(-83,-6,-167,4),(-78,-3,-183,4),(-84,-1,-200,3),(-70,-2,-207,2)])
    tube('Appendix',appendix,'C65764')
    b=gum()
    def pos(g,t):
        s=np.clip(t,0,.99999)*(len(g)-1);i=int(s)
        return V(g[i,:3]*(1-s+i)+g[i+1,:3]*(s-i))
    def track(f):
        if f<184:return pos(es,(f-149)/35)
        if f<209:return pos(st,(f-184)/25*.44)
        if f<364:return V((.041+.005*sin(f*.098),-.009,.062+.004*cos(f*.109)))
        if f<389:return pos(st,.49+.51*(f-364)/25)
        if f<405:return pos(du,(f-389)/16)
        if f<448:return pos(small,(f-405)/43)+V((0,-.003,0))
        return pos(colon,.04+.96*(f-500)/55)+V((0,-.004,0))
    for f in range(149,563):
        if 448<f<500:continue
        p=track(f)
        if 184<=f<209:p=p.lerp(V((.041+.005*sin(209*.098),-.009,.062+.004*cos(209*.109))),((f-184)/25)**3)
        if 364<=f<389:p.y=-.007
        scale=float(np.interp(f,[149,185,215,362,386,403,412,548,555],[.70,.77,1.22,1.1,.63,.66,1,1,0]))
        key(b,f,p,(f*.042,.066*f,.019*f),(scale,scale,scale))
    rng=random.Random(17)
    # Material leaving the gum is illustrated separately from the base.
    for j in range(38):
        ang=tau*j/38+.3*sin(j*12.6)
        r=rng.uniform(.0013,.0035)
        item0=block('Soluble fraction',(0,0,0),(r,r,r),rng.choice(['FFCB70','FFF5E4']),None)
        for t,k,size in [(180,0,0),(209,1,.99),(215+j,1,1),(234+j,1.86,.78),(241+j,2.55,0)]:
            point=track(t)+V(((.010+.004*sin(j))*k*cos(ang),-.012*k,(.010+.003*cos(j))*k*sin(ang)))
            key(item0,t,point,scale=(size,)*3)
    for j in range(26):
        size=rng.uniform(.0018,.006)
        drop=block('Gastric fluid | fleck',(0,0,0),(size,)*3,'FF9A71',None)
        x=rng.uniform(.026,.071)
        for j0 in range(3):
            start=189+j0*56+rng.randint(1,20)
            for k,scale in [(0,0),(9,.73),(29,1),(42,0)]:
                key(drop,start+k,(x+.004*sin(k),-.003,.031+k*.00195),scale=(scale,)*3)
    for r in plan[4:12]:
        name=r['kind'];a=r['start'];end=r['end']
        if name=='wave' or name=='days':continue
        first,last={
            'esophagus':[((0,0,.276),(.16,-1,0),.409),((.026,0,.106),(-.18,-1,.12),.35)],
            'stomach':[((.039,0,.087),(-.19,-1,.08),.223),((.042,0,.062),(.28,-1,.09),.137)],
            'base':[((.042,-.008,.063),(.42,-1,.28),.091),((.043,-.005,.066),(-.41,-1,-.05),.113)],
            'exit':[((.029,0,.065),(-.35,-1,.09),.207),((-.027,0,.028),(.21,-1,.15),.39)],
            'bowel':[((.0,0,-.042),(.22,-1,.14),.455),((-.012,0,-.118),(-.22,-1,-.05),.45)],
            'colon':[((0,0,-.079),(-.2,-1,.05),.496),((0,-.024,-.118),(.07,-1,0),.494)]
        }[name]
        cam=shot(name,a,*first,span=.37)
        view(cam,end,*last)
        if name=='exit':
            view(cam,381,(-.029,0,.05),(-.02,-1,.075),.223)
            view(cam,392,(-.045,0,.037),(.07,-1,.11),.27)
    # Removable front wall of an enlarged bowel segment with a travelling
    # contraction immediately behind the bolus, and relaxation ahead.
    stage('Peristalsis')
    g=path([(-105,0,205,32),(-50,0,112,32),(-5,0,45,32),(0,0,-20,32),(51,0,-110,32),(78,0,-205,32)],20)
    section('Intestinal segment',g,'F48E6F')
    piece=gum('Contents',.018)
    for f in range(448,500):
        t=(f-448)/51
        p=pos(g,.21+.61*t)
        key(piece,f,p,(0,4*t,2*t))
    for ob in list(bpy.data.collections['Peristalsis'].objects):
        if not ob.name.startswith('Intestinal segment'):continue
        ob['deform']=True
        ob.shape_key_add(name='At rest')
        for f in range(444,505,4):
            u=.21+.61*(f-448)/51-.106
            compression=ob.shape_key_add(name='Wave %d'%f,from_mix=False)
            count=len(ob.data.vertices)//len(g)
            for i,vtx in enumerate(compression.data):
                j=i//count
                vtx.co=V(g[j,:3])+(vtx.co-V(g[j,:3]))*(1-.69*exp(-((j/(len(g)-1)-u)/.069)**2))
            for k in (-4,0,4):
                compression.value=float(k==0)
                compression.keyframe_insert(data_path='value',frame=f+k)
    cam=shot('wave',448,(-.032,0,.076),(.31,-1,0),.274)
    view(cam,499,(.038,0,-.077),(-.21,-1,0),.268)

if __name__=='__main__':
    out=Path('build/gum');s=setup()
    diagram(json.loads((out/'beats.json').read_text()))
    lens=Lens(252,448)
    images=[lens.draw(f) for f in [153,185,204,236,280,314,376,392,422,469,511,548]]
    Image.fromarray(np.vstack([np.hstack(images[i:i+4]) for i in range(0,len(images),4)])).save(out/'section.jpg',quality=94)
