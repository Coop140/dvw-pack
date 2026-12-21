import bpy,bmesh,math,random,sys
from mathutils import Vector as V, Matrix
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;XF=Matrix.Identity(4);FAR=False
class _Obj:
    def link(s,o):
        o.matrix_world=XF@Matrix.LocRotScale(o.location,o.rotation_euler,o.scale);sc.collection.objects.link(o)
class COL:objects=_Obj()
def srgb(h):
    h=h.lstrip('#');c=[int(h[i:i+2],16)/255 for i in(0,2,4)]
    return tuple(x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c)+(1,)
class N:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name)
        try:s.m.use_nodes=True
        except Exception:pass
        s.t=s.m.node_tree;s.b=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED')
    def n(s,k,**p):
        o=s.t.nodes.new(k)
        for a,b in p.items():setattr(o,a,b)
        return o
    def l(s,a,b):s.t.links.new(a,b)
    def math(s,op,a,b=0):
        o=s.n('ShaderNodeMath',operation=op)
        for i,v in enumerate((a,b)):
            if hasattr(v,'links'):s.l(v,o.inputs[i])
            else:o.inputs[i].default_value=v
        return o.outputs[0]
    def noise(s,vec,sc_,det=5):
        o=s.n('ShaderNodeTexNoise');o.inputs['Scale'].default_value=sc_;o.inputs['Detail'].default_value=det;s.l(vec,o.inputs['Vector']);return o.outputs[0]
    def ramp(s,f,stops):
        o=s.n('ShaderNodeValToRGB');e=o.color_ramp.elements
        while len(e)<len(stops):e.new(.5)
        for q,(p,c) in zip(e,stops):q.position=p;q.color=c
        s.l(f,o.inputs[0]);return o.outputs[0]
    def bump(s,h,st,d):
        o=s.n('ShaderNodeBump');o.inputs['Strength'].default_value=st;o.inputs['Distance'].default_value=d;s.l(h,o.inputs['Height']);s.l(o.outputs[0],s.b.inputs['Normal'])
    def mul(s,c,f,a,b):
        r=s.ramp(f,[(.25,(a,a,a,1)),(.75,(b,b,b,1))]);o=s.n('ShaderNodeVectorMath',operation='MULTIPLY');s.l(c,o.inputs[0]);s.l(r,o.inputs[1]);return o.outputs[0]
    def rgb(s,h):
        o=s.n('ShaderNodeRGB');o.outputs[0].default_value=srgb(h);return o.outputs[0]
    def uv(s):return s.n('ShaderNodeUVMap').outputs[0]
    def set(s,**k):
        for a,v in k.items():s.b.inputs[a].default_value=v
def brick(q,vec,w,h,mort,c1,c2,cm,off=.5):
    o=q.n('ShaderNodeTexBrick');o.offset=off;o.inputs['Scale'].default_value=1
    for a,v in(('Brick Width',w),('Row Height',h),('Mortar Size',mort),('Mortar Smooth',.3)):o.inputs[a].default_value=v
    for a,v in(('Color1',c1),('Color2',c2),('Mortar',cm)):o.inputs[a].default_value=srgb(v)
    q.l(vec,o.inputs['Vector']);return o
def seam(name,h,step=.42,rough=.36):
    q=N(name);uv=q.uv();x=q.n('ShaderNodeSeparateXYZ');q.l(uv,x.inputs[0]);f=q.math('FRACT',q.math('DIVIDE',x.outputs[0],step));r=q.math('LESS_THAN',f,.09)
    n=q.noise(uv,.35);q.l(q.mul(q.mul(q.rgb(h),n,.75,1.25),r,1.0,.45),q.b.inputs['Base Color']);q.set(Metallic=.3);q.l(q.ramp(n,[(.3,(rough-.06,)*3+(1,)),(.7,(rough+.12,)*3+(1,))]),q.b.inputs['Roughness']);q.bump(r,1,.035);return q.m
