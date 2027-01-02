# First-person places for Would You Survive? choice Shorts (all modelled here, nothing taken from others).
# done: kitchen   (places with a fourth picture, MODE done: the thing is already done, e.g. the lid is on the pan)
#   python sets.py SET MODE SAMPLES WIDTH OUT      MODE = base | alt | mask | depth
# base = normal light, alt = the danger light, mask = one flat colour per thing you can choose, depth = metres/DMAX
import bpy,math,sys,random
from mathutils import Vector,noise
SET,MODE,N,RX,OUT=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
R=random.Random(7);FLAT=MODE in('mask','depth')
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=16 if MODE=='mask' else (4 if MODE=='depth' else N);sc.cycles.use_denoising=not FLAT;sc.cycles.max_bounces=5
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
# ------------------------------------------------------------------ places
def kitchen():
    DMAX[0]=4;alt=MODE=='alt';world((.10,.11,.16),.30)
    ST=mat('st',(.42,.40,.38),.32,c2=(.20,.19,.185),cs=9);CAB=mat('cab',(.045,.075,.085),.45);WALL=mat('wa',(.42,.37,.31),.8);TI=mat('ti',(.62,.60,.55),.22);GR=mat('gr',(.20,.19,.17),.9);CH=mat('ch',(.70,.70,.72),.16,1);STL=mat('stl',(.45,.45,.47),.30,1,bump=.05,sc_=900);BK=mat('bk',(.012,.012,.014),.22);IR=mat('ir',(.03,.03,.032),.38,.5,bump=.12,sc_=500);WD=mat('wd',(.36,.19,.09),.5,c2=(.24,.12,.055),cs=14)
    box((0,.86,.875),(3.6,.66,.045),ST,bev=.006);box((0,.90,.42),(3.6,.60,.84),CAB,bev=.004)
    for x in(-1.15,-.62,.62,1.15):box((x,.592,.44),(.49,.02,.76),CAB,bev=.012);tube([(x-.12,.565,.76),(x+.12,.565,.76)],.007,CH)
    box((0,1.25,1.4),(4,.08,2.8),WALL,None,0)
    for i in range(-9,10):
        for j in range(5):box((i*.152+(.076 if j%2 else 0),1.202,.95+j*.078),(.147,.014,.073),TI,bev=.004)
    box((0,1.21,1.08),(3.6,.012,.44),GR,bev=0)
    # stove: oven front, glass top, four burners, knobs
    box((0,.585,.44),(.60,.035,.80),STL,bev=.008);box((0,.565,.40),(.50,.012,.42),BK,bev=.01);tube([(-.23,.535,.665),(.23,.535,.665)],.012,CH)
    box((0,.86,.902),(.60,.56,.012),BK,bev=.004)
    KN=[box((0,.560,.79),(.58,.02,.10),STL,bev=.006)]
    for i,x in enumerate((-.22,-.11,.11,.22)):cyl((x,.540,.79),.026,.034,BK,'knob',.004,(math.pi/2,0,0));box((x,.522,.803),(.004,.004,.02),mat('kw',(.9,.9,.9),.4),'knob',0)
    HOT=mat('hot',(1,.2,.05),.5,em=9,ec=(1,.20,.04))
    for x,y,r in((-.155,.75,.085),(.155,.99,.085),(-.155,.99,.07)):tube([(x+r*math.cos(a),y+r*math.sin(a),.9085) for a in [2*math.pi*i/48 for i in range(48)]],.0016,mat('ri',(.25,.25,.27),.4),cyc=True)
    # the pan, with oil, handle to the right front
    PX,PY=.045,.80;lathe([(0,.912),(.118,.912),(.128,.918),(.150,.962),(.153,.963),(.150,.968),(.144,.962),(.124,.922),(0,.920)],(PX,PY,0),IR,'pan');lathe([(0,.934),(.130,.934)],(PX,PY,0),mat('oil',(.35,.19,.03),.06),'pan');tube([(PX+.13,PY-.075,.955),(PX+.20,PY-.125,.975),(PX+.33,PY-.215,.985)],.0135,BK,'pan')
    for k in range(3):tube([(PX+(.10-.02*k)*math.cos(a),PY+(.10-.02*k)*math.sin(a),.910) for a in [2*math.pi*i/48 for i in range(48)]],.003,HOT,cyc=True)
    # lid: metal, right side, near
    LX,LY,LZ=(PX,PY,.962) if MODE=='done' else (.47,.735,.905)
    box((0,-.2,-.01),(4,2,.02),mat('flo',(.16,.10,.06),.45,c2=(.10,.06,.04),cs=7),None,0)
    lathe([(0,.045),(.03,.0445),(.09,.036),(.135,.018),(.152,.006),(.157,.0),(.150,-.002)],(LX,LY,LZ),mat('lidm',(.62,.62,.65),.20,1),'lid');cyl((LX,LY,LZ+.053),.010,.022,BK,'lid');ball((LX,LY,LZ+.070),(.026,.026,.014),BK,'lid')
    # flour jar with a label, back right
    JR=mat('jr',(.86,.84,.80),.35);lathe([(0,0),(.070,0),(.075,.006),(.075,.155),(.070,.165),(0,.165)],(.42,1.05,.90),JR,'jar');cyl((.42,1.05,1.078),.074,.030,WD,'jar',.008);text('FLOUR',(.418,.9725,.985),.030,mat('tx',(.05,.05,.06),.6),(math.pi/2,0,0),'jar')
    # sink left with tap and a jug of water
    box((-.60,.86,.897),(.44,.40,.012),STL,bev=.03);box((-.60,.85,.900),(.36,.30,.012),mat('sk',(.05,.05,.055),.3,.8),bev=.05)
    tube([(-.60,1.08,.90),(-.60,1.08,1.20)]+[(-.60,1.08-.09+.09*math.cos(a),1.20+.09*math.sin(a)) for a in [math.pi*i/14 for i in range(1,15)]]+[(-.60,.90,1.14)],.0135,CH,'tap');cyl((-.60,1.08,.915),.028,.03,CH,'tap');tube([(-.575,1.08,.95),(-.50,1.065,.975)],.008,CH,'tap')
    lathe([(0,.004),(.052,.004),(.060,.012),(.066,.17),(.070,.185),(.066,.185),(.061,.17),(.055,.016),(0,.012)],(-.385,.735,.903),mat('gls',(.80,.92,.96),.04,tr=1),'jug');lathe([(0,.014),(.054,.016),(.060,.135),(0,.135)],(-.385,.735,.903),mat('wt',(.55,.80,.92),.03,tr=1),'jug')
    # window over the sink, dark outside
    box((-.62,1.20,1.62),(.62,.05,.68),WD,'window',.01);box((-.62,1.172,1.62),(.54,.012,.60),mat('wn',(.006,.012,.03),.05,em=.25,ec=(.05,.09,.20)),'window',0);box((-.62,1.165,1.62),(.024,.02,.60),WD,'window',.004);box((-.62,1.165,1.62),(.54,.02,.022),WD,'window',.004)
    # hood and cupboards
    box((.03,1.02,1.93),(.62,.42,.05),STL,bev=.008);mesh([(-.28,.81,1.955),(.34,.81,1.955),(.34,1.23,1.955),(-.28,1.23,1.955),(-.11,.98,2.25),(.17,.98,2.25),(.17,1.23,2.25),(-.11,1.23,2.25)],[(0,1,5,4),(1,2,6,5),(3,0,4,7),(4,5,6,7)],STL);box((.03,1.10,2.55),(.28,.26,.62),STL)
    for x in(.66,1.12):box((x,1.06,1.88),(.44,.34,.74),CAB,bev=.008);box((x,.885,1.88),(.41,.018,.71),CAB,bev=.012);tube([(x-.16,.865,1.60),(x-.16,.865,1.74)],.006,CH)
    # towel on the oven bar, switch, small things
    v=[];n=14
    for i in range(n+1):
        for j in range(9):v.append((-.19+.15*i/n,.520-.006*math.sin(i*1.3)-.004*j/8,.678-.30*j/8+.004*math.sin(i*.9)))
    mesh(v,[(i*9+j,(i+1)*9+j,(i+1)*9+j+1,i*9+j+1) for i in range(n) for j in range(8)],mat('tw',(.62,.12,.10),.95,c2=(.70,.64,.56),cs=30,bump=.3,sc_=900),'towel',.008,smooth=True)
    box((.24,1.188,1.20),(.075,.012,.115),mat('swp',(.85,.85,.82),.3),'switch',.004);box((.24,1.180,1.20),(.030,.012,.055),mat('swq',(.92,.92,.90),.3),'switch',.004)
    lathe([(0,0),(.045,0),(.055,.13),(.050,.13),(.042,.01),(0,.01)],(-.36,1.09,.90),WD);
    for i in range(5):a=.25*(i-2);tube([(-.36+.01*i,1.09,.93),(-.36+.10*math.sin(a),1.09-.02,1.17+.02*(i%2))],.006,WD if i%2 else CH);ball((-.36+.10*math.sin(a),1.07,1.19+.02*(i%2)),(.020,.007,.032),WD if i%2 else CH,sub=3)
    if alt:light('POINT',(PX,PY,1.20),34,(1,.36,.07),.10);light('POINT',(PX,PY-.02,1.55),20,(1,.30,.05),.15);light('AREA',(0,-.6,2.3),5,(1,.6,.35),1,(0,.8,.9))
    else:light('AREA',(.03,.95,1.90),9,(1,.80,.55),.30,(.03,.85,.9));light('AREA',(-.2,-.9,2.5),26,(1,.83,.62),1.2,(0,.9,.9));light('AREA',(-.62,1.05,1.75),5,(.40,.58,1),.5,(-.4,.3,.9));light('POINT',(PX,PY,.955),.5,(1,.35,.1),.05)
    cam((.02,-.10,1.60),(.02,.92,1.12),15.5)
