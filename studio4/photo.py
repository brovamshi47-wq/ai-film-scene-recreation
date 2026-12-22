from actor import *
from raster import Renderer,write,gl
VERT="""#version 330
in vec3 pos,normal,tint;
uniform mat4 mvp,M;
uniform mat3 N;
out vec3 P,n,local,pigment;
void main(){
    vec4 world=M*vec4(pos,1.);
    gl_Position=mvp*world;
    P=world.xyz;n=N*normal;local=pos;pigment=tint;
}
"""
FRAG="""#version 330
in vec3 P,n,local,pigment;
uniform vec3 cam;
uniform int mode;
uniform sampler2DShadow shadows;
uniform mat4 light;
out vec4 color;
float rand(vec2 xy){vec3 p=fract(xy.xyx*vec3(.1031,.1030,.0973));p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
void main(){
 vec3 N=normalize(n),V=normalize(cam-P);
 if(dot(N,V)<0.)N=-N;
 vec3 sun=normalize(vec3(-.56,-.67,.88)),H=normalize(V+sun);
 float diff=dot(N,sun),ndv=clamp(dot(N,V),0.,1.);
 float wrap=clamp((diff+.38)/1.38,0.,1.);
 float rim=pow(max(0.,dot(N,normalize(vec3(.79,.44,.56)))),3.);
 vec3 pt=(light*vec4(P+N*.00067,1.)).xyz*.5+.5;
 float shade=1.;
 if(pt.x>0.&&pt.x<1.&&pt.y>0.&&pt.y<1.){
    shade=0.;
    for(int i=-2;i<=2;i++)for(int j=-2;j<=2;j++)
      shade+=texture(shadows,pt+vec3(float(i)/1100.,float(j)/1100.,-.00048))*.04;
 }
 float spec=max(0.,dot(N,H));
 float grain=rand(gl_FragCoord.xy)-.5;
 vec3 a=pigment;
 vec3 fill=vec3(.38,.416,.50)*(.88+.19*N.z);
 vec3 key=vec3(1.13,1.,.9)*wrap*mix(.24,1.,shade);
 vec3 r=a*(fill+key)+vec3(.36,.59,.73)*rim*.61;
 if(mode==1){
    r=a*(fill*vec3(1.06,.91,.85)+key)+vec3(.17,.22,.25)*rim;
    r+=.122*vec3(1.,.86,.78)*pow(spec,26.)*shade;
    r+=vec3(.055,.015,.01)*pow(1.-ndv,3.);
    r*=1.+.068*grain;
 }else if(mode==2){
    r=a*(fill+key)+.113*pow(spec,34.)*shade+.069*rim;
    r+=.022*pow(1.-ndv,2.);
 }else if(mode==3){
    r+=.46*pow(spec,90.)*shade+.17*pow(1.-ndv,3.);
 }else if(mode==4){
    r=a*(fill+.88*key)+.095*rim;
    r*=1.+.12*grain;
 }else if(mode==5){
    r=a*(fill*.75+key)+.31*pow(spec,52.)*shade+.07*pow(1.-ndv,3.)+.1*rim;
 }else if(mode==6)r=a;
 else r+=.12*pow(spec,32.)*shade;
 color=vec4(pow(clamp(r,0.,1.),vec3(.45455)),1.);
}
"""
class Lens(Renderer):
    def __init__(self,w,h):
        self.width,self.height=w,h
        self.ctx=c=gl.create_context(standalone=True,backend='egl')
        self.device=c.info['GL_RENDERER']
        self.scene=c.program(vertex_shader=VERT,fragment_shader=FRAG)
        self.depth=c.program(vertex_shader=VERT,fragment_shader='#version 330\nvoid main(){}')
        self.models={}
        self.map=c.depth_texture((2048,2048))
        self.map.compare_func='<=';self.map.repeat_x=self.map.repeat_y=False
        self.shadow=c.framebuffer(depth_attachment=self.map)
        self.screen=c.simple_framebuffer((w,h))
        c.enable(gl.DEPTH_TEST)
        self.scene['shadows'].value=1
        y,x=np.ogrid[:h,:w]
        a=np.clip(np.hypot((x-w*.55)/h,(y-h*.61)/h),0,.64)[:,:,None]
        self.back=(np.array([199,247,255])+a*np.array([-306,-38,-55])).astype('uint8')

    def geometry(self,o,dep):
        ob=o.evaluated_get(dep);me=ob.data
        buf=self.models.get(o.name)
        if buf is None or o.get('deform'):
            n=len(me.vertices)
            coords=np.empty((n,3),'f');norm=np.empty_like(coords)
            me.vertices.foreach_get('co',coords.ravel());me.vertices.foreach_get('normal',norm.ravel())
            v=np.column_stack((coords,norm)).tobytes()
            if buf is None:
                tri=me.loop_triangles
                indices=np.empty(3*len(tri),'i');tri.foreach_get('vertices',indices)
                vb=self.ctx.buffer(v);ib=self.ctx.buffer(indices)
                tint=np.empty((n,4),'f')
                if me.color_attributes.get('Albedo'):
                    me.color_attributes['Albedo'].data.foreach_get('color',tint.ravel())
                else:tint[:]=me.materials[0].diffuse_color
                tb=self.ctx.buffer(tint[:,:3].tobytes())
                buf=(vb,self.ctx.vertex_array(self.depth,[(vb,'3f 12x','pos')],ib),
                    self.ctx.vertex_array(self.scene,[(vb,'3f 3f','pos','normal'),(tb,'3f','tint')],ib))
                self.models[o.name]=buf
            else:buf[0].write(v)
        return ob.matrix_world.copy(),buf
    def draw(self,f):
        sc=bpy.context.scene;sc.frame_set(f)
        dep=bpy.context.evaluated_depsgraph_get();cam=sc.camera
        scale=cam.get('span',.36);center=V(cam['center'])
        light=Matrix.Diagonal((1/scale,1/scale,-1.,1.))@V((-.56,-.67,.88)).to_track_quat('Z','Y').to_matrix().to_4x4().inverted()@Matrix.Translation(-center)
        items=[]
        for ob in sc.objects:
            if ob.type!='MESH' or ob.hide_render or ob.get('stage')!=cam['stage']:continue
            m,buf=self.geometry(ob,dep)
            items.append((ob,m,buf))
        self.shadow.use();self.shadow.clear(depth=1)
        write(self.depth['mvp'],light)
        for o,m,b in items:
            write(self.depth['M'],m);b[1].render()
        self.screen.use();self.screen.clear(0,0,0,0,depth=1);self.map.use(1)
        p=self.scene
        write(p['mvp'],cam.calc_matrix_camera(dep,x=self.width,y=self.height)@cam.matrix_world.inverted())
        write(p['light'],light);p['cam'].value=tuple(cam.matrix_world.translation)
        for o,m,b in items:
            write(p['M'],m);write(p['N'],m.to_3x3().inverted_safe().transposed())
            p['mode'].value=o.get('finish',o.data.materials[0].get('mode',0));b[2].render()
        data=np.frombuffer(self.screen.read(components=4),np.uint8).reshape(self.height,self.width,4)[::-1]
        return np.where(data[:,:,3:]>0,data[:,:,:3],self.back)
