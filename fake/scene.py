"""Blocky Nightmares "which one is not human?" - the pictures.
  python fake/scene.py ITEM.json SAMPLES WIDTH OUT_DIR FRAMES     frames 0-11 = the loop, 100-123 = the fake one shows himself, writes OUT_DIR/meta.json (where heads and feet are)
Everything is modelled here, own characters."""
import bpy,math,sys,random,json,os
from mathutils import Vector,noise
IT=json.load(open(sys.argv[1]));MODE='base';N,RX,OUT=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4].rstrip('/')+'/';FR=[int(x) for x in sys.argv[5].split(',')]
R=random.Random(7);FLAT=MODE in('mask','depth')
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=16 if MODE=='mask' else (4 if MODE=='depth' else N);sc.cycles.use_denoising=not FLAT;sc.cycles.max_bounces=4
sc.render.resolution_x=RX;sc.render.resolution_y=RX*16//9;sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.image_settings.color_depth='16' if MODE=='depth' else '8'
sc.view_settings.view_transform='Raw' if FLAT else 'AgX'
W=bpy.data.worlds.new('w');sc.world=W;W.use_nodes=True;BG=W.node_tree.nodes['Background']
def world(c,s):BG.inputs[0].default_value=(*c,1);BG.inputs[1].default_value=0 if FLAT else s
ID={};DMAX=[6.]
def mat(n,c,ro=.5,me=0,em=0,ec=None,bump=0,sc_=300,c2=None,cs=6,tr=0,alpha=1):
    m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=ro;b.inputs['Metallic'].default_value=me
    if tr:b.inputs['Transmission Weight'].default_value=tr
    if em:b.inputs['Emission Color'].default_value=(*(ec or c),1);b.inputs['Emission Strength'].default_value=em
    if c2:
        x=t.nodes.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=cs;x.inputs['Detail'].default_value=8;r=t.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.38;r.color_ramp.elements[1].position=.62;r.color_ramp.elements[0].color=(*c,1);r.color_ramp.elements[1].color=(*c2,1)
        g=t.nodes.new('ShaderNodeNewGeometry');t.links.new(g.outputs['Position'],x.inputs['Vector']);t.links.new(x.outputs[0],r.inputs[0]);t.links.new(r.outputs[0],b.inputs['Base Color'])
    if bump:
        x=t.nodes.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=sc_;y=t.nodes.new('ShaderNodeBump');y.inputs['Strength'].default_value=bump;t.links.new(x.outputs[0],y.inputs['Height']);t.links.new(y.outputs[0],b.inputs['Normal'])
    return m
def add(o,m,tag=None,bev=0,smooth=True):
    o.data.materials.append(m)
    if bev:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3;b.limit_method='ANGLE'
    if smooth and hasattr(o.data,'polygons'):
        for p in o.data.polygons:p.use_smooth=True
    ID[o.name]=tag;return o
def box(p,s,m,tag=None,bev=.01,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p,rotation=rot);o=bpy.context.object;o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return add(o,m,tag,bev,bev>0)
def cyl(p,r,h,m,tag=None,bev=.004,rot=(0,0,0),r2=None,v=48):
    bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r if r2 is None else r2,depth=h,location=p,rotation=rot);return add(bpy.context.object,m,tag,bev)
def ball(p,s,m,tag=None,rot=(0,0,0),sub=4,rough=0,rs=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=p,rotation=rot);o=bpy.context.object;s=(s,)*3 if not hasattr(s,'__len__') else s
    if rough:
        k=R.uniform(0,99)
        for v in o.data.vertices:v.co*=1+rough*noise.noise(v.co*rs+Vector((k,k,k)))
    o.scale=s;return add(o,m,tag)
def mesh(v,f,m,tag=None,th=0,bev=0,smooth=False):
    me=bpy.data.meshes.new('p');me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new('p',me);bpy.context.collection.objects.link(o)
    if th:s=o.modifiers.new('s','SOLIDIFY');s.thickness=th;s.offset=0
    return add(o,m,tag,bev,smooth)
def lathe(prof,p,m,tag=None,n=64,rot=(0,0,0)):
    v=[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z) for i in range(n) for r,z in prof];k=len(prof);f=[(i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+j+1,i*k+j+1) for i in range(n) for j in range(k-1)];o=mesh(v,f,m,tag,smooth=True);o.location=p;o.rotation_euler=rot;return o
def tube(pts,r,m,tag=None,cyc=False,r2=None):
    c=bpy.data.curves.new('t','CURVE');c.dimensions='3D';c.bevel_depth=1;c.bevel_resolution=4;c.use_fill_caps=True;s=c.splines.new('POLY');s.points.add(len(pts)-1);s.use_cyclic_u=cyc
    for i,(q,a) in enumerate(zip(s.points,pts)):q.co=(*a,1);q.radius=r if r2 is None else r+(r2-r)*i/(len(pts)-1)
    o=bpy.data.objects.new('t',c);bpy.context.collection.objects.link(o);c.materials.append(m);ID[o.name]=tag;return o