def field():
    DMAX[0]=60;alt=MODE=='alt';world((.10,.14,.20) if not alt else (.55,.62,.80),.42 if not alt else .9)
    h=lambda x,y:.10*noise.noise(Vector((x*.12,y*.12,0)))+.035*noise.noise(Vector((x*.9,y*.9,3)))+max(0,y-30)*.012
    road=lambda x,y:abs(x+3.0+.10*(y-7)+.5*math.sin(y*.12))
    G=mat('g',(.055,.075,.028),.95,c2=(.095,.090,.036),cs=2.2,bump=.6,sc_=30);D=mat('d',(.085,.062,.045),.75,c2=(.05,.038,.03),cs=3,bump=.5,sc_=22);grid(-45,45,-1,90,120,120,h,G)
    v=[];n=90
    for i in range(n+1):
        y=.8+80*(i/n)**2;c=-3.0-.10*(y-7)-.5*math.sin(y*.12)
        for s in(-1.35,-.45,.45,1.35):x=c+s;v.append((x,y,h(x,y)+(.035 if abs(s)<1 else .012)))
    mesh(v,[(i*4+j,i*4+j+1,(i+1)*4+j+1,(i+1)*4+j) for i in range(n) for j in range(3)],D,smooth=True)
    bl=([(-.012,0,0),(.012,0,0),(.008,.01,.5),(0,.03,1)],[(0,1,2),(0,2,3)]);P=[];Q=[]
    flat=lambda x,y:((x-.35)/.55)**2+((y-3.0)/.95)**2<1
    for _ in range(26000):
        y=.7+22*R.random()**2.0;x=R.uniform(-1,1)*(1.0+y*.72)
        if road(x,y)<1.30:continue
        s=R.uniform(.16,.42)*(.30 if flat(x,y) else 1);(P if R.random()<.6 else Q).append((x,y,h(x,y)-.01,s,R.uniform(0,6.28),R.uniform(.1,.7)))
    scatter(bl,P,mat('b1',(.085,.120,.035),.8));scatter(bl,Q,mat('b2',(.17,.155,.065),.85))
    v=[(.35+.55*math.cos(a)*r,3.0+.95*math.sin(a)*r,h(.35,3)+.045) for r in(1,.0) for a in [2*math.pi*i/40 for i in range(40)]];mesh(v[:40],[tuple(range(40))],mat('fl',(.062,.068,.030),.95,bump=.8,sc_=60),'ground')
    # the lone tree
    TR=mat('tr',(.040,.030,.024),.9,bump=1,sc_=9);LF=mat('lf',(.022,.048,.016),.8,c2=(.040,.070,.020),cs=2);T0=Vector((3.35,12.5,h(3.35,12.5)-.1))
    def br(p,d,l,r,k):
        q=[p];e=d.copy()
        for i in range(5):e=(e+Vector((R.uniform(-.16,.16),R.uniform(-.16,.16),R.uniform(-.04,.12)))).normalized();q.append(q[-1]+e*l/5)
        tube([tuple(x) for x in q],r,TR,'tree',r2=r*.55)
        if k==0 or r<.03:
            for _ in range(2):ball(tuple(q[-1]+Vector((R.uniform(-.35,.35),R.uniform(-.35,.35),R.uniform(-.1,.35)))),(R.uniform(.55,.95),R.uniform(.55,.95),R.uniform(.40,.65)),LF,'tree',sub=3,rough=.55,rs=2.4)
            return
        for i in range(3 if k>1 else 2):
            a=R.uniform(0,6.28);s=R.uniform(.45,.85);br(q[-1 if i else 3],(e+Vector((math.cos(a)*s,math.sin(a)*s,.15))).normalized(),l*.72,r*.58,k-1)
    br(T0,Vector((.03,0,1)),2.5,.26,3)
    # the car on the road, lights on
    cx,cy=-2.55,8.2;cz=h(cx,cy)+.03;PA=mat('pa',(.20,.030,.022),.25,.35);GL=mat('gl',(.012,.016,.022),.05);TY=mat('ty',(.012,.012,.012),.8);RI=mat('ri',(.4,.4,.42),.3,1)
    def prof(P,w,m,taper=0):
        n=len(P);v=[(s*(w-taper*max(0,z-.95)),y,z) for s in(-1,1) for y,z in P];o=mesh(v,[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m,'car',0,.05,True);o.location=(cx,cy,cz);o.rotation_euler=(0,0,.10);return o
    prof([(-2.1,.34),(-2.18,.62),(-2.10,.86),(-1.05,1.0),(1.55,1.02),(2.02,.95),(2.10,.60),(2.02,.34)],.86,PA);prof([(-1.12,.98),(-.42,1.46),(.95,1.48),(1.66,1.02)],.78,GL,.28);prof([(-.46,1.452),(-.36,1.505),(.90,1.52),(1.00,1.468)],.70,PA)
    ry=.10
    def lc(x,y,z):return(cx+x*math.cos(ry)-y*math.sin(ry),cy+x*math.sin(ry)+y*math.cos(ry),cz+z)
    for x in(-.80,.80):
        for y in(-1.32,1.32):cyl(lc(x,y,.33),.33,.22,TY,'car',.03,(0,math.pi/2,ry));cyl(lc(x*1.02,y,.33),.20,.225,RI,'car',.01,(0,math.pi/2,ry),v=10)
        ball(lc(x*.78,-2.13,.70),(.15,.05,.085),mat('hl',(1,.95,.8),.2,em=26,ec=(1,.90,.70)),'car',sub=3)
    box(lc(0,-2.16,.62),(.62,.04,.14),TY,'car',.02,(0,0,ry));box(lc(0,-2.17,.42),(1.6,.05,.10),TY,'car',.02,(0,0,ry));box(lc(0,-2.185,.50),(.36,.02,.09),mat('pl',(.8,.8,.75),.5),'car',.005,(0,0,ry))
    for s in(-1,1):box(lc(s*.92,-.80,1.05),(.16,.09,.11),PA,'car',.03,(0,0,ry))
    # farmhouse far away, one window lit; fence posts
    hx,hy=-13,46;hz=h(hx,hy);WL=mat('wl',(.30,.28,.25),.8);RF=mat('rf',(.06,.05,.05),.8);box((hx,hy,hz+2),(8,6,4.4),WL,'house',0);mesh([(hx-4.4,hy-3.4,hz+4.1),(hx+4.4,hy-3.4,hz+4.1),(hx+4.4,hy+3.4,hz+4.1),(hx-4.4,hy+3.4,hz+4.1),(hx-4.4,hy,hz+7),(hx+4.4,hy,hz+7)],[(0,1,5,4),(2,3,4,5),(0,4,3),(1,2,5)],RF,'house');LW=mat('lw',(1,.7,.3),.5,em=5,ec=(1,.62,.24))
    for x in(-2.2,2.2):box((hx+x,hy-3.03,hz+2.4),(1.2,.06,1.4),LW,'house',0)
    box((hx,hy-3.03,hz+1.1),(1.1,.06,2.2),RF,'house',0)
    for i in range(16):y=6+i*3.2;x=-5.1-.10*(y-7)-.5*math.sin(y*.12);box((x,y,h(x,y)+.5),(.10,.10,1.1),TR,None,.01,(0,R.uniform(-.06,.06),0));tube([(x,y,h(x,y)+.85),(-5.1-.10*(y-3.8)-.5*math.sin((y+3.2)*.12),y+3.2,h(x,y+3.2)+.85)],.008,TR)
    for i in range(46):x=R.uniform(-60,60);y=R.uniform(70,88);ball((x,y,h(x,y)+1.5),(R.uniform(3,6),2,R.uniform(2,4.5)),LF,None,sub=3,rough=.5)
    if not FLAT:
        for s in(-1,1):
            l=bpy.data.lights.new('s','SPOT');l.energy=420;l.color=(1,.88,.66);l.spot_size=.9;l.spot_blend=.8;l.shadow_soft_size=.06;o=bpy.data.objects.new('s',l);bpy.context.collection.objects.link(o);o.location=lc(s*.62,-2.3,.70);o.rotation_euler=(Vector(lc(s*1.1,-9,-.6))-o.location).to_track_quat('-Z','Y').to_euler()
    if alt:light('SUN',(6,30,30),6.5,(.72,.80,1),.02,(-1,6,0));light('SUN',(-10,-6,20),1.2,(.7,.78,1),.3,(0,8,0))
    else:light('SUN',(-6,18,20),1.5,(.50,.64,.92),.5,(0,6,0));light('SUN',(5,-12,14),1.0,(.62,.68,.85),.6,(0,8,0))
    cam((0,-.75,1.62),(.18,8.0,1.75),19)
def ice():
    DMAX[0]=60;alt=MODE=='alt';world((.22,.32,.52) if not alt else (.08,.16,.30),.75 if not alt else .45)
    IC=mat('ic',(.38,.52,.62),.16,c2=(.16,.28,.38),cs=1.3,bump=.10,sc_=14);SN=mat('sn',(.72,.78,.86),.85,c2=(.60,.68,.80),cs=5,bump=.35,sc_=40);WA=mat('wa',(.004,.018,.030),.04,bump=.35,sc_=7);TR=mat('tr',(.03,.024,.022),.9);PN=mat('pn',(.014,.030,.030),.9);WHT=mat('wh',(.80,.86,.93),.8)
    n=64;rim=[]
    for i in range(n):a=2*math.pi*i/n;r=.78+.13*noise.noise(Vector((math.cos(a)*1.7,math.sin(a)*1.7,1)))+(.10 if i%5==0 else 0)-(.06 if i%7==0 else 0);rim.append((r*1.08*math.cos(a),.55+r*.80*math.sin(a)))
    out=[(80*math.cos(2*math.pi*i/n),.55+90*math.sin(2*math.pi*i/n)) for i in range(n)];mid=[(2.6*math.cos(2*math.pi*i/n),.55+2.6*math.sin(2*math.pi*i/n)) for i in range(n)]
    v=[(x,y,.0) for x,y in rim]+[(x,y,0.) for x,y in mid]+[(x,y,0.) for x,y in out]+[(x*1.02,(y-.55)*1.02+.55,-.10) for x,y in rim];f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[(n+i,n+(i+1)%n,2*n+(i+1)%n,2*n+i) for i in range(n)]
    mesh(v,f,IC);mesh(v,[(i,3*n+i,3*n+(i+1)%n,(i+1)%n) for i in range(n)],mat('ed',(.42,.70,.80),.25,bump=.5,sc_=30,em=.05,ec=(.2,.6,.7)))
    mesh([(-3,-3,-.115),(3,-3,-.115),(3,4,-.115),(-3,4,-.115)],[(0,1,2,3)],WA)
    # snow drifts on the ice, thin dark ice ahead to the right, the way you came to the left
    def drift(cx,cy,sx,sy,hh,tag=None,m=SN,seed=0):
        k=36;v=[];
        for j in range(9):
            q=j/8
            for i in range(k):a=2*math.pi*i/k;r=q*(1+.22*noise.noise(Vector((math.cos(a)*1.5+seed,math.sin(a)*1.5,seed))));v.append((cx+sx*r*math.cos(a),cy+sy*r*math.sin(a),.004+hh*(1-q*q)*(1+.4*noise.noise(Vector((r*3*math.cos(a),r*3*math.sin(a),seed))))))
        return mesh(v,[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(8) for i in range(k)],m,tag,smooth=True)
    v=[];nn=60;path=lambda y:-.62-.16*(y-1.2)-.05*max(0,y-6)
    for i in range(nn+1):
        y=1.18+38*(i/nn)**2;w=.34+.035*y
        for s in range(-3,4):v.append((path(y)+s/3*w*(1+.12*noise.noise(Vector((y*2,s,1)))),y,.010+.030*(1-(s/3)**2)))
    mesh(v,[(i*7+j,i*7+j+1,(i+1)*7+j+1,(i+1)*7+j) for i in range(nn) for j in range(6)],SN,'trail',smooth=True)
    FT=mat('ft',(.20,.28,.42),.9);y=1.38;s=1
    while y<16:
        x=path(y)+s*(.09+.008*y);v=[(x+.050*math.cos(a)*(1 if math.sin(a)>0 else .8),y+.125*math.sin(a),.047) for a in [2*math.pi*i/20 for i in range(20)]];mesh(v,[tuple(range(20))],FT,'trail');s=-s;y+=.33+.02*y
    for a in((2.6,5.5,1.1,.7,.10),(-3.6,4.2,1.2,.8,.12),(4.5,9,2,1.2,.16),(1.2,14,3,1.5,.14),(6,18,4,2,.2),(-7,13,3,1.6,.2)):drift(*a,seed=a[0])
    v=[(.62+.75*math.cos(a)*(1+.15*math.sin(3*a)),2.25+.72*math.sin(a),.004) for a in [2*math.pi*i/40 for i in range(40)]];mesh(v,[tuple(range(40))],mat('thin',(.010,.045,.070),.05,bump=.06,sc_=9),'front')
    CK=mat('ck',(.75,.88,.95),.5,em=.12,ec=(.6,.85,1))
    for i in range(13):
        a=math.radians(20+i*140/12+R.uniform(-5,5));p=Vector((.80*math.cos(a),.55+.62*math.sin(a),.006));q=[tuple(p)];d=a
        for k in range(R.randint(4,8)):
            d+=R.uniform(-.45,.45);p=p+Vector((math.cos(d),math.sin(d),0))*R.uniform(.10,.32);q.append(tuple(p))
            if R.random()<.35:
                e=d+R.choice((-1,1))*R.uniform(.5,1);tube([tuple(p),tuple(p+Vector((math.cos(e),math.sin(e),0))*R.uniform(.1,.35))],.003,CK,r2=.001)
        tube(q,.0050,CK,r2=.0012)
    for i in range(12):a=R.uniform(.2,2.9);r=R.uniform(.35,.66);x,y,s=r*math.cos(a),.55+r*.8*math.sin(a),R.uniform(.05,.12);v=[(x+s*math.cos(b)*1.05,y+s*math.sin(b)*.9,-.095) for b in [2*math.pi*k/6 for k in range(6)]];mesh(v,[tuple(range(6))],IC,None,.03,.006)
    # shore, trees, cabin
    g=lambda x,y:.4+.9*max(0,(y-38)/12)+.5*noise.noise(Vector((x*.08,y*.08,0)));grid(-70,70,36,90,60,30,g,WHT)
    for i in range(70):y=R.uniform(41,72);x=R.uniform(-1,1)*(10+y*.55);pine(x,y,g(x,y)-.2,R.uniform(6,12),PN,TR) if abs(x-7.5)>4.5 or y>52 else None
    LG=mat('lg',(.13,.075,.045),.8);cx,cy=7.5,43;cz=g(cx,cy)-.1;box((cx,cy,cz+1.4),(5,4,2.9),LG,'cabin',0);mesh([(cx-3,cy-2.6,cz+2.6),(cx+3,cy-2.6,cz+2.6),(cx+3,cy+2.6,cz+2.6),(cx-3,cy+2.6,cz+2.6),(cx-3,cy,cz+4.9),(cx+3,cy,cz+4.9)],[(0,1,5,4),(2,3,4,5),(0,4,3),(1,2,5)],WHT,'cabin',.25);LW=mat('lw',(1,.7,.3),.5,em=9,ec=(1,.60,.22))
    for x in(-1.4,1.4):box((cx+x,cy-2.03,cz+1.6),(1.0,.06,1.1),LW,'cabin',0)
    box((cx+1.7,cy+.4,cz+4.6),(.6,.6,1.8),LG,'cabin',0)
    GV=mat('gv',(.46,.10,.045),.85,bump=.5,sc_=260);CF=mat('cf',(.05,.05,.06),.9,bump=.4,sc_=200);mitten((-.235,.905,.052),-1,GV,CF,(-.42,.18,-.20));mitten((.235,.905,.052),1,GV,CF,(.42,.18,-.20))
    k=1 if not alt else .35;light('SUN',(-20,40,14),1.5*k,(1,.62,.42),.1,(0,2,0));light('AREA',(0,-2,3.5),70*k,(.55,.72,1),3,(0,1.4,0));light('POINT',(cx,cy-4,cz+1.6),220*k,(1,.6,.25),.3)
    if alt:light('AREA',(-1.5,.2,1.6),40,(.10,.55,.85),1,(0,1,0))
    cam((0,.12,.40),(0,2.0,.30),16.5)
def bedroom():
    DMAX[0]=6;alt=MODE=='alt';world((.06,.08,.15),.35);WL=mat('wl',(.26,.30,.36),.9,c2=(.22,.26,.32),cs=2);FL=mat('fl',(.22,.13,.07),.5,c2=(.15,.09,.05),cs=6);WH=mat('wh',(.62,.60,.56),.55);WD=mat('wd',(.30,.17,.08),.5,c2=(.20,.11,.05),cs=9);BR=mat('br',(.6,.48,.22),.25,1);SHT=mat('sht',(.16,.24,.42),.95,c2=(.13,.20,.37),cs=6,bump=.4,sc_=60)
    box((0,2,-.02),(5,7,.04),FL,None,0);box((0,4.0,1.4),(5,.06,2.8),WL,None,0);box((-1.95,2,1.4),(.06,7,2.8),WL,None,0);box((1.95,2,1.4),(.06,7,2.8),WL,None,0);box((0,2,2.72),(5,7,.05),WH,None,0);box((0,3.96,.07),(4,.04,.14),WH,None,.008)
    # the door, middle left of the far wall
    for d in(-.52,.52):box((-.62+d,3.95,1.06),(.10,.08,2.14),WH,None,.01)
    box((-.62,3.95,2.15),(1.14,.08,.10),WH,None,.01);box((-.62,3.955,1.05),(.94,.05,2.07),WD,'door',.008)
    for z,h_ in((.55,.68),(1.48,.85)):box((-.62,3.925,z),(.66,.02,h_),mat('w3',(.26,.145,.07),.5),'door',.012)
    ball((-.24,3.88,1.02),(.040,.040,.040),BR,'door',sub=4);box((-.62,3.92,.012),(.92,.012,.016),mat('gap',(1,.35,.08),.5,em=9 if alt else .5,ec=(1,.33,.07)),None,0)
    # window with curtains, night town outside, right side of the far wall
    box((.98,3.97,1.55),(1.10,.07,1.30),WH,'window',.01);box((.98,3.93,1.55),(.98,.02,1.18),mat('gl',(.01,.02,.05),.06,em=.55,ec=(.10,.16,.34)),'window',0)
    for x,z,q in((.70,1.15,.05),(.82,1.10,.035),(1.12,1.18,.05),(1.28,1.08,.035),(.98,1.25,.03)):box((x,3.918,z),(q,.004,q*1.3),mat('ln',(1,.8,.4),.5,em=5,ec=(1,.70,.30)),'window',0)
    box((.98,3.91,1.55),(.045,.04,1.18),WH,'window');box((.98,3.91,1.55),(.98,.04,.045),WH,'window')
    for sd in(-1,1):mesh([(.98+sd*(.50+.04*i),3.86-.055*(i%2),z) for i in range(9) for z in(2.32,.55)],[(2*i,2*i+2,2*i+3,2*i+1) for i in range(8)],mat('cu',(.45,.16,.12),.95),None,.012,smooth=True)
    tube([(.35,3.84,2.34),(1.62,3.84,2.34)],.014,BR)
    # sturdy desk with a chair pushed in, right side, nearer
    for x,y in((.70,1.62),(1.72,1.62),(.70,2.30),(1.72,2.30)):box((x,y,.36),(.075,.075,.72),WD,'desk',.006)
    box((1.21,1.96,.745),(1.16,.80,.055),WD,'desk',.01);box((1.21,2.30,.62),(.98,.03,.20),WD,'desk')
    lathe([(0,0),(.085,0),(.090,.015),(.02,.03),(.014,.26),(0,.27)],(1.52,2.14,.775),BR,'lamp');lathe([(.055,.25),(.125,.10),(.120,.10),(.050,.245)],(1.52,2.14,.875),mat('ls',(.9,.75,.45),.8,em=1.5,ec=(1,.68,.32)),'lamp')
    for i,c in enumerate(((.5,.1,.08),(.1,.25,.4),(.6,.5,.2))):box((1.00,2.05,.79+i*.032),(.22,.16,.03),mat('bk%d'%i,c,.7),None,.003,(0,0,.2*i))
    # bed, left, foot towards you
    box((-1.22,1.75,.26),(1.18,2.0,.22),WD,'bed',.02);box((-1.22,1.75,.46),(1.12,1.94,.24),mat('ma',(.7,.68,.64),.9),'bed',.06);box((-1.22,1.50,.555),(1.20,1.55,.13),SHT,'bed',.055);box((-1.22,2.48,.63),(.72,.40,.15),WH,'bed',.06,(.12,0,0));box((-1.22,2.79,.68),(1.22,.06,.95),WD,'bed',.02)
    # alarm on the ceiling above the door, rug, phone on the desk
    cyl((-.10,3.2,2.655),.085,.045,WH,'alarm',.01);ball((-.06,3.13,2.640),(.011,.011,.008),mat('led',(1,.05,.03),.4,em=20,ec=(1,.04,.02)),'alarm',sub=2)
    v=[(.05+.62*math.cos(a),2.75+.62*math.sin(a),.006) for a in [2*math.pi*i/40 for i in range(40)]];mesh(v,[tuple(range(40))],mat('rug',(.38,.34,.28),1,bump=.7,sc_=180));box((.90,1.78,.780),(.085,.165,.010),mat('ph',(.01,.01,.012),.1),'phone',.008,(0,0,.4));box((.90,1.78,.7865),(.076,.150,.001),mat('phs',(.05,.08,.12),.1,em=1.6,ec=(.45,.65,.95)),'phone',.006,(0,0,.4))
    for i,(x,z,w,h_,c) in enumerate(((.12,1.75,.26,.34,(.5,.35,.2)),(.12,1.36,.26,.24,(.2,.35,.4)))):box((x,3.955,z),(w,.02,h_),WD,None,.004);box((x,3.94,z),(w*.82,.01,h_*.84),mat('pi%d'%i,c,.6,c2=tuple(q*.4 for q in c),cs=5),None,0)
    k=.40 if alt else 1;light('POINT',(1.52,2.10,1.02),16*k,(1,.70,.38),.06);light('AREA',(.98,3.75,1.6),16,(.35,.52,1),.9,(.1,1.2,.2));light('AREA',(0,.6,2.6),20*k,(.75,.80,1),1.5,(0,2.8,.6))
    if alt:light('POINT',(-.62,3.70,.10),13,(1,.32,.06),.12);light('POINT',(-.10,2.9,2.45),7,(1,.12,.06),.08)
    cam((.02,-.72,1.62),(.0,2.9,1.08),17.5)
def lift():
    DMAX[0]=3;alt=MODE=='alt';world((.05,.055,.06),.25);ST_=mat('ste',(.42,.43,.45),.30,1,bump=.04,sc_=700);DKS=mat('dks',(.16,.165,.175),.35,1);WP=mat('wp',(.17,.10,.055),.4,c2=(.12,.07,.04),cs=7);FL=mat('fl',(.10,.10,.105),.4,c2=(.06,.06,.065),cs=12);BK=mat('bk',(.012,.012,.014),.3);LM=mat('lm',(1,1,1),.5,em=.7 if alt else 5,ec=(1,.96,.88))
    box((0,1,-.02),(1.9,2.6,.04),FL,None,0)
    for sd in(-1,1):
        box((sd*.93,.6,1.25),(.05,2.6,2.5),ST_,None,0)
        for y in(-.1,.55,1.2):box((sd*.90,y,1.32),(.02,.58,1.55),WP,None,.012)
        tube([(sd*.835,-.4,.92),(sd*.835,1.45,.92)],.020,ST_,'rail')
    box((0,1.86,2.31),(1.9,.08,.42),ST_,None,.006)
    for sd in(-1,1):box((sd*.70,1.86,1.08),(.44,.08,2.16),ST_,None,.006)
    for sd in(-1,1):box((sd*.2425,1.885,1.05),(.480,.03,2.10),DKS,'doors',.004);box((sd*.2425,1.868,1.05),(.36,.006,1.9),mat('dkk',(.21,.215,.225),.28,1),'doors',.004)
    box((0,1.88,1.05),(.006,.05,2.10),BK,'doors',0);box((0,1.80,2.30),(.34,.03,.15),BK,None,.01);text('7' if not alt else '- -',(0,1.782,2.30),.115,mat('num',(1,.2,.05),.4,em=9,ec=(1,.14,.03)),(math.pi/2,0,0))
    # button board with the yellow bell
    box((.70,1.805,1.22),(.29,.03,.98),mat('pn',(.30,.31,.33),.25,1),'panel',.008);bl=mat('btl',(.9,.88,.8),.4,em=1.1,ec=(1,.9,.7))
    for i in range(8):
        x,z=.64+.12*(i%2),1.52-.10*(i//2);cyl((x,1.785,z),.031,.014,ST_,'panel',.002,(math.pi/2,0,0),v=28);cyl((x,1.777,z),.025,.008,bl,'panel',.002,(math.pi/2,0,0),v=28);text(str(8-i),(x,1.7715,z),.030,BK,(math.pi/2,0,0),'panel')
    YL=mat('yl',(1,.55,.03),.4,em=2.4,ec=(1,.50,.02));cyl((.70,1.782,1.04),.055,.018,ST_,'panel',.003,(math.pi/2,0,0));cyl((.70,1.772,1.04),.046,.012,YL,'panel',.003,(math.pi/2,0,0))
    lathe([(0,.030),(.008,.029),(.013,.020),(.015,.006),(.021,-.004),(0,-.004)],(.70,1.764,1.036),BK,'panel');ball((.70,1.764,1.027),(.005,.004,.005),BK,'panel',sub=2)
    for i in range(4):
        for j in range(5):cyl((.655+j*.0225,1.787,.86-i*.022),.0055,.006,BK,'panel',0,(math.pi/2,0,0),v=10)
    # ceiling with four lamps and the hatch
    box((0,.7,2.48),(1.9,2.6,.04),ST_,None,0)
    for x in(-.58,.58):
        for y in(.35,1.30):box((x,y,2.452),(.40,.40,.02),DKS,None,.006);box((x,y,2.442),(.34,.34,.012),LM,None,.004)
    box((0,.98,2.450),(.56,.62,.030),mat('hf',(.09,.09,.095),.4,.8),'hatch',.006);box((0,.98,2.432),(.49,.55,.022),mat('hp',(.32,.33,.35),.4,.9),'hatch',.006);tube([(-.08,.80,2.418),(-.08,.80,2.39),(.08,.80,2.39),(.08,.80,2.418)],.008,BK,'hatch')
    for x in(-.21,.21):
        for y in(.74,1.22):cyl((x,y,2.418),.014,.010,BK,'hatch',0,v=6)
    k=.12 if alt else 1
    for x in(-.58,.58):light('AREA',(x,.35,2.42),9*k,(1,.94,.84),.32,(x,.35,0));light('AREA',(x,1.30,2.42),9*k,(1,.94,.84),.32,(x,1.3,0))
    if alt:light('POINT',(0,.6,2.30),9,(1,.16,.06),.08);light('POINT',(.70,1.60,1.04),.7,(1,.6,.1),.03)
    cam((-.08,-.66,1.46),(.07,1.86,1.47),14.2)
def forest():
    DMAX[0]=30;alt=MODE=='alt';world((.035,.060,.12),.50);BK=mat('bk',(.075,.052,.036),.95,bump=1.4,sc_=11,c2=(.045,.032,.024),cs=5);GR=mat('gr',(.050,.062,.028),.95,c2=(.075,.052,.030),cs=1.6,bump=.8,sc_=16);PT=mat('pt',(.17,.125,.085),.95,c2=(.12,.09,.06),cs=3,bump=.5,sc_=24);LF=mat('lf',(.018,.045,.022),.9);WA=mat('wa',(.02,.05,.07),.05,bump=.5,sc_=9);RK=mat('rk',(.16,.16,.165),.85,bump=.6,sc_=12)
    h=lambda x,y:.16*noise.noise(Vector((x*.25,y*.25,0)))+.05*noise.noise(Vector((x*1.1,y*1.1,4)))+max(0,y-9)*.03;grid(-22,22,-1,40,120,90,h,GR)
    pc=lambda y:-.55-.10*y-.55*math.sin(y*.32);v=[];n=60
    for i in range(n+1):
        y=.3+24*(i/n)**1.6
        for q in(-.55,-.2,.2,.55):v.append((pc(y)+q*(1+.15*noise.noise(Vector((y,q,2)))),y,h(pc(y)+q,y)+(.035 if abs(q)<.3 else .012)))
    mesh(v,[(i*4+j,i*4+j+1,(i+1)*4+j+1,(i+1)*4+j) for i in range(n) for j in range(3)],PT,'path',smooth=True)
    sx=lambda y:1.75+.10*y+.30*math.sin(y*.5+.6);v=[]
    for i in range(n+1):
        y=.6+20*(i/n)**1.6
        for q in(-.62,0,.62):v.append((sx(y)+q,y,h(sx(y),y)+.075))
    mesh(v,[(i*3+j,i*3+j+1,(i+1)*3+j+1,(i+1)*3+j) for i in range(n) for j in range(2)],WA,'stream',smooth=True)
    for i in range(70):y=.8+16*R.random()**1.6;sd=R.choice((-1,1));x=sx(y)+sd*R.uniform(.55,.85);ball((x,y,h(x,y)+.06),(R.uniform(.08,.22),R.uniform(.08,.2),R.uniform(.06,.14)),RK,'stream' if abs(x-sx(y))<.7 else None,sub=3,rough=.35)
    # the big tree in the middle right, roots, and a backpack against it
    def trunk(x,y,r_,hh,tag=None,roots=0):
        z=h(x,y)-.1;P=[(x+.05*r_*math.sin(k*1.3),y,z+hh*k/7) for k in range(8)];tube(P,r_,BK,tag,r2=r_*.62)
        for k in range(roots):a=2*math.pi*k/roots+.3;L_=[(x+math.cos(a)*r_*.6,y+math.sin(a)*r_*.6,z+.55),(x+math.cos(a)*r_*1.25,y+math.sin(a)*r_*1.25,z+.25),(x+math.cos(a+.2)*r_*2.2,y+math.sin(a+.2)*r_*2.2,z+.09)];tube(L_,r_*.42,BK,tag,r2=r_*.10)
    trunk(.92,3.6,.40,9,'tree',8);PK=mat('pk',(.62,.13,.04),.8,bump=.3,sc_=200);z=h(.70,2.98);box((.66,2.98,z+.30),(.40,.24,.52),PK,'pack',.07,(-.14,0,-.15));box((.655,2.85,z+.22),(.30,.11,.24),mat('pk2',(.50,.09,.03),.8),'pack',.04,(-.14,0,-.15));box((.66,2.95,z+.565),(.38,.27,.07),mat('pk3',(.08,.08,.09),.7),'pack',.03,(-.14,0,-.15));tube([(.62,3.0,z+.60),(.66,3.0,z+.67),(.70,3.0,z+.60)],.012,mat('pk4',(.05,.05,.06),.7),'pack')
    for _ in range(85):
        y=R.uniform(5,30);x=R.uniform(-1,1)*(2+y*.62)
        if abs(x-pc(y))<1.0 or abs(x-sx(y))<1.0 or (abs(x-.92)<1.2 and y<6):continue
        trunk(x,y,R.uniform(.13,.30),R.uniform(9,13),None,0)
        if R.random()<.6:pine(x,y,h(x,y)+1.8,R.uniform(7,11),LF,BK)
    fr=([(0,0,0),(-.05,.10,.22),(0,.30,.36),(.05,.10,.22),(0,.12,.25)],[(0,1,4),(0,4,3),(1,2,4),(4,2,3)]);P=[]
    for _ in range(420):
        y=1.9+15*R.random()**1.5;x=R.uniform(-1,1)*(1.4+y*.7)
        if abs(x-pc(y))<.75 or abs(x-sx(y))<.85:continue
        for k in range(7):P.append((x,y,h(x,y),R.uniform(.45,.95),2*math.pi*k/7+R.uniform(-.2,.2),0))
    scatter(fr,P,mat('fe',(.035,.095,.035),.8))
    # two eyes on the path, far enough
    ey=6.0;ex=pc(ey)
    if alt or MODE=='mask':
        FU=mat('fu',(.20,.125,.065),.95,bump=.5,sc_=90);z=h(ex,ey);E2=mat('e2',(1,.9,.4),.3,em=16,ec=(.75,1,.35))
        ball((ex,ey+.42,z+.60),(.21,.52,.25),FU,'eyes',sub=4);ball((ex,ey+.0,z+.70),(.19,.24,.24),FU,'eyes',sub=4);ball((ex,ey-.24,z+.86),(.125,.15,.125),FU,'eyes',sub=4);ball((ex,ey-.37,z+.81),(.065,.07,.055),mat('mz',(.42,.34,.25),.9),'eyes',sub=3);ball((ex,ey-.44,z+.835),(.022,.012,.016),BK,'eyes',sub=2)
        for sd in(-1,1):ball((ex+sd*.095,ey-.20,z+.975),(.042,.03,.052),FU,'eyes',sub=3);ball((ex+sd*.050,ey-.365,z+.885),(.016,.010,.014),E2,'eyes',sub=2);tube([(ex+sd*.12,ey-.06,z+.62),(ex+sd*.13,ey-.12,z+.30),(ex+sd*.13,ey-.14,z+.03)],.062,FU,'eyes',r2=.050);tube([(ex+sd*.14,ey+.80,z+.55),(ex+sd*.15,ey+.78,z+.28),(ex+sd*.15,ey+.72,z+.03)],.070,FU,'eyes',r2=.050)
        tube([(ex+.02,ey+.92,z+.66),(ex+.30,ey+1.05,z+.52),(ex+.48,ey+1.0,z+.62)],.038,FU,'eyes',r2=.03)
    # torch light from your hand, moon from behind the trees
    if not FLAT:
        l=bpy.data.lights.new('t','SPOT');l.energy=900;l.color=(1,.93,.78);l.spot_size=1.25;l.spot_blend=.75;l.shadow_soft_size=.03;o=bpy.data.objects.new('t',l);bpy.context.collection.objects.link(o);o.location=(.35,-.7,1.30);o.rotation_euler=(Vector((-.10,6.0,.55))-o.location).to_track_quat('-Z','Y').to_euler()
    light('SUN',(-8,24,18),2.6,(.42,.58,1),.04,(0,4,0));light('AREA',(0,-1.2,3.2),75,(.40,.52,.9),3,(0,3,0))
    cam((.02,-.95,1.60),(.02,5.0,1.45),18.5)
def sea():
    DMAX[0]=120;alt=MODE=='alt';world((.42,.62,.85),.85 if not alt else .55);n=150
    def wv(x,y):
        a=.16*math.sin(y*1.0+.8*math.sin(x*.35))+.10*math.sin(y*2.3+x*.5+1)+.06*noise.noise(Vector((x*1.6,y*1.6,0)))+.03*noise.noise(Vector((x*5,y*5,2)));return a*(1-.55*math.exp(-((x-0)/2.4)**2))*max(.2,1-y/70)-.02
    SE=mat('se',(.012,.150,.190),.07,c2=(.010,.115,.165),cs=.5,bump=.28,sc_=7);v=[];nx,ny=150,190
    for i in range(nx+1):
        for j in range(ny+1):y=-1.2+62*(j/ny)**2.1;w=2.2+(y+1.2)*1.0;x=(2*i/nx-1)*w;v.append((x,y,wv(x,y)))
    mesh(v,[(i*(ny+1)+j,(i+1)*(ny+1)+j,(i+1)*(ny+1)+j+1,i*(ny+1)+j+1) for i in range(nx) for j in range(ny)],SE,smooth=True)
    # the current: a smooth, sandy lane straight out from the beach; foam left and right of it
    FO=mat('fo',(.90,.95,.97),.7);LN=mat('lnn',(.045,.215,.235),.08,bump=.12,sc_=5);v=[];m_=50
    for i in range(m_+1):
        y=4.2+46*(i/m_)**1.6;w=(.5+.075*y)*min(1,(i/m_*6)**.6+.02)*min(1,((1-i/m_)*7)**.6+.02)
        for q in(-1,-.5,0,.5,1):x=q*w+.3*math.sin(y*.3);v.append((x,y,wv(x,y)+.012))
    for k in range(7):
        y0=9+k*7.2
        for sd in(-1,1):
            v=[];w0_=1.4+.085*y0;L_=(8+y0*.95)
            for i in range(41):
                q=i/40;x=sd*(w0_+L_*q);yy_=y0+.8*math.sin(q*7+k)+.5*math.sin(q*17+k*2);t_=.36+.30*abs(noise.noise(Vector((x*.8,k*3,1))))+.020*y0
                for e in(0,1):v.append((x,yy_+e*t_*1.7,wv(x,yy_)+.07+.10*(1-e)))
            mesh(v,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(40)],FO,None,.05,smooth=True)
    # beach with people, umbrellas, a tower; a rocky point on the right; a yellow buoy to the left = along the shore
    SA=mat('sa',(.72,.56,.36),.95,c2=(.62,.48,.31),cs=.4);hb=lambda x,y:-.35+max(0,y-55)*.10+.25*noise.noise(Vector((x*.05,y*.05,3)));grid(-90,90,54,110,70,30,hb,SA,'beach')
    PL_=mat('pl',(.05,.13,.06),.9)
    for i in range(60):x=R.uniform(-85,85);y=R.uniform(84,104);ball((x,y,hb(x,y)+1.2),(R.uniform(2.5,5),2,R.uniform(2,4)),PL_,None,sub=3,rough=.45)
    C=[(.85,.12,.08),(.95,.75,.10),(.10,.35,.75),(.95,.95,.92)]
    for i in range(11):x=-34+i*6.6+R.uniform(-1.5,1.5);y=R.uniform(61,69);z=hb(x,y);cyl((x,y,z+1.1),.05,2.2,FO,'beach');lathe([(0,2.7),(1.3,2.1),(1.28,2.06),(0,2.6)],(x,y,z),mat('um%d'%i,C[i%4],.7),'beach',n=10)
    for i in range(16):x=R.uniform(-30,30);y=R.uniform(57,62);z=hb(x,y);tube([(x,y,z),(x,y,z+1.25)],.20,mat('pe%d'%i,C[(i+1)%4],.8),'beach');ball((x,y,z+1.55),.19,mat('hd',(.55,.35,.24),.7),'beach',sub=2)
    WT=mat('wt',(.85,.84,.80),.6);RD=mat('rd',(.80,.08,.05),.6);x,y=3.2,58;z=hb(x,y);[tube([(x+a*1.1,y+b*1.0,z-.2),(x+a*.8,y+b*.8,z+2.6)],.09,WT,'beach') for a in(-1,1) for b in(-1,1)];box((x,y,z+3.3),(2.0,2.0,1.4),WT,'beach',.03);box((x,y,z+4.1),(2.6,2.6,.22),RD,'beach',.03);tube([(x+1.2,y,z+4),(x+1.2,y,z+6.6)],.05,WT,'beach');mesh([(x+1.2,y,z+6.6),(x+3.0,y+.1,z+6.4),(x+3.0,y,z+5.5),(x+1.2,y,z+5.6)],[(0,1,2,3)],RD,'beach',.02)
    RK=mat('rk',(.15,.14,.135),.85,bump=.8,sc_=2,c2=(.09,.085,.085),cs=.7)
    for i in range(24):q=i/23;x=9.5+q*15+R.uniform(-1,1);y=19+q*14+R.uniform(-2,2);s_=R.uniform(1.0,2.4)*(.7+q*.7);ball((x,y,.15*s_),(s_,s_*.8,s_*R.uniform(.6,1.0)),RK,'rocks',sub=4,rough=.55,rs=1.6)
    for i in range(16):q=i/15;x=8.0+q*13;y=17.2+q*12;ball((x,y,.18),(R.uniform(.7,1.6),.45,R.uniform(.15,.55)),FO,None,sub=3,rough=.5)
    BY=mat('by',(1,.55,.02),.35)
    for x,y in((-6.2,12.5),(-10.5,14.5),(-15.5,16.5)):s_=1;lathe([(0,-.25),(.42,-.2),(.50,.10),(.30,.55),(.10,1.05),(0,1.08)],(x,y,wv(x,y)),BY,'side');cyl((x,y,wv(x,y)+.16),.47,.10,WT,'side')
    SKN=mat('skn',(.52,.31,.20),.55)
    for sd in(-1,1):tube([(sd*.62,-.35,-.22),(sd*.52,.10,.03),(sd*.36,.62,.10)],.068,SKN,r2=.045);ball((sd*.335,.72,.105),(.048,.078,.026),SKN,sub=4);[tube([(sd*.335+(i-1.5)*.022,.78,.105),(sd*.335+(i-1.5)*.030,.875,.100)],.0105,SKN,r2=.007) for i in range(4)];tube([(sd*.300,.70,.105),(sd*.262,.755,.108)],.013,SKN,r2=.009)
    k=1 if not alt else .55;light('SUN',(-14,-8,16),3.2*k,(1,.90,.74),.02,(0,10,0))
    cam((0,-.95,.62),(0,14,.35),17)
def pool():
    DMAX[0]=40;alt=MODE=='alt';world((.50,.68,.90),1.0)
    DK=mat('dk',(.74,.68,.58),.8,c2=(.66,.60,.50),cs=3,bump=.25,sc_=60);CP=mat('cp',(.88,.86,.82),.5,bump=.1,sc_=120);TL=mat('tl',(.30,.62,.78),.25,c2=(.24,.54,.70),cs=4);LN=mat('ln',(.04,.12,.32),.3)
    WA=mat('wa',(.06,.42,.58),.04,tr=.55,bump=.06,sc_=6);WT=mat('wt',(.92,.92,.90),.45);RD=mat('rd',(.85,.10,.07),.55);CH=mat('ch',(.78,.78,.80),.15,1);HG=mat('hg',(.10,.24,.08),.9,c2=(.16,.32,.10),cs=2,bump=.6,sc_=20)
    X0,X1,Y0,Y1=-1.35,1.35,.9,11.0;dep=lambda y:-1.0-1.6*min(1,max(0,(y-4.5)/4.5))
    # deck around the hole
    box((0,(Y0-6)/2,-.05),(14,Y0+6,.1),DK,None,0);box((0,(Y1+30)/2,-.05),(14,30-Y1,.1),DK,None,0)
    for s in(-1,1):box((s*(X1+(7-X1)/2),(Y0+Y1)/2,-.05),(7-X1,Y1-Y0,.1),DK,None,0)
    for s in(-1,1):box((s*(X1+.17),(Y0+Y1)/2,.025),(.34,Y1-Y0+.68,.05),CP,None,.01)
    for y in(Y0-.17,Y1+.17):box((0,y,.025),(2*X1,.34,.05),CP,None,.01)
    # walls and the sloping floor with a dark lane line
    n=24;v=[];f=[]
    for i in range(n+1):
        y=Y0+(Y1-Y0)*i/n;v+=[(X0,y,dep(y)),(X1,y,dep(y))]
    mesh(v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(n)],TL)
    for s in(X0,X1):mesh([(s,Y0+(Y1-Y0)*i/n,z) for i in range(n+1) for z in(dep(Y0+(Y1-Y0)*i/n),0)],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(n)],TL)
    box((0,Y0,-.6),(2*X1,.02,1.2),TL,None,0);box((0,Y1,-1.4),(2*X1,.02,2.8),TL,None,0)
    v=[];
    for i in range(n+1):y=Y0+.8+(Y1-Y0-1.6)*i/n;v+=[(-.12,y,dep(y)+.01),(.12,y,dep(y)+.01)]
    mesh(v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(n)],LN)
    box((0,Y1-.03,-1.6),(1.2,.02,.24),LN,None,0)
    for x in(-1.6,1.6):box((x,Y1-.03,-.14),(.24,.02,.20),LN,None,0)
    mesh([(X0,Y0,-.12),(X1,Y0,-.12),(X1,Y1,-.12),(X0,Y1,-.12)],[(0,1,2,3)],WA,'pool')
    # depth marks on the edge, near and far
    text('3 FT',(X0-.17,2.3,.052),.16,mat('dm',(.05,.10,.30),.5),(0,0,-math.pi/2),'sign');text('3 FT',(X1+.17,2.3,.052),.16,mat('dm2',(.05,.10,.30),.5),(0,0,math.pi/2),'sign')
    text('9 FT',(-.8,Y1+.17,.052),.26,mat('dm3',(.05,.10,.30),.5),(0,0,0));text('9 FT',(.8,Y1+.17,.052),.26,mat('dm4',(.05,.10,.30),.5),(0,0,0))
    # ladder, right side
    for dy in(-.28,.28):tube([(X1+.30,2.7+dy,0),(X1+.30,2.7+dy,.72),(X1+.12,2.7+dy,.88),(X1-.06,2.7+dy,.72),(X1-.10,2.7+dy,.2),(X1-.10,2.7+dy,-.9)],.026,CH,'ladder')
    for z in(-.25,-.6):box((X1-.10,2.7,z),(.09,.56,.03),CH,'ladder',.005)
    # life ring on a post, left side
    tube([(X0-.55,4.3,0),(X0-.55,4.3,1.65)],.045,WT,'ring');tube([(X0-.55,4.3,1.62),(X0-.55,4.22,1.62)],.02,CH,'ring')
    bpy.ops.mesh.primitive_torus_add(major_radius=.30,minor_radius=.075,location=(X0-.55,4.2,1.22),rotation=(math.pi/2,0,0),major_segments=48,minor_segments=16);o=add(bpy.context.object,RD,'ring')
    for a in range(4):b=a*math.pi/2+math.pi/4;box((X0-.55+.30*math.cos(b),4.19,1.22+.30*math.sin(b)),(.11,.17,.17),WT,'ring',.02,(0,-b,0))
    # lounge chair, right far deck
    def chair(x,y):
        box((x,y,.30),(.62,1.4,.06),WT,'chair',.02);box((x,y+.92,.58),(.62,.62,.06),WT,'chair',.02,(-1.0,0,0))
        for dx in(-.27,.27):
            for dy in(-.6,.6):tube([(x+dx,y+dy,0),(x+dx,y+dy,.30)],.022,CH,'chair')
        box((x,y+.1,.36),(.54,1.2,.04),mat('cu',(.15,.45,.70),.8),'chair',.015)
    chair(X1+.75,6.6)
    # umbrella, hedge, fence, pool house, trees
    tube([(X0-1.9,9.5,0),(X0-1.9,9.5,2.3)],.035,WT);lathe([(0,2.55),(1.1,2.05),(1.08,2.02),(0,2.5)],(X0-1.9,9.5,0),mat('um',(.95,.55,.10),.7),n=12)
    for i in range(36):x=-12+i*.7;ball((x,Y1+3.2+.3*math.sin(i),.7),(.55,.5,.9),HG,None,sub=3,rough=.35)
    box((5.5,Y1+1.2,1.3),(3.2,2.2,2.6),mat('ph',(.88,.82,.72),.8),None,.02);mesh([(3.8,Y1-.05,2.6),(7.2,Y1-.05,2.6),(7.2,Y1+2.45,2.6),(3.8,Y1+2.45,2.6),(3.8,Y1+1.2,3.3),(7.2,Y1+1.2,3.3)],[(0,1,5,4),(2,3,4,5),(0,4,3),(1,2,5)],mat('rf',(.55,.22,.12),.8));box((5.0,Y1+.08,1.0),(.8,.04,1.9),mat('dr',(.22,.30,.38),.6),None,.01)
    for x,y,h_ in((-7,14,5),(-4.5,15.5,6),(8.5,14.5,5.5),(-9,12,4.5)):tube([(x,y,0),(x,y,h_)],.18,mat('bk',(.25,.17,.10),.9));ball((x,y,h_+.6),(1.8,1.8,1.5),HG,None,sub=3,rough=.4)
    # the friend in the deep end, arms up
    if alt or MODE=='mask':
        sx,sy=.22,5.6;SK=mat('sk',(.60,.38,.26),.55);CAP=mat('cap',(.98,.78,.10),.5)
        ball((sx,sy,.03),(.16,.16,.18),SK,'swimmer',sub=4);ball((sx,sy+.012,.115),(.165,.165,.12),CAP,'swimmer',sub=4)
        for s in(-1,1):tube([(sx+s*.19,sy,-.18),(sx+s*.36,sy-.02,.30),(sx+s*.41,sy-.03,.66)],.054,SK,'swimmer',r2=.042);ball((sx+s*.415,sy-.03,.72),(.06,.042,.072),SK,'swimmer',sub=3)
        for i in range(14):a=2*math.pi*i/14;ball((sx+.38*math.cos(a),sy+.30*math.sin(a),-.11),(.12,.08,.035),mat('fo',(.95,.97,.98),.6),'swimmer',sub=2,rough=.3)
    light('SUN',(-10,-6,14),4.2,(1,.95,.86),.03,(0,6,0));light('AREA',(0,-2,6),60,(.70,.82,1),6,(0,4,0))
    cam((0,-.45,1.62),(0,6.5,.05),17.5)
