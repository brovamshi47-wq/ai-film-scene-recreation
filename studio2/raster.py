"""CPU OpenGL renderer for evaluated Blender meshes, including rig and shape keys."""
import os
os.environ.setdefault('LIBGL_ALWAYS_SOFTWARE','1')
os.environ.setdefault('LP_NUM_THREADS','4')
from pathlib import Path
import numpy as np, moderngl as gl, bpy
from mathutils import Vector,Matrix
from PIL import Image

VERT='''
#version 330
in vec3 pos,normal;
uniform mat4 mvp,M;
uniform mat3 N;
out vec3 P,n,local;
void main(){
    vec4 world=M*vec4(pos,1.);
    gl_Position=mvp*world;
    P=world.xyz;n=N*normal;local=pos;
}
'''
FRAG='''
#version 330
in vec3 P,n,local;
uniform vec3 cam,base,sun,air;
uniform float gloss,emission,haze;
uniform int mode;
uniform sampler2D planet,source;
uniform vec2 picSize;
uniform sampler2DShadow shadows;
uniform mat4 light;
out vec4 color;
const float pi=3.14159265;
float rand(vec2 co){return fract(sin(dot(co,vec2(12.9898,78.233)))*43758.5453);}
void main(){
 vec3 N=normalize(n),V=normalize(cam-P),H=normalize(V+sun);
 if(dot(N,V)<0.)N=-N;
 float rim=pow(1.-max(dot(N,V),0.),3.);
 vec3 col=base;
 if(mode==4){
   vec2 uv=vec2(.5+local.x/picSize.x,.5-(local.z-1.)/picSize.y);
   col=pow(texture(source,uv).rgb,vec3(2.2));
 }
 if(mode==1){
     vec3 q=normalize(local);
     vec2 uv=vec2(.5+atan(q.y,q.x)/(2.*pi),.5-asin(q.z)/pi);
     col=pow(texture(planet,uv).rgb,vec3(2.2));
 }
 vec3 t=(light*vec4(P+N*.004,1.)).xyz*.5+.5;
 float shadow=1.;
 if(t.x>0. && t.y>0. && t.x<1. && t.y<1.){
    shadow=0.;
    for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++)
        shadow+=texture(shadows,t+vec3(float(i)/2048.,float(j)/2048.,-.0004))/9.;
 }
 float key=max(0.,dot(N,sun))*shadow;
 float edge=pow(max(0.,dot(N,normalize(vec3(.75,.62,.4)))),3.);
 vec3 L=vec3(.29,.39,.55)*(.85+.35*N.z)+key*vec3(1.14,.94,.73)+vec3(.55,.79,1.1)*edge;
 vec3 r=col*(L+emission)+vec3(.46,.68,.96)*rim*(.052+.12*gloss);
 r+=gloss*vec3(1.,.88,.7)*pow(max(dot(N,H),0.),64.)*key;
 if(mode==1)r=col*(.13+max(dot(N,sun),0.)*1.43)+vec3(.08,.46,1.1)*rim;
 if(mode==2)r=mix(r,vec3(.52,.88,1.),rim*.82)+.25*max(N.z,0.)*vec3(.02,.56,.79);
 if(mode==3)r=base*(.35+.65*max(0.,N.z))+.6*vec3(1.,.48,.25)*edge;
 r=mix(r,air,1.-exp(-haze*max(0.,length(cam-P)-2.)));
 color=vec4(pow(max(r,vec3(0.)),vec3(.4545)),1.);
}
'''

def write(uniform,mat):uniform.write(np.asarray(mat,'f').T.copy().tobytes())