def light(k,p,e,c,sz=.3,to=None):
    if FLAT:return
    l=bpy.data.lights.new('l',k);l.energy=e;l.color=c
    if k=='AREA':l.size=sz
    elif k=='SUN':l.angle=sz
    else:l.shadow_soft_size=sz
    o=bpy.data.objects.new('l',l);bpy.context.collection.objects.link(o);o.location=p
    if to:o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler()
def cam(p,to,lens):
    c=bpy.data.cameras.new('c');c.sensor_fit='VERTICAL';c.sensor_height=36;c.lens=lens;c.clip_end=2000;o=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler();sc.camera=o
def grid(x0,x1,y0,y1,nx,ny,h,m,tag=None):
    v=[(x0+(x1-x0)*i/nx,y0+(y1-y0)*(j/ny)**2,0) for i in range(nx+1) for j in range(ny+1)];v=[(x,y,h(x,y)) for x,y,_ in v];f=[(i*(ny+1)+j,(i+1)*(ny+1)+j,(i+1)*(ny+1)+j+1,i*(ny+1)+j+1) for i in range(nx) for j in range(ny)];return mesh(v,f,m,tag,smooth=True)
def text(s,p,sz,m,rot,tag=None):
    c=bpy.data.curves.new('x','FONT');c.body=s;c.size=sz;c.align_x='CENTER';c.align_y='CENTER';c.extrude=.0006;o=bpy.data.objects.new('x',c);bpy.context.collection.objects.link(o);o.location=p;o.rotation_euler=rot;c.materials.append(m);ID[o.name]=tag;return o
def scatter(proto,pts,m,tag=None):
    'many copies of one small mesh, joined in one object'
    V=[];F=[]
    for x,y,z,s,a,lean in pts:
        k=len(V);ca,sa=math.cos(a),math.sin(a)
        for px,py,pz in proto[0]:V.append((x+(px*ca-py*sa+lean*pz*pz)*s,y+(px*sa+py*ca)*s,z+pz*s))
        F+=[tuple(k+i for i in f) for f in proto[1]]
    return mesh(V,F,m,tag)
def pine(x,y,z,h,m,tr,tag=None):
    tube([(x,y,z),(x,y,z+h*.95)],h*.022,tr,tag,r2=h*.004)
    for i in range(9):
        q=i/9;r=h*.20*(1-q)**.8+h*.012;zz=z+h*(.14+.84*q);v=[(x,y,zz+h*.135)];n=18
        for k in range(n):a=2*math.pi*k/n+i;rr=r*(1 if k%2 else .62)*R.uniform(.85,1.12);v.append((x+rr*math.cos(a),y+rr*math.sin(a),zz-(.05*h if k%2 else 0)*(1-q)))
        mesh(v,[(0,1+k,1+(k+1)%n) for k in range(n)],m,tag)
def mitten(p,side,m,cuff,to):
    'a hand in a thick glove, palm down, fingers away from you'
    x,y,z=p;ball((x,y,z),(.062,.088,.036),m,sub=4,rough=.05);ball((x+side*.002,y+.075,z-.004),(.052,.058,.030),m,sub=4,rough=.05);ball((x-side*.062,y+.018,z-.006),(.024,.050,.024),m,rot=(0,0,side*.55),sub=3,rough=.05)
    a=Vector(p);b=Vector(to);d=(b-a).normalized();tube([tuple(a+d*.07),tuple(a+d*.105)],.060,cuff);tube([tuple(a+d*.10),tuple(a+d*.3),tuple(b)],.058,m,r2=.085)

