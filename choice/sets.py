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
TAGS=['pan','lid','tap','jug','jar','knob','towel','switch','window','tree','car','ground','house','trail','front','cabin','door','bed','desk','phone','closet','lamp','doors','panel','hatch','rail','stream','path','pack','log','beach','side','board']
PAL=[(r,g,b) for r in(0,.5,1) for g in(0,.5,1) for b in(0,.5,1)][1:]+[(.25,.75,.25),(.75,.25,.75),(.25,.25,.75),(.75,.75,.25),(.25,.75,.75),(.75,.25,.25),(.25,.25,.25)]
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
