# first person in a car at night: python car.py MODE SAMPLES WIDTH OUT ; MODE = night | red | teal | mask
import bpy,math,sys
from mathutils import Vector
MODE,N,RX,OUT=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=N;sc.cycles.use_denoising=MODE!='mask';sc.cycles.max_bounces=5;sc.render.resolution_x=RX;sc.render.resolution_y=RX*16//9;sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
sc.view_settings.view_transform='AgX' if MODE!='mask' else 'Raw';
W=bpy.data.worlds.new('w');sc.world=W;W.use_nodes=True;bg=W.node_tree.nodes['Background'];bg.inputs[0].default_value={'night':(.05,.08,.16,1),'red':(.05,.05,.09,1),'teal':(.02,.13,.15,1),'mask':(0,0,0,1)}[MODE];bg.inputs[1].default_value=.55 if MODE!='mask' else 0
def mat(n,c,ro=.5,me=0,em=0,ec=None,bump=0,sc_=300):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=ro;b.inputs['Metallic'].default_value=me
    if em:b.inputs['Emission Color'].default_value=(*(ec or c),1);b.inputs['Emission Strength'].default_value=em
    if bump:
        t=m.node_tree;x=t.nodes.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=sc_;y=t.nodes.new('ShaderNodeBump');y.inputs['Strength'].default_value=bump;t.links.new(x.outputs[0],y.inputs['Height']);t.links.new(y.outputs[0],b.inputs['Normal'])
    return m
ID={}
def add(o,m,tag=None,bev=0,smooth=True):
    o.data.materials.append(m)
    if bev:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=4;b.limit_method='ANGLE'
    if smooth and hasattr(o.data,'polygons'):
        for p in o.data.polygons:p.use_smooth=True
    ID[o.name]=tag;return o
def box(p,s,m,tag=None,bev=.02,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p,rotation=rot);o=bpy.context.object;o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return add(o,m,tag,bev,bev>0)
def poly(v,f,m,tag=None,th=0,bev=0):
    me=bpy.data.meshes.new('p');me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new('p',me);bpy.context.collection.objects.link(o)
    if th:s=o.modifiers.new('s','SOLIDIFY');s.thickness=th;s.offset=0
    return add(o,m,tag,bev,False)