from bpy_extras.object_utils import world_to_camera_view as wcv
PLACE,CAST,ACTS,FAKE,CLUE=IT['place'],IT['cast'],IT['acts'],IT['fake']-1,IT['clue'];S=math.sin;BX=[(-1.62,4.1),(0,3.75),(1.62,4.1)]
def M(c,ro=.6,**k):return mat('m',c,ro,**k)
class Who:
    def __init__(s,i):
        x,y=BX[i];s.i=i;s.fake=i==FAKE;s.P=[];C={**CAST,**(IT.get('each') or [{}]*3)[i]};k=C.get('size',1);s.k=k;s.C=C;s.base=(x,y,(.17 if s.fake and CLUE=='float' else 0))
        r=s.root=s.e(s.base);r.scale=(k,k,k);sk,hr,sh,pa,dk=M(C.get('skin',(.97,.62,.36))),M(C.get('hair',(.10,.045,.02))),M(C['shirt']),M(C['pants']),M(C.get('shoe',(.03,.03,.04)));wt=M((.9,.9,.9));s.legs=[];s.arms=[];X=C.get('extra',[])
        for a in(-1,1):
            p=s.e((.25*a,0,1.0),r);s.b((.48,.48,.92),(0,0,-.5),pa,p,.04);back=s.fake and CLUE=='feet';d=1 if back else -1;s.b((.5,.56,.14),(0,.03*d,-.93),dk,p,.03)
            if CLUE=='feet':s.b((.46,.34,.17),(0,.40*d,-.915),wt,p,.05)
            s.legs.append(p)
        s.b((1.0,.52,1.0),(0,0,1.5),sh,r,.05)
        if 'tie' in X:s.b((.16,.03,.62),(0,-.27,1.62),M((.55,.06,.05)),r,.01);s.b((.34,.03,.12),(0,-.265,1.95),wt,r,.01)
        if 'dress' in X:s.b((1.06,.60,.62),(0,0,.86),sh,r,.06)
        if 'apron' in X:s.b((.74,.03,.95),(0,-.275,1.30),wt,r,.02)
        if 'backpack' in X:s.b((.84,.34,.84),(0,.42,1.52),M((.55,.10,.06)),r,.06);[s.b((.13,.05,.86),(a*.32,-.27,1.55),M((.40,.07,.05)),r,.01) for a in(-1,1)]
        if 'scarf' in X:s.b((.80,.66,.20),(0,0,2.02),M((.75,.10,.08)),r,.05);s.b((.20,.06,.55),(.22,-.30,1.72),M((.75,.10,.08)),r,.02)
        if 'badge' in X:s.b((.17,.03,.20),(.26,-.275,1.70),M((1,.75,.15),.3,me=.8),r,.02)
        if 'box' in X:s.b((.95,.70,.62),(0,-.62,1.28),M((.50,.31,.15),.8),r,.02);s.b((.14,.72,.63),(0,-.62,1.285),M((.70,.55,.32),.5),r,.01)
        if IT.get('names'):
            s.b((.74,.03,.32),(0,-.272,1.62),wt,r,.02);t=text(IT['names'][i],(0,0,0),.30,M((.05,.06,.10)),(math.pi/2,0,0));t.parent=r;t.location=(0,-.292,1.62);s.P.append(t)
        for a in(-1,1):p=s.e((.76*a,0,1.92),r);s.b((.48,.48,.96),(0,0,-.44),sh,p,.05);s.b((.46,.46,.2),(0,0,-1.0),sk,p,.05);s.arms.append(p)
        h=s.head=s.e((0,0,2.0),r);s.b((.66,.62,.62),(0,0,.34),sk,h,.12)
        if 'cap' in X:cc=M(C.get('cap',(.75,.12,.06)));s.b((.74,.70,.22),(0,.01,.66),cc,h,.06);s.b((.66,.36,.06),(0,-.46,.58),cc,h,.02);s.b((.72,.14,.30),(0,.28,.42),hr,h,.04)
        else:s.b((.72,.68,.16),(0,.01,.68),hr,h,.05);s.b((.72,.10,.12),(0,-.29,.59),hr,h,.03);s.b((.72,.16,.42 if 'long' not in X else .80),(0,.27,.45 if 'long' not in X else .26),hr,h,.04)
        if 'long' in X:[s.b((.10,.60,.74),(.36*a,.02,.24),hr,h,.03) for a in(-1,1)]
        if 'bun' in X:s.b((.34,.30,.28),(0,.10,.86),hr,h,.08)
        if 'tails' in X:[s.b((.20,.22,.52),(.47*a,.05,.30),hr,h,.06) for a in(-1,1)]
        if 'moustache' in X:s.b((.30,.03,.05),(0,-.322,.265),hr,h,.01)
        s.wh,s.pu,s.br=[],[],[];s.W=M((1,1,1),.4,em=.12);s.B=M((.004,.004,.005),1)
        for a in(-1,1):s.wh.append(s.b((.14,.02,.18),(.14*a,-.315,.39),s.W,h));s.pu.append(s.b((.080,.02,.11),(.14*a,-.327,.38),s.B,h));s.br.append(s.b((.17,.02,.04),(.14*a,-.322,.52),hr,h))
        s.lid=[s.b((.17,.03,.20),(.14*a,-.328,.39),sk,h,.01) for a in(-1,1)]
        if 'glasses' in X:g=M((.05,.05,.06),.3);[s.b(z,p,g,h) for a in(-1,1) for z,p in(((.21,.02,.022),(.14*a,-.345,.495)),((.21,.02,.022),(.14*a,-.345,.285)),((.022,.02,.22),(.14*a-.10,-.345,.39)),((.022,.02,.22),(.14*a+.10,-.345,.39)))]
        mc=M((.22,.02,.02));s.mo=s.b((.20,.02,.035),(0,-.322,.17),mc,h);s.sm=[s.b((.045,.02,.075),(.115*a,-.322,.20),mc,h) for a in(-1,1)];s.op=s.b((.22,.02,.13),(0,-.322,.17),mc,h,.02)
        te=M((.35,.65,1),.1,em=.6,ec=(.3,.6,1));s.te=[s.b((.05,.02,.10),(.14*a,-.335,.24),te,h) for a in(-1,1)];s.te_=[s.b((.05,.02,.05),(.14*a,-.335,.10),te,h) for a in(-1,1)];tt=M((.95,.93,.85),.3,em=.25);s.teeth=[s.b((.050,.02,.085),(-.24+.0535*j,-.334,.155+.028*abs(j-4.5)/4.5),tt,h,.004) for j in range(10)];s.big=s.b((.58,.02,.17),(0,-.326,.165),M((.02,0,0)),h,.02);rd=M((1,.05,.02),.4,em=14,ec=(1,.03,.01));s.dot=[s.b((.05,.02,.05),(.14*a,-.340,.385),rd,h) for a in(-1,1)]
        if s.fake and CLUE=='shadow':
            for o in s.P:o.visible_shadow=False
        if s.fake and CLUE=='reflect':
            for o in s.P:o.visible_glossy=False
        if s.fake and CLUE=='horns':
            q=[]
            for a in(-1,1):
                for j in range(5):q.append(s.b((.17-.03*j,.17-.03*j,.20),(a*(.22+.10*j),0,.80+.15*j),hr,h));
                for j in range(4):q.append(s.b((.10,.10,.62),(a*(.88+.16*j),0,.05-.0*j),hr,s.root));q[-1].rotation_euler=(0,a*(.5+.28*j),0);q[-1].location=(a*(1.08+.10*j),0,1.0-.12*j)
            for o in q:
                for f in('visible_camera','visible_diffuse','visible_glossy'):setattr(o,f,False)
        s.face('n')
    def e(s,p,par=None):e=bpy.data.objects.new('e',None);bpy.context.collection.objects.link(e);e.parent=par;e.location=p;return e
    def b(s,z,p,m,par,bev=0):o=box((0,0,0),z,m,None,bev);o.parent=par;o.location=p;s.P.append(o);return o
    def face(s,k,shut=False):
        hide=lambda L,h:[setattr(o,'hide_render',h) for o in L];ev=k=='evil';hide(s.sm,k not in('smile',));hide(s.te+s.te_,k!='cry');hide(s.teeth+[s.big]+s.dot,not ev);hide([s.mo],ev or k=='laugh');hide([s.op],k!='laugh');hide(s.wh,ev);hide(s.lid,not shut or ev)
        for o in s.pu:o.scale=(1.9,1,1.75) if ev else (1,1,1)
        s.mo.scale=(.7,1,1) if k in('cry','stare') else (1,1,1)
        for i,o in enumerate(s.br):o.rotation_euler=(0,(.45 if i else -.45) if k=='cry' else ((-.40 if i else .40) if ev else 0),0)