def living():
    DMAX[0]=6;alt=MODE=='alt';world((.05,.07,.13),.30);WL=mat('wl',(.40,.33,.26),.9,c2=(.35,.29,.23),cs=2);FL=mat('fl',(.30,.18,.09),.45,c2=(.21,.12,.06),cs=6);WH=mat('wh',(.66,.63,.58),.55);WD=mat('wd',(.26,.15,.07),.5,c2=(.18,.10,.05),cs=9);BR=mat('br',(.6,.48,.22),.25,1);BK=mat('bk',(.02,.02,.022),.4)
    box((0,2,-.02),(5,7,.04),FL,None,0);box((0,4.0,1.4),(5,.06,2.8),WL,None,0);box((-1.95,2,1.4),(.06,7,2.8),WL,None,0);box((1.95,2,1.4),(.06,7,2.8),WL,None,0);box((0,2,2.72),(5,7,.05),WH,None,0);box((0,3.96,.07),(4,.04,.14),WH,None,.008)
    # tall window, snowy night, long curtains to the floor, right half of the far wall
    box((.72,3.97,1.45),(1.20,.07,1.70),WH,'window',.01);box((.72,3.93,1.45),(1.08,.02,1.58),mat('gl',(.01,.02,.05),.06,em=.6,ec=(.12,.18,.36)),'window',0)
    for i in range(26):box((.72+R.uniform(-.5,.5),3.918,.70+R.uniform(0,1.5)),(.010,.003,.010),mat('sn',(1,1,1),.5,em=2.5),'window',0)
    box((.72,3.91,1.45),(.045,.04,1.58),WH,'window');box((.72,3.91,1.45),(1.08,.04,.045),WH,'window')
    CU=mat('cu',(.55,.12,.10),.95,c2=(.42,.08,.07),cs=8,bump=.3,sc_=80)
    for sd in(-1,1):
        x0=.72+sd*.66;mesh([(x0+sd*.05*i,3.86-.07*(i%2),z) for i in range(10) for z in(2.40,.02)],[(2*i,2*i+2,2*i+3,2*i+1) for i in range(9)],CU,'curtain',.014,smooth=True)
    tube([(-.05,3.84,2.42),(1.55,3.84,2.42)],.016,BR)
    # space heater on the floor, right next to the right curtain, glowing bars
    HX,HY=1.28,3.58;HM=mat('hm',(.78,.76,.72),.35,.3)
    box((HX,HY,.27),(.40,.20,.46),HM,'heater',.03);box((HX,HY,.03),(.50,.30,.04),BK,'heater',.01)
    box((HX,HY-.102,.29),(.32,.01,.32),BK,'heater',.004)
    GLO=mat('glo',(1,.25,.05),.5,em=14 if alt else 7,ec=(1,.28,.05))
    for k in range(5):box((HX,HY-.108,.17+k*.06),(.29,.012,.018),GLO,'heater',.004)
    cyl((HX+.14,HY-.11,.49),.018,.02,BK,'heater',.003,(math.pi/2,0,0))
    # power strip on the floor in front, white, with plugs and a red switch, cords to the heater and the lamp
    SX,SY=.82,2.05;PS=mat('ps',(.90,.89,.86),.35)
    box((SX,SY,.025),(.46,.085,.045),PS,'strip',.012);box((SX-.19,SY,.052),(.045,.045,.012),mat('rs',(.9,.08,.05),.4,em=1.5,ec=(1,.1,.05)),'strip',.004)
    for k in range(3):box((SX-.06+k*.11,SY,.062),(.05,.05,.035),BK,'strip',.006)
    CO=mat('co',(.04,.04,.045),.5)
    tube([(SX+.16,SY,.03),(SX+.35,SY+.5,.012),(HX-.05,HY-.5,.012),(HX,HY+.05,.02)],.008,CO,'strip');tube([(SX+.05,SY,.03),(SX-.2,SY+.6,.012),(-.6,3.0,.012),(-1.55,3.55,.02)],.007,CO)
    # sofa along the left wall, facing right, a folded blanket on it
    SO=mat('so',(.16,.28,.30),.9,c2=(.12,.22,.24),cs=5,bump=.35,sc_=90);SX2=-1.45
    box((SX2,2.3,.24),(.90,2.1,.30),SO,'sofa',.05);box((SX2-.35,2.3,.62),(.22,2.1,.60),SO,'sofa',.08)
    for y in(1.30,3.30):box((SX2,y,.42),(.92,.22,.40),SO,'sofa',.08)
    for y in(1.82,2.78):box((SX2+.06,y,.45),(.74,.92,.14),SO,'sofa',.06)
    box((SX2+.05,2.95,.56),(.55,.42,.09),mat('bl',(.85,.72,.40),.95,c2=(.70,.52,.25),cs=14,bump=.4,sc_=120),'sofa',.04)
    for x,y in((SX2-.35,1.3),(SX2+.35,1.3),(SX2-.35,3.3),(SX2+.35,3.3)):cyl((x,y,.045),.03,.09,WD,'sofa')
    # low coffee table in the middle with a burning candle and a phone
    for x,y in((-.55,1.85),(.15,1.85),(-.55,2.45),(.15,2.45)):box((x,y,.19),(.05,.05,.38),WD,None,.006)
    box((-.20,2.15,.40),(.86,.72,.045),WD,None,.01)
    CX,CY=-.32,2.02;cyl((CX,CY,.50),.045,.16,mat('wx',(.93,.90,.82),.6),'candle',.006);tube([(CX,CY,.58),(CX,CY,.605)],.0025,BK,'candle')
    ball((CX,CY,.635),(.016,.016,.040),mat('fla',(1,.7,.25),.5,em=40,ec=(1,.62,.20)),'candle',sub=3);ball((CX,CY,.625),(.008,.008,.016),mat('flb',(.6,.8,1),.5,em=20,ec=(.5,.7,1)),'candle',sub=2)
    box((.02,2.25,.428),(.085,.165,.010),mat('ph',(.01,.01,.012),.1),'phone',.008,(0,0,-.5));box((.02,2.25,.4345),(.076,.150,.001),mat('phs',(.05,.08,.12),.1,em=1.6,ec=(.45,.65,.95)),'phone',.006,(0,0,-.5))
    # floor lamp in the far left corner, rug, picture, little plant
    tube([(-1.55,3.55,0),(-1.55,3.55,1.55)],.014,BR,'lamp');cyl((-1.55,3.55,.015),.14,.03,BR,'lamp');lathe([(.10,1.50),(.20,1.78),(.19,1.78),(.09,1.50)],(-1.55,3.55,0),mat('ls',(.9,.75,.45),.8,em=1.5,ec=(1,.68,.32)),'lamp')
    v=[(-.20+1.05*math.cos(a),2.35+.75*math.sin(a),.006) for a in [2*math.pi*i/40 for i in range(40)]];mesh(v,[tuple(range(40))],mat('rug',(.42,.36,.30),1,bump=.7,sc_=180))
    box((-.85,3.955,1.55),(.55,.02,.42),WD,None,.004);box((-.85,3.94,1.55),(.47,.01,.35),mat('pic',(.35,.45,.55),.6,c2=(.2,.3,.25),cs=4),None,0)
    cyl((-.02,3.75,.16),.10,.30,mat('pot',(.55,.30,.20),.7),None,.01,r2=.08);ball((-.02,3.75,.50),(.20,.20,.24),mat('lv',(.08,.22,.08),.8),None,sub=3,rough=.4)
    k=.45 if alt else 1;light('POINT',(-1.55,3.55,1.62),26*k,(1,.70,.38),.10);light('AREA',(.72,3.75,1.5),12,(.35,.52,1),1.0,(.1,1.2,.2));light('AREA',(0,.6,2.6),18*k,(.80,.80,.95),1.5,(0,2.8,.6))
    light('POINT',(CX,CY,.66),1.2,(1,.6,.25),.02);light('POINT',(HX,HY-.35,.32),5 if alt else 2.5,(1,.35,.08),.10)
    if alt:light('POINT',(1.12,3.66,.42),10,(1,.30,.06),.12);light('AREA',(0,-.6,2.3),4,(1,.45,.25),1,(0,2,.6))
    cam((.02,-.72,1.62),(.05,2.9,.92),17.5)