def tube(pts,r,m,tag=None,cyc=False):
    c=bpy.data.curves.new('t','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=5;s=c.splines.new('POLY');s.points.add(len(pts)-1);s.use_cyclic_u=cyc
    for q,a in zip(s.points,pts):q.co=(*a,1)
    o=bpy.data.objects.new('t',c);bpy.context.collection.objects.link(o);c.materials.append(m);ID[o.name]=tag;return o
def light(k,p,e,c,sz=.3,to=None):
    l=bpy.data.lights.new('l',k);l.energy=e;l.color=c
    if k=='AREA':l.size=sz
    else:l.shadow_soft_size=sz
    o=bpy.data.objects.new('l',l);bpy.context.collection.objects.link(o);o.location=p
    if to:o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler()
# metres; x right, y forward, z up; driver sits left at x=-.38, eye z=1.18
DK=mat('dk',(.018,.019,.022),.55,bump=.25);LE=mat('le',(.035,.026,.022),.45,bump=.35,sc_=220);SOFT=mat('so',(.028,.030,.036),.6,bump=.2);CH=mat('ch',(.62,.62,.65),.18,1);PL=mat('pl',(.02,.02,.022),.25);FAB=mat('fb',(.10,.10,.115),.9,bump=.2,sc_=600)
# dashboard: a curved shelf
v=[];f=[];prof=[(1.02,.30),(.86,.32),(.80,.62),(.83,.80),(.90,.88),(1.05,.92),(1.45,.93)]
for i in range(25):
    x=-.95+1.9*i/24;c=.05*math.cos((x+.38)*5)*(abs(x+.38)<.32)
    for y,z in prof:v.append((x,y-.03*math.cos(x*1.2),z+max(0,c)))
n=len(prof)
for i in range(24):
    for j in range(n-1):f.append((i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1))
o=poly(v,f,SOFT)
for p in o.data.polygons:p.use_smooth=True
sb=o.modifiers.new('s','SUBSURF');sb.levels=sb.render_levels=2
# instrument cluster and glow
box((-.38,.86,.89),(.42,.05,.15),PL,bev=.05,rot=(-.35,0,0))
GL=mat('gl',(.4,.8,1),.5,em=3,ec=(.35,.75,1));RD=mat('rd',(1,.1,.05),.5,em=7,ec=(1,.12,.05));AM=mat('am',(1,.5,.1),.5,em=5,ec=(1,.45,.08))
for cx in(-.48,-.28):
    tube([(cx+.062*math.cos(a),.828-.020*math.sin(a),.892+.056*math.sin(a)) for a in [math.radians(-40+260*i/30) for i in range(31)]],.0028,GL);tube([(cx,.822,.892),(cx-.045,.818,.878)],.002,RD)
for i,mm in enumerate((AM,RD,AM)):box((-.405+i*.025,.822,.858),(.014,.004,.012),mm,bev=.003,rot=(-.35,0,0))
# steering wheel
R_=.185;ti=math.radians(66);cw=Vector((-.38,.62,.80));U=Vector((1,0,0));Vv=Vector((0,math.cos(ti),math.sin(ti)))
tube([tuple(cw+U*R_*math.cos(a)+Vv*R_*math.sin(a)) for a in [2*math.pi*i/72 for i in range(72)]],.0165,LE,cyc=True)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.075,location=cw+Vector((0,.02,-.01)),scale=(1.15,.45,.9));add(bpy.context.object,DK)
for a in(0,math.pi,-math.pi/2):tube([tuple(cw+Vector((0,.012,0))+(U*math.cos(a)+Vv*math.sin(a))*r) for r in(.05,.12,.18)],.014,DK)
tube([tuple(cw+Vector((0,-.018,0))+(U*math.cos(a)+Vv*math.sin(a))*.026) for a in [2*math.pi*i/40 for i in range(40)]],.0025,CH,cyc=True)
# air vents, screen
for cx in(.05,.23):
    box((cx,.80,.74),(.15,.03,.075),PL,bev=.012)
    for k in range(4):box((cx,.785,.716+k*.016),(.13,.012,.004),DK,bev=.001,rot=(.4,0,0))