D=[Who(i) for i in range(3)]
# ------------------------------------------------------------------ places: chars stand at y about 4, you look from y = -1
LAMP=[];AMB=[]
def L(k,p,e,c,sz=.3,to=None,main=False):
    n=len(bpy.data.objects);light(k,p,e,c,sz,to);o=bpy.data.objects[-1] if 0 else [x for x in bpy.data.objects if x.type=='LIGHT'][-1]
    return o
def spot(p,to,e,c,size=1.45,soft=.10):
    l=bpy.data.lights.new('s','SPOT');l.energy=e;l.color=c;l.spot_size=size;l.spot_blend=.6;l.shadow_soft_size=soft;o=bpy.data.objects.new('s',l);bpy.context.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler();LAMP.append((l,e))
def area(p,e,c,sz,to):
    l=bpy.data.lights.new('a','AREA');l.energy=e;l.color=c;l.size=sz;o=bpy.data.objects.new('a',l);bpy.context.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler();AMB.append((l,e))
WD=M((.20,.12,.07),.7,c2=(.15,.09,.05),cs=5);GR=M((.05,.13,.035),.95,c2=(.035,.09,.025),cs=3,bump=.4,sc_=40);PA=M((.30,.29,.27),.8,c2=(.22,.21,.20),cs=4);WH=M((.6,.6,.58),.6);PO=M((.05,.05,.06),.4,me=.6);SNW=M((.70,.76,.86),.85,c2=(.60,.67,.80),cs=1.2,bump=.35,sc_=22)
def house(x,y,c,lit,snow=False):
    box((x,y,2),(7,5,5),M(c,.8),None,.02);mesh([(x-4,y-3,4.4),(x+4,y-3,4.4),(x+4,y+3,4.4),(x-4,y+3,4.4),(x-4,y,7),(x+4,y,7)],[(0,1,5,4),(2,3,4,5),(0,4,3),(1,2,5)],SNW if snow else M((.10,.05,.05),.8));Y=M((1,.75,.35),.5,em=4.5,ec=(1,.62,.22));K=M((.01,.012,.02),.2)
    for i,(dx,z) in enumerate(((-2,1.4),(2,1.4),(-2,3.4),(2,3.4))):box((x+dx,y-2.52,z),(1.2,.05,1.2),Y if i in lit else K);box((x+dx,y-2.55,z),(.08,.05,1.2),WH);box((x+dx,y-2.55,z),(1.2,.05,.08),WH)
    box((x,y-2.52,.7),(1.1,.06,2.2),M((.12,.05,.03)))
