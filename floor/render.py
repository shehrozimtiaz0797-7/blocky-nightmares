"""python render.py A-B OUT SAMPLES WIDTH : pictures A..B of sim.json"""
import bpy,json,math,sys
from mathutils import Vector
A,B=map(int,sys.argv[1].split('-'));OUT=sys.argv[2];W=int(sys.argv[4]);D=json.load(open('sim.json'));F=D['F'];SP=1.9;N=6;FPS=24;S=math.sin
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;r=sc.render;r.engine='CYCLES';cy=sc.cycles;cy.samples=int(sys.argv[3]);cy.use_denoising=True;cy.max_bounces=4;cy.diffuse_bounces=2;cy.glossy_bounces=2;cy.transmission_bounces=0;cy.volume_bounces=0;cy.caustics_reflective=False;r.use_persistent_data=True;r.resolution_x=W;r.resolution_y=W*16//9;r.use_motion_blur=False;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.35
wd=bpy.data.worlds.new('w');sc.world=wd;wd.use_nodes=True;t=wd.node_tree;bg=t.nodes['Background'];tc=t.nodes.new('ShaderNodeTexCoord');sx=t.nodes.new('ShaderNodeSeparateXYZ');rp=t.nodes.new('ShaderNodeValToRGB');mr=t.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=-1;mr.inputs[2].default_value=.35;t.links.new(tc.outputs['Generated'],sx.inputs[0]);t.links.new(sx.outputs[2],mr.inputs[0]);t.links.new(mr.outputs[0],rp.inputs[0]);t.links.new(rp.outputs[0],bg.inputs[0]);e=rp.color_ramp.elements;e[0].color=(.22,.012,.07,1);e[1].color=(.02,.07,.28,1);m=e.new(.45);m.color=(.018,.012,.07,1);bg.inputs[1].default_value=.9
def M(c,ro=.4,coat=.5,em=0):
    m=bpy.data.materials.new('m');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(*c,1);b['Roughness'].default_value=ro;b['Coat Weight'].default_value=coat;b['Coat Roughness'].default_value=.12
    if em:b['Emission Color'].default_value=(*c,1);b['Emission Strength'].default_value=em
    return m
COL=[(.02,.17,.95),(.03,.62,.10),(1,.60,.01),(.34,.05,.80),(1,.20,.01),(1,.10,.42)]
def sph(p,s,seg=32):bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,radius=1,location=p);o=bpy.context.object;o.scale=(s,)*3 if not hasattr(s,'__len__') else s;return o
def cone(z,r1,r2,h):bpy.ops.mesh.primitive_cone_add(vertices=40,radius1=r1,radius2=r2,depth=h,location=(0,0,z));return bpy.context.object
def join(L,name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in L:o.select_set(True)
    bpy.context.view_layer.objects.active=L[0];bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);bpy.ops.object.join();o=bpy.context.object;bpy.ops.object.shade_smooth();o.name=name;me=o.data;bpy.data.objects.remove(o);return me
body=join([sph((0,0,.43),(.235,.20,.20)),cone(.66,.232,.165,.48),sph((0,0,.90),(.166,.15,.10)),sph((0,0,1.20),.215)],'body')
eye=join([sph((q*.078,-.185,1.235),(.036,.028,.055),16) for q in(-1,1)],'eye')
def limb(l,r):return join([sph((0,0,0),r,20),sph((0,0,-l),r*1.05,20),cone(-l/2,r,r*.92,l)],'limb')
leg=limb(.33,.088);arm=limb(.37,.066)
bk=M((.01,.01,.015),.15);mats=[M(c,.30,.7) for c in COL]
def ob(me,par=None,mt=None):
    o=bpy.data.objects.new('o',me);bpy.context.collection.objects.link(o);o.parent=par
    if mt:
        if not me.materials:me.materials.append(None)
        o.material_slots[0].link='OBJECT';o.material_slots[0].material=mt
    return o
PP=[]
for c in D['cols']:
    e=bpy.data.objects.new('e',None);bpy.context.collection.objects.link(e);e.rotation_mode='XYZ';m=mats[c];ob(body,e,m);ob(eye,e,bk);L=[]
    for q in(-1,1):a=ob(leg,e,m);a.location=(q*.11,0,.42);L.append(a)
    for q in(-1,1):a=ob(arm,e,m);a.location=(q*.20,0,.88);L.append(a)
    PP.append((e,L))
bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.scale=(1.78,1.78,.40);bpy.ops.object.transform_apply(scale=True);b=o.modifiers.new('b','BEVEL');b.width=.07;b.segments=4;bpy.ops.object.convert(target='MESH');bpy.ops.object.shade_smooth();tm=o.data;bpy.data.objects.remove(o)
T0=[M((.72,.78,.86),.28,.8),M((.30,.40,.58),.28,.8)];RED=M((.95,.02,.015),.3,.6,.9);RD2=M((1,.13,.05),.3,.6,2.4);TT=[]
for i,j,_,_ in F[0]['t']:TT.append((ob(tm,None,T0[(i+j)%2]),i,j))
def light(k,p,e,c,s,to=(0,0,0)):
    l=bpy.data.lights.new('l',k);l.energy=e;l.color=c
    if k=='AREA':l.size=s
    elif k=='SUN':l.angle=s
    else:l.shadow_soft_size=s
    o=bpy.data.objects.new('l',l);bpy.context.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler();return o
light('SUN',(-5,-6,12),3.2,(1,.95,.86),.10);light('AREA',(9,8,9),1500,(.45,.6,1),6);light('AREA',(-9,5,6),900,(1,.45,.65),5);light('POINT',(0,0,-5),2600,(1,.10,.30),2)
c=bpy.data.cameras.new('c');c.sensor_fit='VERTICAL';c.sensor_height=36;c.lens=36;co=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(co);sc.camera=co
# camera: follows the middle of the remaining people, softly, and comes nearer
cam=[];X=[0,0,0.];
for f in F:
    L=[p for p in f['p'] if p[6]<0];x=sum(p[0] for p in L)/len(L);y=sum(p[1] for p in L)/len(L);ex=max([max(abs(p[0]-x)*1.75,abs(p[1]-y)) for p in L]+[.6]);tx=(x*.8,y*.8,max(3.9,min(13.4,3.5+ex*1.28)));X=[a+(b-a)*(.045 if cam else 1) for a,b in zip(X,tx)];cam.append(X)
ez=lambda u:max(0,min(1,u))**2*(3-2*max(0,min(1,u)))
for fi in range(A,B+1):
    f=F[fi];t=fi/FPS
    for (e,L),p,sp in zip(PP,f['p'],D['spin']):
        x,y,z,a,ph,s,fl=p;e.hide_render=z<-16
        for ch in e.children:ch.hide_render=z<-16
        idle=.035*abs(S(t*5+ph*3)) if fl<0 and s<.15 else 0;e.scale=(1.16,)*3;e.location=(x,y,z+.03+abs(S(ph))*.07*s+idle);k=min(1,max(0,fl)*1.3);e.rotation_euler=(sp[0]*max(0,fl)+(-.18*s if fl<0 else 0),sp[1]*max(0,fl)*.7,a);sw=S(ph)*.95*s
        fl_=S(t*26+ph)*.5*k;L[0].rotation_euler=(sw+fl_,-.25*k,0);L[1].rotation_euler=(-sw-fl_,.25*k,0);L[2].rotation_euler=(-sw*1.1+fl_,.22+2.3*k+(.25*s),0);L[3].rotation_euler=(sw*1.1-fl_,-.22-2.3*k-(.25*s),0)
        if fi>len(F)-80 and fl<0:h=ez((fi-len(F)+80)/8);e.location.z+=abs(S(t*9))*.34*h;L[2].rotation_euler=(0,.22+2.5*h+.2*S(t*18),0);L[3].rotation_euler=(0,-.22-2.5*h-.2*S(t*18),0);e.rotation_euler[2]=a+(round(a/6.2832)*6.2832+.2-a)*h
    for n,((o,i,j),q) in enumerate(zip(TT,f['t'])):
        st,dt=q[2],q[3];o.hide_render=False;x,y=(i-(N-1)/2)*SP,(j-(N-1)/2)*SP;o.rotation_euler=(0,0,0);z=-.20
        if st==1:x+=.03*S(t*70+n);y+=.03*S(t*83+n);z-=.05*min(1,dt*8);o.material_slots[0].material=RD2 if int(dt*7)%2 else RED
        elif st==2:z-=6.5*dt*dt;o.rotation_euler=(D['rot'][n][0]*dt,D['rot'][n][1]*dt,0);o.material_slots[0].material=RED;o.hide_render=z<-17
        else:o.material_slots[0].material=T0[(i+j)%2]
        o.location=(x,y,z)
    x,y,d=cam[fi];d*=1+.06*(1-ez(t/1.6));an=.20+.035*S(t*.35);el=.83
    co.location=(x+d*1.25*math.sin(an)*math.cos(el)*1.35,y-d*1.25*math.cos(an)*math.cos(el)*1.35,d*1.25*S(el)*1.2+.4);co.rotation_euler=(Vector((x,y,-.15-d*.035))-co.location).to_track_quat('-Z','Y').to_euler()
    r.filepath=f'{OUT}/f{fi:05d}.png';bpy.ops.render.render(write_still=True)