box((.14,.80,.60),(.30,.02,.13),PL,bev=.012);box((.14,.788,.60),(.27,.004,.105),mat('sc',(.02,.05,.08),.1,em=.35,ec=(.10,.28,.42)),bev=.004)
# phone in a holder on the dash
tube([(-.05,.90,.90),(-.055,.84,.95),(-.06,.80,.985)],.012,DK);PH=box((-.065,.735,1.02),(.092,.010,.180),mat('ph',(.01,.01,.012),.12),'phone',.010,(-.10,0,-.06));SCR=box((-.0655,.7285,1.0205),(.083,.002,.167),mat('ps',(.05,.3,.12),.2,em=1.6,ec=(.55,.75,.95)),'screen',.008,(-.10,0,-.06))
# windscreen frame, pillars, roof
GF=mat('gf',(.012,.012,.014),.5)
tube([(-.80,1.42,.93),(-.70,.98,1.36),(-.60,.62,1.50)],.052,FAB);tube([(.80,1.42,.93),(.70,.98,1.36),(.60,.62,1.50)],.052,FAB);tube([(-.66,.86,1.415),(0,.90,1.435),(.66,.86,1.415)],.035,FAB)
box((0,.0,1.52),(1.5,1.75,.05),FAB,bev=.02);box((.02,.80,1.345),(.24,.03,.066),PL,bev=.02,rot=(.15,0,-.10));box((.02,.782,1.343),(.215,.004,.05),mat('mi',(.03,.04,.06),.05,1),bev=.01,rot=(.15,0,-.10));tube([(.02,.81,1.37),(.02,.86,1.42)],.008,PL);box((-.38,.74,1.462),(.40,.13,.018),FAB,bev=.012,rot=(-.12,0,0))
# driver's door (left): panel, window opening, handle, switch, arm rest
X=-.80;DP=mat('dp',(.040,.036,.036),.6,bump=.3)
def door(pts,x,m,th=.05,tag=None,bev=.012):return poly([(x,y,z) for y,z in pts],[tuple(range(len(pts)))],m,tag,th,bev)
door([(-.55,.28),(1.05,.28),(1.12,.90),(-.55,.98)],X,DP);tube([(X+.03,-.55,.985),(X+.03,1.13,.915)],.026,DK)
tube([(X+.01,1.12,.93),(X+.07,.86,1.33),(X+.13,.60,1.455),(X+.13,-.5,1.47)],.030,GF);tube([(X+.03,-.02,.97),(X+.12,-.05,1.47)],.040,FAB)
box((X+.07,.34,.755),(.10,.62,.055),LE,bev=.025);box((X+.085,.46,.79),(.062,.17,.016),PL,bev=.008)
SW=box((X+.085,.485,.806),(.036,.060,.020),mat('sw',(.10,.10,.11),.35),'window',.006);box((X+.085,.415,.802),(.028,.040,.014),mat('sw2',(.09,.09,.10),.35),'window2',.006)
box((X+.035,.52,.875),(.022,.17,.075),PL,bev=.02);tube([(X+.058,.455,.872),(X+.082,.50,.880),(X+.086,.58,.880)],.0125,CH,'door');tube([(X+.03,.15,.55),(X+.03,.85,.52)],.012,DK)
box((0,.35,.16),(1.7,2.0,.03),mat('fl',(.012,.012,.014),.9),None,0)
# seat belt over the chest
poly([(-.62,-.02,1.12),(-.575,.0,1.13),(-.16,.30,.60),(-.21,.30,.57)],[(0,1,2,3)],mat('bl',(.02,.02,.024),.7,bump=.5,sc_=900),'belt',.004)
import os
if os.environ.get('NOBELT'):bpy.data.objects.remove([o for o in bpy.data.objects if ID.get(o.name)=='belt'][0])
# mirror outside
box((-1.02,.93,.98),(.17,.07,.12),PL,'out',bev=.035);box((-1.0,.892,.98),(.145,.004,.095),mat('m2',(.02,.03,.05),.05,1),'out',.02)
# glass is a separate mask: side window and windscreen
if MODE=='mask':
    poly([(X+.02,1.10,.93),(X+.075,.86,1.315),(X+.13,.60,1.44),(X+.13,-.5,1.46),(X+.03,-.55,.98)],[(0,1,2,3,4)],DK,'side')
    COL={'side':(0,0,1),'door':(1,0,0),'window':(0,1,0),'window2':(0,1,0),'phone':(1,1,0),'screen':(1,1,0),'belt':(1,0,1)}
    for o in list(bpy.data.objects):
        if o.type not in('MESH','CURVE'):continue
        c=COL.get(ID.get(o.name),(0,0,0));m=bpy.data.materials.new('x');m.use_nodes=True;t=m.node_tree;t.nodes.clear();e=t.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*c,1);u=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e.outputs[0],u.inputs[0]);o.data.materials.clear();o.data.materials.append(m)
else:
    a={'night':1,'red':.45,'teal':.35}[MODE]
    light('AREA',(-.3,3.2,2.6),130*a,(.55,.70,1),1.5,(-.3,.6,.8));light('AREA',(-2.6,.8,2.0),75*a,(.5,.66,1),1.2,(-.4,.5,.8));light('POINT',(.0,.25,1.44),5.5*a,(1,.80,.56),.05);light('POINT',(-.38,.80,.84),.55,(.4,.75,1),.05);light('POINT',(.10,.70,1.0),.35,(.7,.85,1),.04)
    if MODE=='red':light('AREA',(.1,.1,1.40),26,(1,.07,.04),.3,(-.3,.7,.8))
    if MODE=='teal':light('AREA',(-2.4,.9,1.3),260,(.10,.85,.85),1.5,(-.3,.5,.8));light('AREA',(-.2,3,2.2),260,(.08,.7,.85),2,(-.3,.6,.8))
c=bpy.data.cameras.new('c');c.sensor_fit='VERTICAL';c.sensor_height=36;c.lens=14.5;o=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(o);o.location=(-.20,-.16,1.20);o.rotation_euler=(Vector((-.42,1.0,.98))-o.location).to_track_quat('-Z','Y').to_euler();sc.camera=o
if MODE=='mask':sc.cycles.samples=16
sc.render.filepath=OUT;bpy.ops.render.render(write_still=True)