def tree(x,y,s,m=None):
    box((x,y,.6*s),(.45*s,.45*s,2*s),WD,None,.03)
    for dx,dy,z,q in((0,0,2.5,2.2),(.6,.2,3.4,1.5),(-.6,-.1,3.2,1.4),(0,0,4.1,1.1)):box((x+dx*s,y+dy*s,z*s),(q*s,q*s,q*.8*s),m or GR,None,.06)
def bpine(x,y,s):
    box((x,y,.4*s),(.35*s,.35*s,1.2*s),WD)
    for j in range(4):q=2.3-.5*j;box((x,y,(1.2+.75*j)*s),(q*s,q*s,.42*s),M((.025,.075,.05),.9),None,.04);box((x,y,(1.42+.75*j)*s),(q*.92*s,q*.92*s,.10*s),SNW,None,.03)
def lamp(x,y,z=5.05):box((x,y+.3,z/2-.1),(.14,.14,z+.3),PO,None,.02);box((x,y,z),(.46,.62,.22),PO,None,.03);box((x,y,z-.15),(.34,.46,.06),M((1,.85,.55),.4,em=30,ec=(1,.78,.42)),None,.01)
def frame():
    F=M((.42,.36,.28),.6);box((-1.60,.42,1.6),(.30,.30,3.6),F,None,.02);box((1.60,.42,1.6),(.30,.30,3.6),F,None,.02);box((0,.42,3.62),(3.5,.30,.32),F,None,.02);box((0,-.1,-.05),(4,1.3,.12),M((.24,.13,.07),.4,c2=(.18,.10,.05),cs=6),None,0)
HI=CLUE=='horns'
def keylight(c=(1,.80,.50),e=5200):
    if HI:spot((0,9.4,13.5),(0,3.2,0),e*3.4,c,.75,.05)
    else:spot((0,12.6,4.8),(0,2.2,0),e,c)
def porch():
    world((.035,.055,.13),.55)
    for i in range(18):box((0,.75+i*.285,-.06),(6.4,.275,.10),WD,None,.012)
    box((0,14,-.35),(60,18,.1),GR,None,0)
    for i in range(8):box((0,6.6+i*1.05,-.27),(1.9,.98,.08),PA,None,.03)
    box((0,19,-.27),(60,5.5,.1),M((.05,.05,.055),.6),None,0);box((0,16.0,-.24),(60,.5,.16),PA,None,.02)
    for x in(-3.0,3.0):box((x,5.6,1.5),(.22,.22,3.2),WH,None,.02)
    for x in range(-14,15):
        if abs(x)>1:box((x*.672,14.6,.18),(.16,.06,1.05),WH,None,.02)
    for z in(-.02,.42):
        for s in(-1,1):box((s*5.6,14.65,z),(9.2,.05,.10),WH)
    house(-6.4,26,(.20,.15,.13),(3,));house(5.2,26,(.13,.16,.20),(0,));house(16,27,(.18,.17,.12),(1,));house(-17,27,(.15,.13,.17),());tree(-6.8,13.2,1.1);tree(7.6,12.4,1.2);lamp(0,12.6);frame();keylight()
    light('SUN',(6,-6,10),.35,(.45,.58,1),.4,(0,4,0));area((0,-.9,2.7),46,(1,.86,.66),1.4,(0,4,1.3));light('AREA',(-5,2.5,4.5),70,(.35,.5,1),2,(0,4,1.2))