def shore():
    'standing on a beach: the sea ahead and right, a green hill with a path and a sign on the left, a lifeguard tower, a driftwood log. alt = the sea has drained far out (tsunami sign)'
    DMAX[0]=80;alt=MODE=='alt';world((.45,.64,.88),.9 if not alt else .6)
    SA=mat('sa2',(.78,.64,.44),.95,c2=(.70,.56,.38),cs=.6,bump=.2,sc_=40);WS=mat('ws2',(.42,.34,.24),.35,c2=(.36,.29,.21),cs=.8,bump=.1,sc_=30);GS=mat('gs2',(.20,.36,.12),.9,c2=(.28,.42,.16),cs=.9,bump=.5,sc_=25)
    SE=mat('se2',(.03,.24,.30),.06,c2=(.02,.17,.24),cs=.35,bump=.25,sc_=6);FO=mat('fo2',(.93,.96,.97),.7);WT=mat('wt2',(.90,.88,.84),.6);RD=mat('rd2',(.82,.12,.06),.6)
    hl=lambda x,y:max(0,-x-2.6-.05*y)
    hs=lambda x,y:.02*noise.noise(Vector((x*.6,y*.6,1)))+min(9,.9*hl(x,y)**1.2)+.12*noise.noise(Vector((x*.3,y*.3,5)))*min(1,hl(x,y))
    ex=lambda y:(7.0 if alt else 1.6)-.20*y   # the water's edge: land left of it, sea right of it
    # dry sand (ends at the hill foot) and the grassy hill
    DL=5.4 if alt else 1.2;v=[];nx,ny=30,80
    for j in range(ny+1):
        y=-3+93*(j/ny)**1.3
        for i in range(nx+1):x=-3.5+(ex(y)-DL+.02+3.5)*i/nx;v.append((x,y,hs(x,y)))
    mesh(v,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)],SA,smooth=True)
    v=[];nx,ny=40,60
    for i in range(nx+1):
        for j in range(ny+1):x=-30+26.4*i/nx;y=-3+93*(j/ny)**1.3;v.append((x,y,hs(x,y)))
    mesh(v,[(i*(ny+1)+j,(i+1)*(ny+1)+j,(i+1)*(ny+1)+j+1,i*(ny+1)+j+1) for i in range(nx) for j in range(ny)],GS,'hill',smooth=True)
    # a light path up the hill and a post with a sign
    PT=mat('pt2',(.70,.60,.44),.95);v=[]
    for i in range(31):
        q=i/30;y=4.5+q*10;x=-3.0-q*6
        for d in(-.45,.45):v.append((x+d*.3,y+d,hs(x+d*.3,y+d)+.03))
    mesh(v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(30)],PT,'hill',smooth=True)
    sx_,sy_=-2.3,6.2;z=hs(sx_,sy_);WDp=mat('wdp',(.35,.22,.12),.8);tube([(sx_,sy_,z-.2),(sx_,sy_,z+2.2)],.06,WDp,'hill')
    box((sx_+.05,sy_-.07,z+1.95),(1.5,.05,.5),mat('sg2',(.08,.32,.62),.5),'hill',.02,(0,0,-.25));TX=mat('tx2',(.97,.97,.95),.5)
    text('HIGH GROUND',(sx_+.05-.015,sy_-.125,z+1.95),.18,TX,(math.pi/2,0,-.25),'hill')
    # wet sand next to the water, foam line, the sea
    v=[];n=80;D=(0,1.5,3,4.5,5.4) if alt else (0,.6,1.2)
    for i in range(n+1):
        y=-3+93*(i/n)**1.3;x0=ex(y)
        for d in D:x=x0-D[-1]+d;v.append((x,y,hs(x,y)+.012))
    k=len(D);mesh(v,[(i*k+j,i*k+j+1,(i+1)*k+j+1,(i+1)*k+j) for i in range(n) for j in range(k-1)],WS,'shore',smooth=True)
    if alt:
        for i in range(24):y=R.uniform(1,22);x=ex(y)-R.uniform(.5,5);ball((x,y,.01),(R.uniform(.2,.7),R.uniform(.3,1.0),.01),mat('pd%d'%(i%3),(.30,.42,.46),.05),'shore',sub=3,rough=.3)
        for i in range(30):y=R.uniform(1,22);x=ex(y)-R.uniform(.3,5);ball((x,y,.03),(R.uniform(.06,.22),R.uniform(.06,.2),R.uniform(.04,.1)),mat('rkk',(.22,.20,.18),.85),'shore',sub=2,rough=.4)
    tube([(ex(y)+.04*math.sin(y*2.1),y,.05) for y in [-3+93*(i/160)**1.3 for i in range(161)]],.06,FO,'shore')
    wv=lambda x,y:.05*math.sin(x*1.3+y*.2)+.03*noise.noise(Vector((x*.8,y*.8,2)))
    v=[];nx,ny=80,90
    for j in range(ny+1):
        y=-3+93*(j/ny)**1.3
        for i in range(nx+1):x=ex(y)+120*(i/nx)**1.5;v.append((x,y,wv(x,y)-.02))
    mesh(v,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)],SE,smooth=True)
    for r_ in((2.2,4.8,8.5,14) if not alt else (3,8)):
        v=[]
        for i in range(61):y=-3+70*(i/60)**1.3;x=ex(y)+r_+.5*math.sin(y*.5+r_);v+=[(x,y,.06),(x+.35+.03*r_,y,.08)]
        mesh(v,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(60)],FO,None,.03,smooth=True)
    # rocks in the water on the right, where the waves break
    RK=mat('rk2',(.20,.19,.18),.85,bump=.8,sc_=2,c2=(.12,.11,.11),cs=.7)
    for i in range(12):q=i/11;y=9+q*6+R.uniform(-.6,.6);x=ex(y) if alt else 1.6-.20*y;x+=2.6+R.uniform(-.4,1.4)+q*1.5;s_=R.uniform(.45,.9)*(1+q*.4);ball((x,y,.1*s_),(s_,s_*.8,s_*R.uniform(.6,1)),RK,'rocks',sub=4,rough=.5,rs=1.6)
    for i in range(8 if not alt else 0):y=9+i*.8;x=1.6-.20*y+2.2;ball((x,y,.2),(.3,R.uniform(.5,1),R.uniform(.15,.4)),FO,None,sub=3,rough=.5)
    # driftwood log lying on the sand near the water
    LG=mat('lg2',(.55,.46,.36),.9,bump=.7,sc_=14,c2=(.45,.37,.28),cs=3);lx,ly=-.2,4.6
    tube([(lx+.55,ly-1.3,.24),(lx,ly,.30),(lx-.6,ly+1.5,.22)],.25,LG,'log',r2=.17);tube([(lx+.1,ly+.3,.35),(lx+.5,ly+.6,.62)],.07,LG,'log',r2=.04)
    # lifeguard tower, further along the beach
    x,y=-1.5,11.0;z=hs(x,y)
    for a in(-1,1):
        for b in(-1,1):tube([(x+a*.75,y+b*.65,z-.2),(x+a*.55,y+b*.5,z+2.0)],.07,WT,'tower')
    box((x,y,z+2.05),(1.5,1.3,.12),WT,'tower',.02);box((x,y,z+2.6),(1.4,1.2,1.0),WT,'tower',.03);box((x,y-.62,z+2.7),(.9,.02,.45),mat('tw2',(.10,.14,.18),.2),'tower',.01);box((x,y,z+3.2),(1.8,1.6,.16),RD,'tower',.03)
    tube([(x+.5,y-.9,z+2.05),(x+.5,y-2.0,z+.02)],.05,WT,'tower');[box((x+.5,y-.9-1.1*q,z+2.05-2.03*q),(.5,.08,.04),WT,'tower',.01) for q in(.25,.5,.75)]
    C=[(.85,.15,.08),(.95,.78,.12),(.12,.38,.78)]
    for i in range(5):uy=R.uniform(22,36);ux=R.uniform(-4.5,-1)+(1.6-.2*uy)-1.6;cyl((ux,uy,1.0),.04,2.0,WT);lathe([(0,2.4),(1.1,1.9),(1.08,1.86),(0,2.35)],(ux,uy,0),mat('u2%d'%i,C[i%3],.7),n=10)
    PL=mat('pl2',(.10,.24,.08),.9)
    for i in range(30):x=R.uniform(-30,-8);y=R.uniform(15,70);ball((x,y,hs(x,y)+.8),(R.uniform(1,2.4),R.uniform(1,2),R.uniform(1.2,2.5)),PL,'hill',sub=3,rough=.4)
    k=1 if not alt else .6;light('SUN',(-10,-12,14),3.4*k,(1,.92,.78),.02,(0,8,0));light('AREA',(0,-3,6),80*k,(.7,.82,1),6,(0,5,0))
    cam((-.3,-1.6,1.75),(.15,10,.9),21)