class Renderer:
    def __init__(self,width,height,earth):
        self.width,self.height=width,height
        self.ctx=c=gl.create_context(standalone=True,backend='egl')
        self.device=c.info['GL_RENDERER']
        self.scene=c.program(vertex_shader=VERT,fragment_shader=FRAG)
        self.depth=c.program(vertex_shader=VERT,fragment_shader='#version 330\nvoid main(){}')
        image=Image.open(earth).convert('RGB')
        self.earth=c.texture(image.size,3,image.tobytes())
        self.earth.build_mipmaps()
        src=Path(earth).parent/'reference.png'
        self.scene['source'].value=2
        if src.exists():
            photo=Image.open(src).convert('RGB')
            self.photo=c.texture(photo.size,3,photo.tobytes())
            self.photo.use(2)
            k=min(2/photo.width,3.3/photo.height)
            self.scene['picSize'].value=(k*photo.width,k*photo.height)
        self.map=c.depth_texture((2048,2048))
        self.map.compare_func='<='
        self.map.repeat_x=self.map.repeat_y=False
        self.shadow=c.framebuffer(depth_attachment=self.map)
        self.screen=c.simple_framebuffer((width,height))
        c.enable(gl.DEPTH_TEST)
        self.models={}
        self.bg={}
        self.silhouette=np.zeros((height,width),bool)
        self.scene['planet'].value=0
        self.scene['shadows'].value=1

    def geometry(self,o,dep):
        ob=o.evaluated_get(dep)
        mesh=ob.data
        buf=self.models.get(o.name)
        if buf is None or o.get('deform'):
            count=len(mesh.vertices)
            a=np.empty((count,3),'f')
            b=np.empty_like(a)
            mesh.vertices.foreach_get('co',a.ravel())
            mesh.vertices.foreach_get('normal',b.ravel())
            data=np.concatenate((a,b),axis=1).tobytes()
            if buf is None:
                tris=mesh.loop_triangles
                idx=np.empty(len(tris)*3,'i')
                tris.foreach_get('vertices',idx)
                vbo=self.ctx.buffer(data)
                ibo=self.ctx.buffer(idx)
                buf=(vbo,self.ctx.vertex_array(self.depth,[(vbo,'3f 12x','pos')],ibo),
                     self.ctx.vertex_array(self.scene,[(vbo,'3f 3f','pos','normal')],ibo))
                self.models[o.name]=buf
            elif buf[0].size==len(data):buf[0].write(data)
            else: raise RuntimeError('Topology changed: '+o.name)
        return ob.matrix_world.copy(),buf

    def draw(self,frame):
        s=bpy.context.scene
        s.frame_set(frame)
        dep=bpy.context.evaluated_depsgraph_get()
        cam=s.camera
        view=cam.matrix_world.inverted()
        proj=cam.calc_matrix_camera(dep,x=self.width,y=self.height)
        origin=Vector(cam['center'])
        sun=Vector(cam.get('sun',(-.62,-.46,.85))).normalized()
        light=(Matrix.Diagonal((.16,.16,-.032,1)) @ sun.to_track_quat('Z','Y').to_matrix().to_4x4().inverted() @ Matrix.Translation(-origin))
        items=[]
        for o in s.objects:
            if o.type!='MESH' or o.hide_render or o.get('stage','')!=cam['stage']:continue
            mat,buf=self.geometry(o,dep)
            items.append((o,mat,buf))
        self.shadow.use()
        self.shadow.clear(depth=1.)
        write(self.depth['mvp'],light)
        for o,m,buf in items:
            write(self.depth['M'],m)
            buf[1].render()
        self.screen.use()
        self.screen.clear(0,0,0,0,depth=1.)
        self.earth.use(0)
        self.map.use(1)
        prog=self.scene
        write(prog['mvp'],proj@view)
        write(prog['light'],light)
        prog['cam'].value=tuple(cam.location)
        prog['sun'].value=tuple(sun)
        prog['air'].value=(.52,.73,.92)
        prog['haze'].value=cam.get('haze',.017)
        for o,m,buf in items:
            write(prog['M'],m)
            write(prog['N'],m.to_3x3().inverted_safe().transposed())
            ma=o.data.materials[0]
            prog['base'].value=tuple(ma.diffuse_color[:3])
            prog['gloss'].value=ma.get('gloss',.02)
            prog['emission'].value=ma.get('emission',0.)
            prog['mode'].value=int(ma.get('mode',0))
            buf[2].render()
        h,w=self.height,self.width
        data=np.frombuffer(self.screen.read(components=4),np.uint8).reshape(h,w,4)[::-1]
        space=cam['stage']=='orbit'
        if space not in self.bg:
            if space:
                bg=np.array(Image.open(Path(bpy.data.filepath).parent/'sky.png').convert('RGB').resize((w,h)))
            else:
                bg=np.linspace([49,125,186],[237,244,241],h).clip(0,255).astype('uint8')[:,None,:]
            self.bg[space]=bg
        self.silhouette=data[:,:,3]>0
        return np.where(self.silhouette[:,:,None],data[:,:,:3],self.bg[space])