def school():
    world((.04,.05,.07),.35);FL=M((.045,.05,.05),.04) if CLUE=='reflect' else M((.20,.21,.20),.28,c2=(.17,.18,.175),cs=1.2);WL=M((.42,.46,.40),.8);LK=[M((.06,.20,.34),.35,me=.3),M((.05,.17,.30),.35,me=.3)];TL=M((.10,.105,.10),.5)
    box((0,9,-.03),(5.2,24,.06),FL,None,0)
    if CLUE!='reflect':
        for y in range(0,18):box((0,y*1.1,.003),(5.2,.02,.004),TL,None,0)
        for x in range(-2,3):box((x*1.04,9,.003),(.02,24,.004),TL,None,0)
    for s in(-1,1):
        box((s*2.62,9,1.9),(.06,24,3.8),WL,None,0)
        for i in range(26):
            y=.4+i*.62;box((s*2.42,y,1.02),(.34,.58,1.98),LK[i%2],None,.015)
            for z in(1.72,1.62,1.52):box((s*2.245,y,z),(.012,.30,.022),TL,None,0)
            box((s*2.24,y-.20,1.05),(.02,.04,.14),PO,None,.005)
    box((0,9,3.75),(5.2,24,.06),M((.5,.5,.48),.9),None,0)
    for i in range(5):box((0,1.8+i*3.6,3.70),(.9,1.6,.05),M((1,1,.95),.5,em=(3.0 if i in(1,4) else .12),ec=(.85,1,.92)),None,.01)
    box((0,17.4,1.9),(5.2,.06,3.8),WL,None,0)
    for s in(-1,1):box((s*.62,17.32,1.15),(1.18,.06,2.3),M((.25,.10,.06),.5),None,.01);box((s*.62,17.28,1.6),(.55,.04,.9),M((.6,.8,1),.3,em=2.6,ec=(.45,.65,1)),None,.01)
    box((0,17.2,2.62),(.95,.08,.34),M((.1,.6,.2),.4,em=2.5,ec=(.1,1,.3)),None,.01);text('EXIT',(0,17.14,2.62),.26,M((1,1,1),.5,em=2),(math.pi/2,0,0))
    box((-1.1,17.25,3.0),(.0,.0,.0),WL);cl=cyl((1.55,17.3,2.9),.34,.06,M((.9,.9,.88)),None,.01,(math.pi/2,0,0));box((1.55,17.24,3.0),(.03,.02,.24),PO);box((1.63,17.24,2.9),(.18,.02,.03),PO)
    if HI:spot((0,8.6,3.62),(0,2.2,0),2600,(.90,1,.92),1.5,.04)
    else:spot((0,12.4,3.55),(0,2.4,0),3600,(.88,1,.93),1.3,.07)
    area((0,-.9,2.9),40,(.85,.95,1),1.4,(0,4,1.3));light('AREA',(0,5.4,3.6),24,(.85,1,.92),.9,(0,5.4,0))
def street():
    world((.03,.045,.10),.5);AS=M((.030,.032,.038),.05 if CLUE=='reflect' else .16,bump=.05 if CLUE=='reflect' else .12,sc_=5);box((0,14,-.06),(60,34,.1),AS,None,0)
    for i in range(12):box((-2.9 if i%2 else 2.9,1+i*2.2,-.005),(.16,1.2,.012),M((.65,.62,.50),.5),None,0)
    # bus shelter behind them, houses, lamp, sign
    GLS=M((.10,.16,.20),.06);box((0,7.2,2.95),(5.6,1.5,.14),PO,None,.03)
    for x in(-2.7,2.7):box((x,7.8,1.45),(.10,.10,2.95),PO,None,.01)
    box((0,7.85,1.55),(5.3,.04,2.1),GLS,None,0);box((0,7.45,.55),(3.6,.45,.09),WD,None,.02);[box((x,7.5,.27),(.09,.35,.54),PO) for x in(-1.5,1.5)]
    box((3.35,6.4,1.5),(.09,.09,3.1),PO);box((3.35,6.35,2.95),(.75,.05,.75),M((.06,.22,.55),.4),None,.03);text('BUS',(3.35,6.31,2.95),.30,WH,(math.pi/2,0,0));box((0,21,.02),(60,3,.2),PA,None,.02)
    house(-7,27,(.16,.13,.12),(1,));house(4.5,27,(.12,.14,.18),(2,));house(15,28,(.16,.15,.11),());tree(-7.5,17.5,1.2);tree(8.6,16.5,1.2);lamp(0,12.4,5.4);keylight((1,.82,.55),9000)
    light('SUN',(6,-6,10),.55,(.45,.58,1),.4,(0,4,0));area((0,-.9,2.7),105,(.80,.88,1),1.4,(0,4,1.3));light('AREA',(-5,2.5,4.5),60,(.35,.5,1),2,(0,4,1.2))
