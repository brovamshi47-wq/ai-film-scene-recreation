"""Software macro photography pass for the studio's evaluated Blender meshes."""
from raster import Renderer,VERT,write,gl,bpy,np

SURFACE='''
#version 330
in vec3 P,n,local;
uniform vec3 cam,base,tip;
uniform float focus;
uniform int material;
out vec4 color;
float hash(vec2 uv){
 vec3 p=fract(uv.xyx*vec3(.1031,.1030,.0973));
 p+=dot(p,p.yzx+33.33); return fract((p.x+p.y)*p.z);
}
float noise(vec2 v){
 vec2 a=floor(v),b=fract(v);
 b=b*b*(3.-2.*b);
 return mix(mix(hash(a),hash(a+vec2(1,0)),b.x),mix(hash(a+vec2(0,1)),hash(a+1.),b.x),b.y);
}
float panel(vec3 r, vec3 light, float width, float height, float fuzz){
 vec3 v=normalize(light),u=normalize(cross(v,vec3(0,0,1)));
 vec2 uv=abs(vec2(dot(r,u),dot(r,cross(v,u))));
 return (1.-smoothstep(width,width+fuzz,uv.x))*(1.-smoothstep(height,height+fuzz,uv.y))*max(dot(r,v),0.);
}
vec3 studio(vec3 r,float blur){
 vec3 light=mix(vec3(.37,.32,.29),vec3(.017,.031,.058),smoothstep(-.48,-.04,r.z));
 light+=vec3(.16,.32,.56)*smoothstep(.03,.94,r.z);
 light+=vec3(2.3,1.97,1.53)*panel(r,vec3(-1,-1,.58),.21,.68,blur);
 light+=vec3(1.8,2.5,3.8)*panel(r,vec3(.9,.25,.45),.135,.83,blur);
 light+=vec3(1.,.86,.71)*panel(r,vec3(.25,-1,.83),.39,.046,blur);
 light+=vec3(1.4,.83,.28)*panel(r,vec3(-1,.47,.26),.1,.65,blur);
 return light;
}
void main(){
 vec3 N=normalize(n),V=normalize(cam-P),D=P-tip;
 if(dot(N,V)<0.)N=-N;
 float depth=1./gl_FragCoord.w;
 float coc=clamp(abs(depth-focus)/depth*2.25,0.,1.);
 vec3 sun=normalize(vec3(-.85,-.46,1.1));
 float key=.5+.5*dot(N,sun);
 vec3 L=vec3(.105,.16,.22)+key*vec3(.93,.78,.62);
 vec3 C=base*L;
 float seed=noise(local.xy*46.+local.zz*31.)-.5;
 float dust=noise(local.xy*195.+local.zz*95.)-.5;
 float lathe=noise(vec2(local.z*190.,local.x*1.75))-.5;
 if(material==1 || material==2){
    bool gold=material==1;
    float rough=gold?.098:.159;
    vec3 r=reflect(-V,normalize(N+vec3(0,0,gold?lathe*.045:seed*.062)));
    C=base*(studio(r,rough)*.89+.085*L);
    C*=1.+(gold?.22*lathe:.24*seed)+.135*dust;
    C+=vec3(.17,.24,.31)*pow(1.-max(dot(N,V),0.),3.);
    if(gold && abs(local.y)<.0001){
        // Brushed face of the cutaway with a warm edge glint.
        float x=abs(local.x), z=local.z;
        float edge=abs(x-max(.245,sqrt(max(.0,.269-z*z))));
        float band=.5+.5*cos(z*4.1+local.x*4.4-2.*V.x);
        C=base*(.19+.61*band+.11*lathe+.061*seed)*(.46+.54*smoothstep(0.,.12,edge));
        C+=vec3(.77,.48,.13)*exp(-edge*225.);
    }
    if(!gold && length(local)<.55){
        // Pitting on the moving ball, ink reflection and socket occlusion.
        float fleck=smoothstep(.74,.92,noise(local.xz*15.+local.yy*4.));
        C*=1.-.56*fleck;
        C=mix(C,vec3(.008,.045,.38),.58*smoothstep(.03,.32,r.z));
        C*=.52+.48*smoothstep(.185,.48,length(D.xy));
        C*=.34+.66*smoothstep(.0,.13,P.z);
    }
 }else if(material==3){
    C+=studio(reflect(-V,N),.16)*.145;
 }else if(material==4 || material==5){
    float wet=material==4?1.:exp(-length(D.xy)*1.1);
    vec3 r=reflect(-V,normalize(N+vec3(seed*.075,dust*.075,0.)));
    C=base*(.45+key*.95+seed*.27+wet*.17)+studio(r,.043)*(.024+.17*wet);
    if(material==4){
        C=vec3(.001,.013,.34)*(.4+key);
        C+=vec3(.004,.19,.61)*pow(1.-abs(N.x),2.);
        C+=vec3(.19,.4,.69)*pow(max(0.,dot(N,normalize(vec3(-.54,-.86,.0)))),42.);
    }else{
        C=vec3(.006,.031,.45)*(.89+.44*seed+.18*dust+.29*wet);
        C+=vec3(.14,.24,.55)*wet*smoothstep(.05,.27,length(N.xy));
    }
    C+=vec3(.0,.18,.44)*pow(1.-max(dot(N,V),0.),2.);
 }else if(material==6){
    // Two crossed scales of pulp, tooth and pinprick shadows.
    vec2 uv=local.xy;
    vec2 axis=mat2(.83,.557,-.557,.83)*uv;
    float grain=noise(axis*vec2(5.,74.))+noise(uv*vec2(64.,9.))-1.;
    float paper=1.+.26*grain+.175*dust+.112*seed+.074*(noise(uv*6.)-.5);
    vec2 q=D.xy;
    float falloff=length(q-vec2(.3,.19)*tip.z);
    float shadow=.86*exp(-2.7*dot(q,q))+.41*exp(-falloff*1.48);
    shadow+=.27*exp(-1.42*abs(q.x-1.6*q.y))*smoothstep(-.5,.3,q.y);
    shadow*=exp(-max(0.,tip.z-.5)*.49);
    vec3 shade=mix(vec3(1.06,1.01,.94),vec3(.035,.068,.124),min(1.,shadow));
    shade=mix(shade,vec3(.23,.48,.61),.81*smoothstep(.81,9.,D.y));
    C=base*shade*paper;
    C*=1.-.47*exp(-24.*dot(q,q))*exp(-max(0.,tip.z-.5));
 }else if(material==7)C=vec3(.27,1.3,2.9);
 vec3 soft=C/(1.+max(C-vec3(.68),vec3(0.))*.74);
 color=vec4(pow(max(soft,vec3(0.)),vec3(.4545)),coc);
}
'''