TAGS=['pan','lid','tap','jug','jar','knob','towel','switch','window','tree','car','ground','house','trail','front','cabin','door','bed','desk','phone','closet','lamp','doors','panel','hatch','rail','stream','path','pack','log','beach','side','board','alarm','eyes','rocks','pool','ring','ladder','chair','sign','swimmer','heater','curtain','sofa','strip','candle','shore','hill','tower']
PAL=[(r,g,b) for r in(0,.5,1) for g in(0,.5,1) for b in(0,.5,1)][1:]+[(.25,.75,.25),(.75,.25,.75),(.25,.25,.75),(.75,.75,.25),(.25,.75,.75),(.75,.25,.25),(.25,.25,.25),(.3,.95,.1),(.95,.1,.3),(.1,.3,.95),(.8,.3,.95),(.3,.8,.95),(.95,.8,.3),(.75,1,1),(1,.75,1),(1,1,.75),(.25,.5,0),(.5,.25,1),(1,.5,.25),(.25,1,.5),(.5,0,.25),(0,.25,.5),(0,.75,0),(0,.62,.75)]
def emis(c):
    m=bpy.data.materials.new('x');m.use_nodes=True;t=m.node_tree;t.nodes.clear();e=t.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*c,1);u=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e.outputs[0],u.inputs[0]);return m
if __name__=='__main__':
    globals()[SET]()
    if FLAT:
        if MODE=='depth':
            D=bpy.data.materials.new('d');D.use_nodes=True;t=D.node_tree;t.nodes.clear();c=t.nodes.new('ShaderNodeCameraData');q=t.nodes.new('ShaderNodeMath');q.operation='DIVIDE';q.inputs[1].default_value=DMAX[0];t.links.new(c.outputs['View Distance'],q.inputs[0]);e=t.nodes.new('ShaderNodeEmission');t.links.new(q.outputs[0],e.inputs[0]);u=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e.outputs[0],u.inputs[0])
        MM={k:emis(PAL[i]) for i,k in enumerate(TAGS)};MM[None]=emis((0,0,0))
        for o in bpy.data.objects:
            if o.type in('MESH','CURVE','FONT'):o.data.materials.clear();o.data.materials.append(D if MODE=='depth' else MM[ID.get(o.name)])
    sc.render.filepath=OUT;bpy.ops.render.render(write_still=True)