def snow():
    world((.05,.08,.17),.6);h=lambda x,y:.05*noise.noise(Vector((x*.6,y*.6,0)))*min(1,abs(y-3)/3)+max(0,y-12)*.02;grid(-24,24,-1,46,90,90,h,SNW)
    house(-6.2,25,(.22,.10,.07),(0,3),True);house(5.6,26,(.12,.15,.20),(1,),True);bpine(-5.2,12,1.2);bpine(5.6,11.2,1.3);bpine(-9.5,17,1.5);bpine(9.6,18,1.6);bpine(2.9,16,1.1)
    for z,r in((.38,.44),(1.02,.33),(1.50,.24)):ball((-3.35,7.6,z),r,SNW)
    box((-3.35,7.6,1.74),(.56,.56,.05),PO);box((-3.35,7.6,1.92),(.36,.36,.34),PO,None,.02);[ball((-3.35+a*.08,7.38,1.55),.03,PO,sub=2) for a in(-1,1)];tube([(-3.35,7.36,1.48),(-3.35,7.10,1.46)],.035,M((1,.35,.05)),r2=.008);lamp(0,12.6);keylight((1,.84,.60),5200)
    if CLUE=='prints':
        FT=M((.24,.32,.50),.95)
        for i,(x,y) in enumerate(BX):
            if i==FAKE:continue
            t=y+.75;s=1
            while t<13:xx_=x*(1+(t-y)*.10)+s*.20;box((xx_,t,h(xx_,t)+.010),(.26,.42,.016),FT,None,.004);s=-s;t+=.62
            for a in(-1,1):box((x+a*.27,y-.62,.014),(.30,.46,.016),FT,None,.004);box((x+a*.27,y-1.25,.014),(.30,.46,.016),FT,None,.004)
    light('SUN',(6,-6,10),.40,(.45,.58,1),.4,(0,4,0));area((0,-.9,2.7),40,(.85,.92,1),1.4,(0,4,1.3));light('AREA',(-5,2.5,4.5),60,(.35,.5,1),2,(0,4,1.2))
def park():
    world((.03,.05,.11),.5);box((0,14,-.32),(60,40,.1),GR,None,0);box((0,6,-.27),(5.6,16,.1),PA,None,.02)
    for i in range(14):box((0,.3+i*1.0,-.215),(5.6,.03,.012),M((.18,.18,.17),.8),None,0)
    RD=M((.55,.10,.07),.5,me=.3);BL=M((.08,.22,.50),.5,me=.3);CH=M((.45,.45,.47),.3,me=.8)
    for x in(-2.6,.4):
        for dy in(-.7,.7):box((x,9.6+dy*.6,1.8),(.14,.14,3.9),BL,None,.01,(dy*.36,0,0))
    box((-1.1,9.6,3.65),(3.3,.16,.16),BL,None,.01)
    for x in(-1.9,-.3):
        for a in(-.22,.22):box((x+a,9.6,2.3),(.03,.03,2.7),CH,None,0)
        box((x,9.6,.86),(.62,.30,.06),M((.12,.12,.13),.6),None,.01)
    [box((3.9+a*.42,10.0,1.5),(.08,.08,3.1),M((.7,.7,.72),.3,me=.8),None,.01) for a in(-1,1)];box((3.9,10.0,2.95),(1.0,.9,.08),RD,None,.02)
    for k in range(7):box((3.9,10.0,.2+.38*k),(.84,.06,.05),M((.7,.7,.72),.3,me=.8),None,.005)
    box((3.9,8.4,1.45),(.9,3.9,.08),RD,None,.02,(.74,0,0))
    box((-3.9,7.2,.20),(1.9,.55,.08),WD,None,.02);box((-3.9,7.45,.55),(1.9,.06,.5),WD,None,.02);[box((-3.9+a*.8,7.2,-.02),(.08,.45,.40),PO,None,.01) for a in(-1,1)]
    for x in range(-20,21):
        if abs(x)>3:box((x*.8,17.5,.25),(.07,.07,1.1),PO,None,.005)
    for z in(.05,.72):box((0,17.5,z),(32,.04,.05),PO)
    house(-7,28,(.16,.13,.12),(1,));house(5,28,(.12,.14,.18),(2,));house(16,29,(.16,.15,.11),(0,));tree(-7.4,13,1.3);tree(8.0,14,1.2);tree(-2.4,21,1.1);lamp(0,12.6);keylight((1,.82,.55),6000)
    light('SUN',(6,-6,10),.45,(.45,.58,1),.4,(0,4,0));area((0,-.9,2.7),60,(.85,.9,1),1.4,(0,4,1.3));light('AREA',(-5,2.5,4.5),60,(.35,.5,1),2,(0,4,1.2))