QUAD="""
#version 330
out vec2 uv;
void main(){
 uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
 gl_Position=vec4(uv*2.-1.,0.,1.);
}
"""
LENS="""
#version 330
in vec2 uv;
out vec4 color;
uniform sampler2D raw;
void main(){
 vec4 s=texture(raw,uv);
 vec3 C=s.rgb;
 if(s.a>.075){
    vec3 sum=C; float total=1.;
    vec2 d=vec2(.013,.00731)*s.a;
    vec2 pos=vec2(.224,0.);
    for(int i=1;i<=18;i++){
        pos=mat2(-.7374,.6755,-.6755,-.7374)*pos;
        vec4 sample1=texture(raw,uv+d*pos*sqrt(float(i)));
        float weight=smoothstep(s.a-.31,s.a+.02,sample1.a);
        sum+=sample1.rgb*weight;
        total+=weight;
    }
    C=sum/total;
 }
 vec2 q=uv-.5;
 C*=1.-.55*dot(q,q);
 color=vec4(C,1.);
}
"""

class MacroRenderer(Renderer):
    def __init__(self,width,height,earth=None):
        self.width,self.height=width,height
        self.ctx=c=gl.create_context(standalone=True,backend='egl')
        self.device=c.info['GL_RENDERER']
        self.scene=c.program(vertex_shader=VERT,fragment_shader=SURFACE)
        self.depth=c.program(vertex_shader=VERT,fragment_shader='#version 330\nvoid main(){}')
        self.models={}
        size=(width,height)
        self.raw=c.texture(size,4)
        self.raw.repeat_x=self.raw.repeat_y=False
        self.pass1=c.framebuffer(self.raw,c.depth_renderbuffer(size))
        self.screen=c.simple_framebuffer(size)
        self.lens=c.vertex_array(c.program(vertex_shader=QUAD,fragment_shader=LENS),[])

    def draw(self,frame):
        s=bpy.context.scene
        s.frame_set(frame)
        dep=bpy.context.evaluated_depsgraph_get()
        cam=s.camera
        view=cam.matrix_world.inverted()
        p=self.scene
        write(p['mvp'],cam.calc_matrix_camera(dep,x=self.width,y=self.height)@view)
        p['cam'].value=tuple(cam.location)
        p['focus'].value=cam.data.dof.focus_distance
        items=[o for o in s.objects if o.get('stage')==cam['stage'] and not o.hide_render]
        p['tip'].value=tuple(next(o.location for o in items if o.name.startswith('Point ')))
        self.ctx.enable(gl.DEPTH_TEST)
        self.pass1.use()
        self.pass1.clear(.075,.169,.21,1.,depth=1.)
        for o in items:
            if o.type!='MESH':continue
            m,buf=self.geometry(o,dep)
            write(p['M'],m)
            write(p['N'],m.to_3x3().inverted_safe().transposed())
            ma=o.data.materials[0]
            p['base'].value=tuple(ma.diffuse_color[:3])
            p['material'].value=int(ma['mode'])
            buf[2].render()
        self.ctx.disable(gl.DEPTH_TEST)
        self.screen.use()
        self.raw.use()
        self.lens.render(vertices=3)
        return np.frombuffer(self.screen.read(components=3,alignment=1),np.uint8).reshape(self.height,self.width,3)[::-1]