def plain(name,h,rough=.45,metal=0,var=.12,sc_=.6,bump=0):
    q=N(name);uv=q.uv();n=q.noise(uv,sc_,8);q.l(q.mul(q.rgb(h),n,1-var,1+var),q.b.inputs['Base Color']);q.set(Metallic=metal,Roughness=rough)
    if bump:q.bump(q.noise(uv,14,8),.4,bump)
    return q.m
def stone():
    q=N('stone');uv=q.uv();nz=q.n('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=2.2;q.l(uv,nz.inputs['Vector'])
    s=q.n('ShaderNodeVectorMath',operation='SCALE');s.inputs['Scale'].default_value=.045;q.l(nz.outputs['Color'],s.inputs[0]);a=q.n('ShaderNodeVectorMath',operation='ADD');q.l(uv,a.inputs[0]);q.l(s.outputs[0],a.inputs[1])
    b=brick(q,a.outputs[0],.62,.15,.012,'#9a938a','#57524d','#26231f',.37);b.squash=.55;b.squash_frequency=3
    b2=brick(q,a.outputs[0],.47,.15,.004,'#ffffff','#8f8a84','#ffffff',.37)
    m=q.n('ShaderNodeVectorMath',operation='MULTIPLY');q.l(b.outputs[0],m.inputs[0]);q.l(b2.outputs[0],m.inputs[1])
    n=q.noise(uv,9,9);q.l(q.mul(m.outputs[0],n,.7,1.25),q.b.inputs['Base Color']);q.set(Roughness=.85)
    bw=q.n('ShaderNodeRGBToBW');q.l(b.outputs[0],bw.inputs[0]);h=q.math('ADD',q.math('MULTIPLY',q.math('SUBTRACT',1,b.outputs[1]),.55),q.math('ADD',q.math('MULTIPLY',n,.35),q.math('MULTIPLY',bw.outputs[0],1.1)));q.bump(h,1,.07);return q.m
def wood():
    q=N('wood');uv=q.uv();b=brick(q,uv,3.6,.14,.004,'#a26a3e','#6b4226','#1a0f08',.41)
    mp=q.n('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1.2,22,1);q.l(uv,mp.inputs[0]);n=q.noise(mp.outputs[0],1.6,8)
    q.l(q.mul(b.outputs[0],n,.65,1.25),q.b.inputs['Base Color']);q.set(Roughness=.42);q.bump(q.math('SUBTRACT',1,b.outputs[1]),.6,.01);return q.m
def wet(name,h,joint,dry=.42,wetr=.07):
    q=N(name);uv=q.uv();b=brick(q,uv,joint,joint,.012,h,h,'#2b2a29',0);n=q.noise(uv,.22,4);f=q.noise(uv,5,8)
    q.l(q.mul(q.mul(b.outputs[0],n,.62,1.05),f,.88,1.1),q.b.inputs['Base Color']);q.l(q.ramp(n,[(.42,(wetr,)*3+(1,)),(.6,(dry,)*3+(1,))]),q.b.inputs['Roughness']);q.bump(q.math('SUBTRACT',1,b.outputs[1]),.5,.008);return q.m
def gravel():
    q=N('gravel');uv=q.uv();v=q.n('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=24;q.l(uv,v.inputs['Vector']);bw=q.n('ShaderNodeRGBToBW');q.l(v.outputs['Color'],bw.inputs[0])
    n=q.noise(uv,.25,4);q.l(q.mul(q.ramp(bw.outputs[0],[(.1,srgb('#2c2c2f')),(.9,srgb('#6e6d6f'))]),n,.7,1.15),q.b.inputs['Base Color']);q.l(q.ramp(n,[(.35,(.25,)*3+(1,)),(.6,(.8,)*3+(1,))]),q.b.inputs['Roughness']);q.bump(q.math('SUBTRACT',1,v.outputs['Distance']),1,.03);return q.m
def emit(name,h,s):
    q=N(name);q.set(**{'Base Color':srgb(h),'Emission Color':srgb(h),'Emission Strength':s});return q.m
def rock():
    q=N('rock');g=q.n('ShaderNodeNewGeometry');uv=q.uv();n=q.noise(uv,7,9);c=q.ramp(g.outputs['Random Per Island'],[(0,srgb('#4a4744')),(.35,srgb('#6f6a64')),(.6,srgb('#8b847b')),(.85,srgb('#a49a8d')),(1,srgb('#5a5450'))])
    q.l(q.mul(c,n,.7,1.25),q.b.inputs['Base Color']);q.set(Roughness=.85);q.bump(n,.8,.05);return q.m
M=dict(rock=rock(),metal=seam('metal','#2b2d31'),roof=seam('roof','#3a3d42',.5,.6),trim=plain('trim','#2b2d30',.38,.6),steel=plain('steel','#1d1e20',.33,.7),stone=stone(),wood=wood(),conc=plain('conc','#7c7a76',.75,0,.18,.8,.01),slab=wet('slab','#8b8883',3),gravel=gravel(),dirt=plain('dirt','#231f1a',.95),soil=plain('soil','#39411f',.95,0,.3,.3),door=plain('door','#17181a',.3,.6),letter=emit('letter','#d6d5d0',.55),
 line=emit('line','#ffc98a',22),fix=emit('fix','#ffc98a',30),orange=emit('orange','#ff5a08',2.2),blockw=plain('blockw','#6a6967',.85,0,.2,.7,.01),glow=emit('glow','#ffb872',3))
def glass():
    q=N('glass');uv=q.uv();n=q.noise(uv,.5,2);q.l(q.ramp(n,[(.3,srgb('#24170d')),(.7,srgb('#b97a3e'))]),q.b.inputs['Emission Color']);q.set(**{'Emission Strength':.42,'Base Color':srgb('#0b0d10'),'Roughness':.05});return q.m
M['glass']=glass();M['unit']=plain('unit','#5c5f63',.5,.4)
M['memb']=plain('memb','#34363a',.9,0,.15,.3)
class Mesh:
    def __init__(s):s.f={}
    def quad(s,m,*p):s.f.setdefault(m,[]).append([V(q) for q in p])
    def box(s,m,x0,x1,y0,y1,z0,z1,bottom=None,top=None):
        a,b,c,d=(x0,y0),(x1,y0),(x1,y1),(x0,y1)
        for p,q in((a,b),(b,c),(c,d),(d,a)):s.quad(m,(*p,z0),(*q,z0),(*q,z1),(*p,z1))
        s.quad(top or m,(*a,z1),(*b,z1),(*c,z1),(*d,z1));s.quad(bottom or m,(*d,z0),(*c,z0),(*b,z0),(*a,z0))
    def beam(s,m,p,q,w,h):
        p,q=V(p),V(q);d=(q-p).normalized();u=V((0,0,1)) if abs(d.z)<.95 else V((0,1,0));r=d.cross(u).normalized()*w/2;t=r.cross(d).normalized()*h/2
        c=lambda e:[e+r+t,e-r+t,e-r-t,e+r-t];A,B=c(p),c(q)
        for i in range(4):j=(i+1)%4;s.quad(m,A[i],A[j],B[j],B[i])
        s.quad(m,*A[::-1]);s.quad(m,*B)
    def stones(s,a,b,c,d):
        U=b-a;L=U.length;U=U/L;n=U.cross(V((0,0,1)));hl,hr=d.z-a.z,c.z-b.z;z=0;R=random.uniform
        while z<max(hl,hr):
            h=random.choice((.07,.09,.12,.15,.19));x=-R(0,.3)
            while x<L:
                w=R(.22,.95)*(1.3 if h>.1 else 1);x0,x1=max(0,x+.006),min(L,x+w-.006);x+=w
                if x1-x0<.03:continue
                t0,t1=min(z+h-.01,hl+(hr-hl)*x0/L),min(z+h-.01,hl+(hr-hl)*x1/L)
                if t0<=z+.01 or t1<=z+.01:continue
                e=n*R(.03,.1);P=[a+U*x0+V((0,0,z)),a+U*x1+V((0,0,z)),a+U*x1+V((0,0,t1)),a+U*x0+V((0,0,t0))];Q=[p+e for p in P]
                s.quad('rock',*Q)
                for i in range(4):j=(i+1)%4;s.quad('rock',P[i],P[j],Q[j],Q[i])
            z+=h
    def end(s,name='o'):
        for f in ([] if FAR else s.f.get('stone',[])[:]):
            if abs((f[1]-f[0]).cross(f[2]-f[0]).normalized().z)<.2:s.stones(*f)
        WM=bpy.data.materials
        for m,fs in s.f.items():
            me=bpy.data.meshes.new(name+m);vs=[];ix=[];uv=[]
            for f in fs:
                n=(f[1]-f[0]).cross(f[2]-f[0]).normalized()
                if abs(n.z)>.75:
                    U,W=V((1,0,0)),V((0,1,0))
                    if m in('roof',):U,W=V((1,0,0)),V((0,1,0))
                else:U=V((0,0,1)).cross(n).normalized();W=n.cross(U).normalized()
                ix.append(list(range(len(vs),len(vs)+len(f))));vs+=f;uv+=[(p.dot(U),p.dot(W)) for p in f]
            me.from_pydata([tuple(v) for v in vs],[],ix);l=me.uv_layers.new(name='UVMap')
            for i,c in enumerate(uv):l.data[i].uv=c
            if m=='rock':
                bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0005);bm.to_mesh(me);bm.free()
            me.materials.append(M[m]);o=bpy.data.objects.new(name+m,me);COL.objects.link(o)
        s.f={}
def text(t,size,loc,rot,mat='letter',ex=.015,align='CENTER'):
    c=bpy.data.curves.new('t','FONT');c.body=t;c.size=size;c.extrude=ex;c.align_x=align;c.space_character=1.13
    c.font=FONT;o=bpy.data.objects.new('t',c);o.location=loc;o.rotation_euler=rot;c.materials.append(M[mat]);COL.objects.link(o);return o
import glob
_f=[p for p in glob.glob('/usr/share/fonts/**/*.ttf',recursive=True) if 'NarrowBold' in p.replace('-','') or 'Narrow-Bold.' in p] or glob.glob('/usr/share/fonts/**/*Bold.ttf',recursive=True)
import os
FONT=bpy.data.fonts.load('/home/user/sh/saira.ttf' if os.path.exists('/home/user/sh/saira.ttf') else _f[0])
LIGHTS=lambda p,big:True
def spot(loc,to,e,ang=70,size=.06):
    if not LIGHTS(XF@V(loc),0):return
    l=bpy.data.lights.new('s','SPOT');l.energy=e;l.spot_size=math.radians(ang);l.spot_blend=.8;l.shadow_soft_size=size;l.color=srgb('#ffc080')[:3];o=bpy.data.objects.new('s',l);o.location=loc;o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler();COL.objects.link(o)
def area(loc,to,e,sx,sy):
    if not LIGHTS(XF@V(loc),1):return
    l=bpy.data.lights.new('a','AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=e;l.color=srgb('#ffc488')[:3];o=bpy.data.objects.new('a',l);o.location=loc;o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;COL.objects.link(o)
def updown(k,x,y,z,nx,ny,e=110):
    k.box('steel',x-.09,x+.09,y-.09,y+.09,z-.28,z+.28);px,py=x+nx*.12,y+ny*.12
    spot((px,py,z+.3),(px-nx*.25,py-ny*.25,z+3),e);spot((px,py,z-.3),(px-nx*.25,py-ny*.25,z-3),e)
def post(k,x,y):
    k.box('steel',x-.08,x+.08,y-.08,y+.08,0,.85);k.box('fix',x-.075,x+.075,y-.075,y+.075,.85,.97);k.box('steel',x-.08,x+.08,y-.08,y+.08,.97,1.03)
    if not LIGHTS(XF@V((x,y,1)),0):return
    l=bpy.data.lights.new('p','POINT');l.energy=22;l.color=srgb('#ffc080')[:3];l.shadow_soft_size=.1;o=bpy.data.objects.new('p',l);o.location=(x,y,1.2);COL.objects.link(o)
def door(k,x,y,axis='y',s=-1):
    # 1.00 m game door in a steel frame; s = side it faces
    a,b=(x-.62,x+.62),(y,y+s*.08)
    if axis=='y':k.box('steel',a[0],a[1],min(b),max(b),0,2.32);k.box('door',x-.5,x+.5,min(y,y+s*.11),max(y,y+s*.11),.02,2.12);k.box('letter',x+.36,x+.4,min(y,y+s*.16),max(y,y+s*.16),.85,1.25)
    else:k.box('steel',min(x,x+s*.08),max(x,x+s*.08),y-.62,y+.62,0,2.32);k.box('door',min(x,x+s*.11),max(x,x+s*.11),y-.5,y+.5,.02,2.12)
def sign(x,y,z,s=1,ry=0):
    r=(math.pi/2,0,ry);d=V((math.sin(ry),-math.cos(ry),0))*.03;u=V((math.cos(ry),math.sin(ry),0))
    p=V((x,y,z))+d;text('TEST',.75*s,p+V((0,0,2.75*s)),r);text('HOUSE',.75*s,p+V((0,0,2.05*s)),r);text('01',2.1*s,p+V((0,0,.38*s)),r)
    a=p-u*1.05*s;b=p+u*1.05*s;k=Mesh();k.quad('orange',a,b,b+V((0,0,.09*s)),a+V((0,0,.09*s)));k.end()
def dvw(x,y,z,s,ry=0):
    r=(math.pi/2,0,ry);d=V((math.sin(ry),-math.cos(ry),0));u=V((math.cos(ry),math.sin(ry),0));p=V((x,y,z))+d*.1;text('DVW',s,p,r,ex=.04)
    w=s*.95;a=p-u*w-V((0,0,.28*s));b=p+u*w-V((0,0,.28*s));k=Mesh();k.quad('orange',a,b,b+V((0,0,.07*s)),a+V((0,0,.07*s)));k.end()
def bw(name,h):
    q=N(name);uv=q.uv();b=brick(q,uv,.4,.2,.008,h,h,'#2b2a29');n=q.noise(uv,.5,8);f=q.noise(uv,9,6);q.l(q.mul(q.mul(b.outputs[0],n,.75,1.15),f,.88,1.1),q.b.inputs['Base Color']);q.set(Roughness=.88);q.bump(q.math('SUBTRACT',1,b.outputs[1]),.7,.012);return q.m
def formwork():   # poured concrete with panel joints
    q=N('cw');uv=q.uv();b=brick(q,uv,2.4,1.5,.012,'#85837f','#75736f','#3a3937',0);n=q.noise(uv,.7,8);f=q.noise(uv,6,6);q.l(q.mul(q.mul(b.outputs[0],n,.72,1.15),f,.92,1.07),q.b.inputs['Base Color']);q.set(Roughness=.75);q.bump(q.math('SUBTRACT',1,b.outputs[1]),.6,.01);return q.m
def ply():
    q=N('ply');uv=q.uv();b=brick(q,uv,1.22,2.44,.006,'#c39d68','#b08a58','#4a3620',0);mp=q.n('ShaderNodeMapping');mp.inputs['Scale'].default_value=(9,.8,1);q.l(uv,mp.inputs[0]);n=q.noise(mp.outputs[0],1.6,8);q.l(q.mul(b.outputs[0],n,.75,1.12),q.b.inputs['Base Color']);q.set(Roughness=.7);return q.m
M['block']=bw('block','#6a6967');M['ply']=ply();M['cw']=formwork();M['plaster']=plain('plaster','#5c5b59',.85,0,.12,.4,.006);M['earth']=plain('earth','#6b6053',.9,0,.16,.4,.012);M['white']=plain('white','#c9c8c4',.6);M['tgt']=plain('tgt','#a8231f',.7)
# ---- plants
def leafmat(n,a,b):
    q=N(n);o=q.n('ShaderNodeObjectInfo');g=q.n('ShaderNodeNewGeometry');f=q.math('FRACT',q.math('ADD',o.outputs['Random'],g.outputs['Random Per Island']));q.l(q.ramp(f,[(0,srgb(a)),(1,srgb(b))]),q.b.inputs['Base Color']);q.set(Roughness=.7);return q.m
M['needle']=leafmat('needle','#1a2413','#36432199'[:7]);M['bark']=plain('bark','#3b2a20',.95,0,.3,3);M['blade']=leafmat('blade','#2c3617','#58602c');M['dry']=leafmat('dry','#8c7a48','#5c6532')
M['peb']=leafmat('peb','#2f2f32','#77757a')
def raw(name,v,f,mat):
    me=bpy.data.meshes.new(name)
    me.from_pydata(v,[],f);me.materials.append(M[mat]);return me
def pine(seed,h):
    r=random.Random(seed);v=[];f=[];z=h*.13
    while z<h*.985:
        t=(z-h*.13)/(h*.87);L=(1-t)**.85*h*.21*r.uniform(.7,1.15)+.25
        for i in range(r.randint(6,8)):
            a=r.uniform(0,6.283);zz=z;z=zz+r.uniform(-.014,.014)*h;d=V((math.cos(a),math.sin(a),0));s=V((-d.y,d.x,0));n=max(4,int(L*5.5));l=L*r.uniform(.7,1.1);up=.25*(t-.3)
            for j in range(n):
                q=(j+.6)/n;p=d*(l*q)+V((0,0,z+up*l*q-.16*l*q*q));w=.42*(1.15-q)*min(1.2,.35+l*.22)+.1
                for sd in(-1,1):
                    for c in range(2):
                        e=p+s*sd*w*r.uniform(.8,1.5)+d*w*r.uniform(.3,1)+V((0,0,r.uniform(-.28,.12)*w));o=V((0,0,.05))+d*.09;b=len(v);v+=[tuple(p-o),tuple(p+o),tuple(e)];f.append((b,b+1,b+2))
            z=zz
        z+=h*.0125*r.uniform(.8,1.3)
    me=raw('pine',v,f,'needle');b=len(v);bm=bmesh.new();bm.from_mesh(me);me.materials.append(M['bark']);R=h*.012
    A=[bm.verts.new((R*math.cos(i*1.0472),R*math.sin(i*1.0472),0)) for i in range(6)];T=bm.verts.new((0,0,h*.97))
    for i in range(6):q=bm.faces.new((A[i],A[(i+1)%6],T));q.material_index=1
    bm.to_mesh(me);return me
def tuft(seed,n,h,sp,mat,w):
    r=random.Random(seed);v=[];f=[]
    for i in range(n):
        a=r.uniform(0,6.283);d=V((math.cos(a),math.sin(a),0));s=V((-d.y,d.x,0))*w;o=d*r.uniform(0,sp*.35);H=h*r.uniform(.6,1.1);P=[o,o+d*sp*.35+V((0,0,H*.6)),o+d*sp*r.uniform(.6,1.1)+V((0,0,H))];b=len(v);v+=[tuple(P[0]-s),tuple(P[0]+s),tuple(P[1]+s),tuple(P[1]-s),tuple(P[2])];f+=[(b,b+1,b+2,b+3),(b+3,b+2,b+4)]
    return raw('tuft',v,f,mat)
PINES=[pine(i,h) for i,h in enumerate((17,20,23,26))];ORN=[tuft(i,150,1.0,.62,'dry',.007) for i in range(3)];TURF=[tuft(9+i,60,.1,.22,'blade',.004) for i in range(4)]
def inst(me,x,y,s=1,z=0):
    o=bpy.data.objects.new('i',me);o.location=(x,y,z);o.rotation_euler=(0,0,random.uniform(0,6.28));o.scale=(s,s,s*random.uniform(.9,1.1));COL.objects.link(o)
def bed(k,x0,x1,y0,y1,step=.95):
    k.box('dirt',x0,x1,y0,y1,0,.06)
    if FAR:step*=1.5
    x=x0+.4
    while x<x1-.2:
        y=y0+.4
        while y<y1-.2:
            if random.random()<.8:inst(random.choice(ORN),x+random.uniform(-.2,.2),y+random.uniform(-.2,.2),random.uniform(.6,1.15))
            y+=step
        x+=step
def forest(ok,n=1500):
    c=0
    while c<n:
        x,y=random.uniform(-300,300),random.uniform(-12,190)
        if ok(x,y):inst(random.choice(PINES),x,y,random.uniform(.75,1.1));c+=1
def inpoly(x,y,P):
    r=False;j=len(P)-1
    for i in range(len(P)):
        (a,b),(c,d)=P[i],P[j]
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:r=not r
        j=i
    return r
def ground(cam,walk,road):
    k=Mesh();k.quad('soil',(-400,-300,-.05),(400,-300,-.05),(400,400,-.05),(-400,400,-.05))
    k.quad('gravel',*[(x,y,-.02) for x,y in road]);k.quad('slab',*[(x,y,.03) for x,y in walk]);k.end('g')
    c=V(cam[0]);t=(V(cam[1])-c);t.z=0;t.normalize();s=V((-t.y,t.x,0));n=0
    for i in range(26000):
        d=1.5+38*random.random()**1.6;p=c+t*d+s*random.uniform(-.85,.85)*(d+1)
        if inpoly(p.x,p.y,walk) or inpoly(p.x,p.y,road):continue
        inst(random.choice(TURF),p.x,p.y,random.uniform(.8,1.5)*(1+d*.02),-.05)
def pebbles(cam,road,walk,n=22000,ok=None):
    vs=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,.7),(0,0,-.7)];fs=[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]
    P=[];r=random
    for i in range(5):
        v=[];f=[]
        for j in range(26):
            a=r.uniform(.012,.032);c=V((r.uniform(-.3,.3),r.uniform(-.3,.3),0));b=len(v);t=r.uniform(0,3)
            for x,y,z in vs:x,y=x*1.3,y*.9;v.append((c.x+a*(x*math.cos(t)-y*math.sin(t)),c.y+a*(x*math.sin(t)+y*math.cos(t)),a*z+.004))
            f+=[tuple(b+q for q in w) for w in fs]
        P.append(raw('peb',v,f,'peb'))
    c=V(cam[0]);t=V(cam[1])-c;t.z=0;t.normalize();s=V((-t.y,t.x,0))
    for i in range(n):
        d=1.5+30*r.random()**1.5;p=c+t*d+s*r.uniform(-.9,.9)*(d+1)
        if (ok(p.x,p.y) if ok else inpoly(p.x,p.y,road) and not inpoly(p.x,p.y,walk)):inst(r.choice(P),p.x,p.y,1,-.02)
def world():
    w=bpy.data.worlds.new('w');sc.world=w
    try:w.use_nodes=True
    except Exception:pass
    t=w.node_tree;t.nodes.clear();N_=t.nodes.new;L=t.links.new
    o=N_('ShaderNodeOutputWorld');b=N_('ShaderNodeBackground');g=N_('ShaderNodeTexCoord');x=N_('ShaderNodeSeparateXYZ');L(g.outputs['Generated'],x.inputs[0])
    def ramp(st):
        r=N_('ShaderNodeValToRGB');e=r.color_ramp.elements
        while len(e)<len(st):e.new(.5)
        for q,(p,c) in zip(e,st):q.position=p;q.color=srgb(c)
        return r
    sky=ramp([(0,'#c9764a'),(.07,'#c48a6c'),(.18,'#8d8791'),(.42,'#525c70'),(1,'#2c3649')]);L(x.outputs[2],sky.inputs[0])
    cl=ramp([(0,'#f08a3e'),(.12,'#d9784a'),(.3,'#7a6468'),(.6,'#474c5a')]);L(x.outputs[2],cl.inputs[0])
    # flat cloud layer: project the view direction on a plane
    dv=N_('ShaderNodeVectorMath');dv.operation='DIVIDE';cx=N_('ShaderNodeCombineXYZ');mz=N_('ShaderNodeMath');mz.operation='ADD';mz.inputs[1].default_value=.12;L(x.outputs[2],mz.inputs[0])
    for i in range(3):L(mz.outputs[0],cx.inputs[i])
    L(g.outputs['Generated'],dv.inputs[0]);L(cx.outputs[0],dv.inputs[1]);n=N_('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1.5;n.inputs['Detail'].default_value=9;n.inputs['Distortion'].default_value=.5;L(dv.outputs[0],n.inputs['Vector'])
    mk=N_('ShaderNodeValToRGB');mk.color_ramp.elements[0].position=.46;mk.color_ramp.elements[1].position=.68;L(n.outputs[0],mk.inputs[0])
    mx=N_('ShaderNodeMixRGB');L(mk.outputs[0],mx.inputs[0]);L(sky.outputs[0],mx.inputs[1]);L(cl.outputs[0],mx.inputs[2]);L(mx.outputs[0],b.inputs[0]);b.inputs[1].default_value=.8;L(b.outputs[0],o.inputs[0])
def fill():
    for e,r,a,c in((1.5,(58,0,-28),50,'#b9c4dd'),(.2,(80,0,150),12,'#ff9a58')):
        l=bpy.data.lights.new('f','SUN');l.energy=e;l.angle=math.radians(a);l.color=srgb(c)[:3];o=bpy.data.objects.new('f',l);o.rotation_euler=[math.radians(v) for v in r];COL.objects.link(o)
def render(cam,out,lens=26,w=1440,h=810,sam=64,th=2,exp=1.2):
    c=bpy.data.cameras.new('c');c.lens=lens;c.clip_end=900;o=bpy.data.objects.new('c',c);o.location=cam[0];o.rotation_euler=(V(cam[1])-V(cam[0])).to_track_quat('-Z','Y').to_euler();COL.objects.link(o);sc.camera=o
    # keep vertical lines vertical like an architecture photo
    e=o.rotation_euler;p=e.x-math.pi/2;o.rotation_euler=(math.pi/2,0,e.z);c.shift_y=math.tan(p)*lens/36
    sc.render.engine='CYCLES';y=sc.cycles;y.samples=sam;y.use_adaptive_sampling=True;y.adaptive_threshold=.03;y.use_denoising=True;y.denoiser='OPENIMAGEDENOISE';y.max_bounces=5;y.diffuse_bounces=3;y.glossy_bounces=3;y.caustics_reflective=False;y.sample_clamp_indirect=4
    sc.render.threads_mode='FIXED';sc.render.threads=th;sc.render.resolution_x=w;sc.render.resolution_y=h;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=exp
    sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=93;sc.render.filepath=out;bpy.ops.render.render(write_still=True)