globals()[PLACE]()
def act(w,k,t,f):
    'one of the small loops; t runs 0..2 pi in 12 pictures'
    o=.55 if CLUE=='late' and w.fake else 0;t=t-o*2;i=w.i;A=w.arms;H=w.head;w.root.location=w.base;w.root.rotation_euler=(0,0,0);shut=(f in(5,6) if i!=1 else f in(8,9)) and not(w.fake and CLUE=='eyes');out=0 if i<1 else 1
    for a in A:a.rotation_euler=(0,0,0);a.scale=(1,1,1)
    for l in w.legs:l.rotation_euler=(0,0,0)
    H.rotation_euler=(.02,.05*S(t),.05*S(t));A[0].rotation_euler=(.04*S(t),0,0);A[1].rotation_euler=(-.04*S(t),0,0);fc='smile'
    if k=='wave':A[out].rotation_euler=(0,(1 if out==0 else -1)*(2.98+.20*S(2*t)),0)
    if k=='cry':fc='cry';H.rotation_euler=(.20,0,.03*S(2*t));w.root.location.z=w.base[2]+.016*abs(S(3*t));A[0].rotation_euler=A[1].rotation_euler=(-.10,0,0)
    if k=='laugh':fc='laugh';H.rotation_euler=(-.14+.07*S(3*t),0,0);w.root.location.z=w.base[2]+.03*abs(S(3*t))
    if k=='stare':fc='stare';H.rotation_euler=(0,0,0);A[0].rotation_euler=A[1].rotation_euler=(0,0,0)
    if k=='nod':H.rotation_euler=(.13+.13*S(2*t),0,0)
    if k=='point':A[1-out if i==1 else (1 if i==0 else 0)].rotation_euler=(-1.45+.05*S(2*t),0,0);fc='stare'
    if k=='dance':w.root.location.z=w.base[2]+.10*abs(S(t));w.root.rotation_euler=(0,.10*S(t),0);A[0].rotation_euler=(0,1.9+1.0*S(t),0);A[1].rotation_euler=(0,-1.9+1.0*S(t),0);w.legs[0].rotation_euler=(0,.14*S(t),0);w.legs[1].rotation_euler=(0,.14*S(t),0)
    if 'box' in w.C.get('extra',[]):A[0].rotation_euler=(-1.10,.25,0);A[1].rotation_euler=(-1.10,-.25,0);H.rotation_euler=(.02,.05*S(t),.05*S(t))
    w.face(fc,shut)
    for i_,o_ in enumerate(w.te):o_.location.z=.27-.10*((f/12+.5*i_)%1)
    for i_,o_ in enumerate(w.te_):o_.location.z=.14-.12*((f/12+.5*i_+.4)%1)
RV=IT.get('reveal','lunge')
def pose(f):
    for l,e in LAMP:l.energy=e
    for l,e in AMB:l.energy=e
    if f<100:
        for w in D:act(w,ACTS[w.i],2*math.pi*f/12,f)
        return
    u=f-100;e=lambda a,b:max(0,min(1,(u-a)/(b-a)));sm=lambda x:x*x*(3-2*x);B=D[FAKE];q=sm(e(0,4))
    for w in D:
        act(w,ACTS[w.i],0,0)
        if w is not B:d=(BX[FAKE][0]-BX[w.i][0]);w.face('n');w.head.rotation_euler=(0,0,.75*sm(e(4,9))*(1 if d>0 else -1));w.root.location.x+=(-.35 if d>0 else .35)*sm(e(6,12))
    for i,a in enumerate(B.arms):r=a.rotation_euler;a.rotation_euler=(r[0]*(1-q),r[1]*(1-q),0)
    B.root.rotation_euler=(0,0,0);B.head.rotation_euler=(0,.95*sm(e(3,8))*(1-.55*e(15,19)),0);B.face('smile' if u<9 else 'evil');w=e(14,23)**1.7;x,y,z=B.base;k=B.k;yt=1.13 if k>.9 else .95
    B.root.location=(x*(1-w),y+(yt-y)*w,z-(.25 if k>.9 else -.42)*w)
    if RV=='tall':g=1+.45*sm(e(8,13));B.root.scale=(k*(1+.0*g),k,k*g);B.root.location.z=z-(.25+(1.0*k))*w if k>.9 else z-.35*w
    for i,a in enumerate(B.arms):
        if u>=10:a.rotation_euler=(-1.75*sm(e(13,18)),(.25 if i else -.25)*sm(e(13,18)),0);a.scale=(1,1,1+.35*sm(e(13,18)))
    dk=u in(6,8,11) or (RV=='dark' and 11<=u<14)
    for l,E_ in LAMP:l.energy=E_*(.10 if dk else 1)
    for l,E_ in AMB:l.energy=E_*(1.6 if u>14 else (.15 if dk and RV=='dark' else 1))
cam((0,-1.02,1.92),(0,4.0,1.32),22.5)
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True);pose(0);bpy.context.view_layer.update();c=sc.camera;P=lambda p:[round(q,4) for q in(lambda v:(v.x,1-v.y))(wcv(sc,c,Vector(p)))]
    m={k:[] for k in('head','mouth','feet','front','chest','eyes')}
    for i,(x,y) in enumerate(BX):k=D[i].k;z=D[i].base[2];m['head'].append(P((x,y,z+2.95*k)));m['mouth'].append(P((x,y-.35*k,z+2.17*k)));m['eyes'].append(P((x,y-.35*k,z+2.39*k)));m['chest'].append(P((x,y-.3*k,z+1.62*k)));m['feet'].append(P((x,y-.2,.05)));m['front'].append(P((x*(1.10 if not HI else 1),(y-1.75) if HI else y-1.35,0)))
    json.dump(m,open(OUT+'meta.json','w'))
    for f in FR:pose(f);sc.render.filepath=f'{OUT}f{f:03d}.png';bpy.ops.render.render(write_still=True)
