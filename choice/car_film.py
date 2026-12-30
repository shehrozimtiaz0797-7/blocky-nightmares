"""Would You Survive? new style sample: you sit in the sinking car. Three things to choose from, a real safety rule as the answer."""
import json,math,os,subprocess,sys
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
W,H,FPS=1080,1920,30;V='sv/';PB=next(p for p in('/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf',os.path.expanduser('~/.fonts/Poppins-Bold.ttf')) if os.path.exists(p));PM=PB.replace('Bold','Medium')
w0=json.load(open(V+'words.json'));SP=1.2
for x in w0:
    for q in x['words']:q[1]/=SP;q[2]/=SP
end=[x['words'][-1][1]+x['words'][-1][2] for x in w0]
gap=[.12,.12,.12,.15,2.35,.30,.50,.20,0];S=[];t=.15
for i in range(9):S.append(t);t+=end[i]+gap[i]
TEND=round(S[8]+end[8]+1.0,2)
def load(p):
    i=cv2.imread(p,cv2.IMREAD_UNCHANGED).astype(np.float32)/255;return i[...,:3][...,::-1].copy(),i[...,3:].copy()
I={k:load(k+'.png') for k in('night','red','teal','nobelt')};A=I['night'][1];AN=I['nobelt'][1];mk=cv2.imread('mask.png')[...,::-1].astype(np.float32)/255
b=lambda c:np.all(np.abs(mk-np.array(c))<.35,2).astype(np.float32)
MD,MW,MP,SIDE=b((1,0,0)),b((0,1,0)),b((1,1,0)),b((0,0,1));cen=lambda m:(np.where(m>0)[1].mean(),np.where(m>0)[0].mean())
CD,CWI,CP=cen(MD),cen(MW),cen(MP);print('centres',CD,CWI,CP)
q=cv2.minAreaRect(np.argwhere(MP>0)[:,::-1].astype(np.float32));qb=cv2.boxPoints(q);qb=qb[np.argsort(qb[:,1])];TL,TR=sorted(qb[:2].tolist());BL,BR=sorted(qb[2:].tolist());QUAD=np.float32([TL,TR,BR,BL])
sm=lambda x:max(0,min(1,x))**2*(3-2*max(0,min(1,x)));ease=lambda x:1-(1-min(1,max(0,x)))**4
back=lambda x:1+2.4*(min(1,max(0,x))-1)**3+1.4*(min(1,max(0,x))-1)**2
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);rg=np.random.default_rng(4)
# ---- outside: night lake (above) and dark water (below)
HZ=800;sky=np.clip((yy/HZ),0,1)[...,None];SK=np.array([.012,.022,.060])*(1-sky)+np.array([.055,.095,.170])*sky
MO=(120,610);d=np.hypot(xx-MO[0],yy-MO[1]);SK=SK+np.exp(-(d/170)**2)[...,None]*np.array([.20,.24,.30])+(d<34)[...,None]*np.array([.75,.78,.76])
for _ in range(120):x,y=int(rg.uniform(0,W)),int(rg.uniform(330,HZ-60));cv2.circle(SK,(x,y),1,(.4,.45,.55),-1)
hl=HZ-26-14*np.sin(xx[0]*.006)-9*np.sin(xx[0]*.017+1);SK[yy>hl[None,:]]=(.010,.014,.026);LI=[(rg.uniform(380,W),HZ-rg.uniform(4,20),rg.choice([0,1,2])) for _ in range(34)];SK=SK.astype(np.float32)
LC=[(1.,.72,.35),(1.,.85,.6),(.7,.85,1.)]
for x,y,c in LI:cv2.circle(SK,(int(x),int(y)),3,LC[int(c)],-1,cv2.LINE_AA)
dep=np.clip((yy-HZ)/420,0.004,1);n1=cv2.GaussianBlur(np.tile(rg.standard_normal((512,512)).astype(np.float32),(3,3)),(0,0),5)[512:1024,512:1024].copy();n1/=n1.std()
def noise(u,v):return cv2.remap(n1,np.mod(u,512).astype(np.float32),np.mod(v,512).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
def above(t):
    o=SK.copy();w=noise(xx*.10/dep**.55*.6+t*22,40/dep*1.6+t*34)+.6*noise(xx*.2/dep**.5-t*30,90/dep+t*20);m=yy>=HZ
    sh=np.clip(w*.5+.35,0,2)[...,None];col=np.array([.010,.022,.045])+sh*np.array([.018,.034,.058]);gl=np.exp(-((xx-MO[0])/(40+130*dep))**2)*np.clip(w-.35,0,2);col=col+gl[...,None]*np.array([.42,.46,.46])
    for x,y,c in LI[::2]:g=np.exp(-((xx-x)/(5+16*dep))**2)*np.clip(w-.2,0,2)*np.exp(-dep*3.2);col=col+g[...,None]*np.array(LC[int(c)])*.32
    o[m]=col[m];return o.astype(np.float32)
BUB=[(rg.uniform(0,W),rg.uniform(0,H),rg.uniform(3,13),rg.uniform(140,420),rg.uniform(0,6)) for _ in range(70)]
def below(t,lv):
    dd=np.clip((yy-lv)/900,0,1)[...,None];c=np.array([.020,.190,.215])*(1-dd)**1.6+np.array([.002,.016,.030]);r=noise(xx*.16+t*9+yy*.03,np.full_like(xx,40.)+t*5);c=c*(1+.55*np.clip(r,-1,2)[...,None]*(1-dd));c=c.astype(np.float32)
    for x,y,s,v,p in BUB:
        Y=(y-v*t)%H;X=x+12*math.sin(t*3+p)
        if Y>lv+8:cv2.circle(c,(int(X),int(Y)),int(s),(.16,.42,.46),1+int(s>8),cv2.LINE_AA);cv2.circle(c,(int(X-s*.3),int(Y-s*.35)),max(1,int(s*.25)),(.5,.75,.78),-1,cv2.LINE_AA)
    return c
DR=[(rg.uniform(0,W),rg.uniform(350,1050),rg.uniform(2,6)) for _ in range(150)];DROP=np.zeros((H,W),np.float32)
for x,y,s in DR:cv2.circle(DROP,(int(x),int(y)),int(s),1.,-1,cv2.LINE_AA);cv2.line(DROP,(int(x),int(y)),(int(x+rg.uniform(-3,3)),int(y-rg.uniform(4,40))),.45,1,cv2.LINE_AA)
DROP=np.clip(DROP-cv2.GaussianBlur(DROP,(0,0),3)*.6,0,1)
# ---- story: water level at the glass, inside water, light mood
def lerp(t,P):
    for (a,x),(b_,y) in zip(P,P[1:]):
        if t<b_:return x+(y-x)*sm((t-a)/(b_-a))
    return P[-1][1]
def level(t):return lerp(t,[(0,1080),(S[1],1040),(S[4],1000),(S[5]-.1,985),(S[5]+1.0,840),(S[6]-.05,800),(S[7]-.45,560),(S[7]-.05,1030),(S[7]+end[7],985),(TEND,970)])
def inside(t):return lerp(t,[(0,2100),(S[1],1990),(S[4],1900),(S[5],1860),(S[6],1690),(S[7]-.45,1390),(S[7]-.05,1930),(TEND,1880)])
def glow(m,c,s=10):return cv2.GaussianBlur(cv2.dilate(m,np.ones((9,9))),(0,0),s)[...,None]*np.array(c,np.float32)
GL={k:(glow(m,c),np.clip(cv2.dilate(m,np.ones((7,7)))-m,0,1)[...,None]*np.array(c,np.float32)) for k,m,c in(('d',MD,(1,.25,.18)),('w',MW,(.25,1,.45)),('p',MP,(1,.25,.18)),('D',MD,(1,.86,.30)),('W',MW,(1,.86,.30)),('P',MP,(1,.86,.30)))}
topy=np.where(SIDE.any(0),SIDE.argmax(0),0)
def scene(t):
    lv=level(t);wob=lv+9*np.sin(xx*.011+t*2.6)+5*np.sin(xx*.027-t*3.4)+18*math.sin(t*1.3)*(xx/W-.5);out=above(t);un=below(t,lv);m=np.clip((yy-wob)/3,0,1)[...,None];out=out*(1-m)+un*m
    ln=np.exp(-((yy-wob)/5)**2)[...,None];out=out+ln*np.array([.20,.42,.46]);out+=np.exp(-((yy-wob-16)/14)**2)[...,None]*np.array([.03,.10,.11])
    gd=sm((t-(S[7]+1.05))/1.0);edge=330+gd*830          # the side glass runs down
    glass=(1-SIDE*(yy<edge))[...,None];out=out*(1-.10*glass)+glass*.010+(DROP*(1-m[...,0]))[...,None]*glass*np.array([.16,.19,.24])
    if 0<gd<1:out+=(np.exp(-((yy-edge)/3.5)**2)*SIDE)[...,None]*np.array([.45,.65,.62])
    bl=sm((t-S[7]-.45)/.18);rim=I['night'][0]*(1-bl)+I['nobelt'][0]*bl;a=A*(1-bl)+AN*bl
    danger=max(sm((t-S[5]+.05)/.3)*(1-sm((t-S[5]-end[5]-.1)/.3)),0);teal=sm((1000-lv)/330)
    al=.32*(.5+.5*math.sin(t*7))*(t<S[7]-.3)+.45*danger;rim=rim*(1-al)+I['red'][0]*al;rim=rim*(1-.65*teal)+I['teal'][0]*.65*teal
    fk=1-.45*(math.sin(t*41)>.93)*(t<S[7]-.3);out=rim*a*fk+out*(1-a)
    return out,lv
def zoom(t):
    """camera: (zoom, focus x, focus y, turn)"""
    z=lerp(t,[(0,1.10),(S[1],1.06),(S[4],1.05),(S[5]-.25,1.10),(S[5]+.35,1.62),(S[6]-.25,1.70),(S[6]+.30,1.60),(S[7]-.5,1.72),(S[7]-.1,1.08),(S[7]+1.0,1.16),(S[7]+end[7]-1.9,1.30),(S[7]+end[7],2.5),(TEND,2.62)])
    fx=lerp(t,[(0,540),(S[5]-.25,520),(S[5]+.35,215),(S[6]-.25,215),(S[6]+.30,790),(S[7]-.5,790),(S[7]-.1,540),(S[7]+1.0,430),(S[7]+end[7]-1.9,300),(S[7]+end[7],150)]);fy=lerp(t,[(0,960),(S[5]-.25,980),(S[5]+.35,1120),(S[6]-.25,1120),(S[6]+.30,960),(S[7]-.5,940),(S[7]-.1,980),(S[7]+end[7]-1.9,860),(S[7]+end[7],690)])
    r=lerp(t,[(0,0),(S[4],-2.2),(S[7]-.5,-6.5),(S[7]-.1,-1.5),(TEND,0)]);return z,fx,fy,r
def matrix(t):
    z,fx,fy,r=zoom(t);k=1.0 if t<S[7]-.3 else .4;sx=(4*math.sin(t*9.1)+3*math.sin(t*15.7))*k;sy=(4*math.sin(t*8.3+1)+3*math.sin(t*17.1))*k
    hit=max(0,1-t/.45);sx+=26*hit*math.sin(t*60);sy+=30*hit*math.cos(t*55);cx=min(max(fx,W/2/z+18),W-W/2/z-18);cy=min(max(fy,H/2/z+18),H-H/2/z-18);M=cv2.getRotationMatrix2D((cx,cy),r,z*(1+abs(r)*.006));M[0,2]+=W/2-cx+sx;M[1,2]+=H/2-cy+sy;return M
FT={}
def f(p,s):
    if (p,s) not in FT:FT[p,s]=ImageFont.truetype(p,s)
    return FT[p,s]
NEU=(255,226,80)
CARD=[('1','DOOR',NEU,CD),('2','WINDOW',NEU,CWI),('3','CALL 911',NEU,CP)];SHOWN=[S[1],S[2],S[3]]
def phone(t):
    p=np.zeros((400,220,3),np.uint8);im=Image.fromarray(p);d=ImageDraw.Draw(im);d.rectangle((0,0,220,400),fill=(16,20,30));
    if t<S[6]-.2 or t>S[7]-.3:d.text((110,80),'11:47',font=f(PB,58),fill=(235,240,250),anchor='mm');d.rounded_rectangle((30,300,190,360),30,fill=(210,50,45));d.text((110,331),'SOS',font=f(PB,34),fill=(255,255,255),anchor='mm')
    else:
        d.text((110,90),'911',font=f(PB,76),fill=(255,255,255),anchor='mm');d.text((110,165),'calling'+'.'*(int((t-S[6])*3)%4),font=f(PM,34),fill=(160,175,195),anchor='mm');d.ellipse((72,268,148,344),fill=(225,55,48));d.rectangle((92,300,128,312),fill=(255,255,255))
    return np.asarray(im).astype(np.float32)/255
def mark(d,x,y,s,ok,a):
    c=(60,225,115,a) if ok else (255,62,52,a);d.ellipse((x-s,y-s,x+s,y+s),fill=c);w=int(s*.22)
    if ok:d.line((x-s*.45,y+s*.02,x-s*.10,y+s*.38,x+s*.48,y-s*.34),fill=(255,255,255,a),width=w,joint='curve')
    else:d.line((x-s*.38,y-s*.38,x+s*.38,y+s*.38),fill=(255,255,255,a),width=w);d.line((x+s*.38,y-s*.38,x-s*.38,y+s*.38),fill=(255,255,255,a),width=w)
def head(d,l,y,c=(255,255,255),s=92,a=255):
    for i,x in enumerate(l):
        z=s
        while d.textlength(x,font=f(PB,z))>980:z-=2
        d.text((W/2,y+i*(s+8)),x,font=f(PB,z),fill=(*(c if i==len(l)-1 else (255,255,255)),a),anchor='mm',stroke_width=7,stroke_fill=(0,0,0,a))
def frame(t):
    im,lv=scene(t)
    # the things to choose from start to glow in the picture itself
    for i,k in enumerate('dwp'):
        on=ease((t-SHOWN[i])/.3)*(t<S[5]-.1);pu=.75+.25*math.sin(t*6+i)
        if i==0 and S[5]-.1<=t<S[6]-.1:on=1
        if i==2 and S[6]-.1<=t<S[7]-.4:on=1
        if i==1 and t>=S[7]:on=1-sm((t-S[7]-end[7]+1.6)/.4)
        if on>0:g=GL[k.upper() if t<S[5]-.1 else k];im+=g[0]*on*pu*.75+g[1]*on
    ps=phone(t);PM_=cv2.getPerspectiveTransform(np.float32([(0,0),(220,0),(220,400),(0,400)]),QUAD);pw=cv2.warpPerspective(ps,PM_,(W,H));pm=cv2.warpPerspective(np.ones((400,220),np.float32),PM_,(W,H))[...,None]*MP[...,None];im=im*(1-pm)+pw*pm*1.05
    if S[5]+.1<t<S[6]-.1:      # the water pushes on the door from outside
        u=t-S[5]
        for k in range(4):
            p=((u*1.5+k*.25)%1);x=-40+p*150;y=930+k*95;a=math.sin(p*math.pi);cv2.arrowedLine(im,(int(x),y),(int(x+95),y-8),(.45*a,.95*a,1.*a),11,cv2.LINE_AA,tipLength=.45)
    iy=inside(t);wv=iy+13*np.sin(xx*.009+t*2.9)+8*np.sin(xx*.023-t*3.8);m=np.clip((yy-wv)/3,0,1)[...,None]
    if m.max()>0:rf=cv2.remap(im.astype(np.float32),xx+10*np.sin(yy*.03+t*5),yy+6*np.sin(xx*.02+t*4),cv2.INTER_LINEAR);dd=np.clip((yy-wv)/500,0,1)[...,None];im=im*(1-m)+(rf*(.55-.35*dd)+np.array([.012,.085,.10])*(1-.5*dd))*m;im+=np.exp(-((yy-wv)/4)**2)[...,None]*np.array([.16,.32,.35])
    im=cv2.warpAffine(im.astype(np.float32),matrix(t),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    sml=cv2.resize(np.clip(im-.55,0,1),(270,480),interpolation=cv2.INTER_AREA);im=im+cv2.resize(cv2.GaussianBlur(sml,(0,0),9),(W,H))*.9
    im=im*np.clip(1.15-.62*(((xx/W-.5)*1.45)**2+((yy/H-.5)*1.3)**2),0,1)[...,None];im=np.clip(im,0,1)**.86
    if abs(t-(S[7]-.28))<.22:s=int(24*(1-abs(t-(S[7]-.28))/.22));im=np.stack([np.roll(im[...,0],s,1),im[...,1],np.roll(im[...,2],-s,1)],2);im=im*(1-.35*((yy.astype(int)//6)%2)[...,None])
    if t<.10:im=im*(1+.5*(1-t/.10))
    ov=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(ov);sec=int(round(lerp(t,[(0,60),(S[5],45),(S[6],33),(S[7]-.5,9),(S[7]-.1,58),(TEND,41)])));low=sec<=15 or t<.6
    if t<S[8]-.1:
        cc=(255,60,50) if (sec<=40 and t<S[7]-.3) else (255,255,255);d.rounded_rectangle((W/2-118,96,W/2+118,196),26,fill=(8,10,16,190),outline=(*cc,235),width=4);d.text((W/2,148),'0:%02d'%sec if sec<60 else '1:00',font=f(PB,72),fill=(*cc,255),anchor='mm')
    if t<S[1]-.05:
        p=1+.16*max(0,1-t/.25);head(d,['YOUR CAR','IS SINKING'],300,(255,70,56),int(118*p))
    elif t<S[5]-.15:
        if t>=S[4]-.05:
            u=t-S[4]-end[4]*.6;n=3-int(max(0,u)/.80);p=(max(0,u)%.80)/.80
            head(d,['WHAT DO YOU DO?'],285,(255,255,255),94)
            if u>0 and n>0:z=int(260*(1.35-.35*ease(p*3)));d.text((W/2,470),str(n),font=f(PB,z),fill=(255,226,80,int(255*(1-.4*p))),anchor='mm',stroke_width=9,stroke_fill=(0,0,0,255))
        else:head(d,['WHICH ONE','SAVES YOU?'],285,(255,226,80),98)
        M=matrix(t)
        for i,(no,nm,c,p0) in enumerate(CARD):
            u=(t-SHOWN[i])/.35
            if u<=0:continue
            p=back(u);x=W/2+(i-1)*340;y=1610+120*(1-ease(u));a=int(255*min(1,u*2));q=M@np.array([p0[0],p0[1],1])
            d.line((x,y-92,q[0],q[1]+10),fill=(*c,int(a*.85)),width=5);d.ellipse((q[0]-9,q[1]-2,q[0]+9,q[1]+16),fill=(*c,a));w=158*p
            d.rounded_rectangle((x-w,y-92,x+w,y+92),30,fill=(10,12,20,int(a*.90)),outline=(*c,a),width=6);d.text((x,y-28),no,font=f(PB,88),fill=(*c,a),anchor='mm');d.text((x,y+50),nm,font=f(PB,44 if len(nm)<8 else 40),fill=(255,255,255,a),anchor='mm')
    elif t<S[6]-.15:
        u=t-S[5];head(d,['THE DOOR?'] if u<1.0 else ['WATER HOLDS','IT SHUT'],310,(255,70,56),108)
        if u>1.0:mark(d,W/2,1560,int(120*back((u-1.0)/.3)),False,255)
    elif t<S[7]-.42:
        u=t-S[6];head(d,['CALL FIRST?'] if u<1.05 else ['IT COSTS YOU','THE SECONDS'],310,(255,70,56),104)
        if u>1.05:mark(d,W/2,1560,int(120*back((u-1.05)/.3)),False,255)
    elif t<S[7]-.05:head(d,['REWIND'],330,(255,226,80),130)
    elif t<S[8]-.1:
        ws=w0[7]['words'];u=t-S[7];T=[ws[0][1],ws[3][1],ws[5][1],ws[7][1]] if len(ws)>7 else [0,1,2,3]
        for i,(x,k) in enumerate(zip(('1. SEAT BELT OFF','2. WINDOW DOWN','3. GET OUT'),T)):
            if u>=k-.05:p=ease((u-k+.05)/.25);d.text((W/2,300+i*104),x,font=f(PB,82),fill=(255,255,255,int(255*p)) if i!=1 else (80,240,130,int(255*p)),anchor='mm',stroke_width=7,stroke_fill=(0,0,0,int(255*p)))
        if u>T[1]:mark(d,W/2,1570,int(120*back((u-T[1])/.3)),True,255)
        if u>T[3]:d.text((W/2,1745),'before the water reaches the glass',font=f(PM,46),fill=(255,255,255,int(255*ease((u-T[3])/.3))),anchor='mm',stroke_width=5,stroke_fill=(0,0,0,255))
    else:
        u=t-S[8];head(d,['DID YOU','PICK 2?'],330,(80,240,130),int(136*max(.3,back((u+.1)/.35))));d.text((W/2,1640),'Comment your number',font=f(PB,64),fill=(255,255,255,int(255*ease((u-.5)/.3))),anchor='mm',stroke_width=6,stroke_fill=(0,0,0,int(255*ease((u-.5)/.3))))
    a=np.asarray(ov).astype(np.float32)/255;im=im*(1-a[...,3:])+a[...,:3]*a[...,3:];return (np.clip(im*min(1,(TEND-t)/.25),0,1)*255).astype(np.uint8)
def sound():
    import wave
    sr=48000;n=int(TEND*sr);o=np.zeros(n);r=np.random.default_rng(1);tt=np.arange(n)/sr;v=np.zeros(n)
    for i in range(9):
        x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',V+f's{i}.mp3','-af',f'atempo={SP}','-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,np.float32);a=int(S[i]*sr);x=x[:n-a];v[a:a+len(x)]+=x
    v*=.16/np.sqrt((v[np.abs(v)>.01]**2).mean())
    def add(x,t,g=1):
        a=max(0,int(t*sr));x=x[:max(0,n-a)];o[a:a+len(x)]+=x*g
    def lp(x,k):return np.convolve(x,np.hanning(k)/np.hanning(k).sum(),'same')
    lvl=np.interp(tt,np.arange(0,TEND+.1,.1),[ (1080-level(q))/520 for q in np.arange(0,TEND+.1,.1)]);z=r.standard_normal(n);rum=lp(z,900);rum/=rum.std();rush=lp(z,60);rush/=rush.std();o+=rum*(.030+.035*lvl)+rush*(.010+.012*np.clip(lvl,0,1))
    k=int(1.5*sr);u=np.arange(k)/sr;add(np.sin(2*np.pi*(40*u+14*(1-np.exp(-u*18))))*np.exp(-u*3)+lp(r.standard_normal(k),30)*np.exp(-u*5)*3,0,.55)
    for q in np.arange(.8,TEND,.42):
        k=int(.10*sr);u=np.arange(k)/sr;f0=r.uniform(260,620);add(np.sin(2*np.pi*(f0*u+f0*2.4*u*u))*np.exp(-u*30)*np.minimum(1,u*400),q+r.uniform(-.15,.15),r.uniform(.02,.06))
    def beat():k=int(.22*sr);u=np.arange(k)/sr;return np.sin(2*np.pi*(52*u+3*(1-np.exp(-u*40))))*np.exp(-u*17)*np.minimum(1,u*300)
    q=S[1]
    while q<S[7]-.4:add(beat(),q,.30);add(beat(),q+.20,.20);q+=.82 if q<S[4] else .62
    for i in range(3):add(np.sin(2*np.pi*(880+220*i)*np.arange(5000)/sr)*np.exp(-np.arange(5000)/900),S[1+i],.10)
    c0=S[4]+end[4]*.6
    for i in range(3):
        for j in range(2):add(np.sin(2*np.pi*1900*np.arange(1800)/sr)*np.exp(-np.arange(1800)/160),c0+i*.80+j*.40,.17 if j==0 else .09)
    k=int(.5*sr);u=np.arange(k)/sr
    for a in(S[5]+1.0,S[6]+1.05):add(np.sign(np.sin(2*np.pi*(150-60*u)*u))*np.exp(-u*7),a,.11);add(lp(r.standard_normal(k),200)*12*np.exp(-u*8),a-.75,.10)
    k=int(.42*sr);u=np.linspace(0,1,k);add(np.sin(2*np.pi*np.cumsum(1500-1200*u)/sr)*np.sin(np.pi*u)*.5+lp(r.standard_normal(k),12)*np.sin(np.pi*u),S[7]-.48,.20)
    k=int(1.0*sr);u=np.arange(k)/sr;add((np.sin(2*np.pi*118*u)+.4*np.sin(2*np.pi*236*u))*np.minimum(1,u*30)*np.minimum(1,(1-u)*12),S[7]+1.05,.05)
    for i,fq in enumerate((523,659,784,1046)):k=int(.8*sr);u=np.arange(k)/sr;add(np.sin(2*np.pi*fq*u)*np.exp(-u*5),S[7]+end[7]-.2+i*.07,.06)
    dk=lp(np.abs(v),4800);o*=1-.5*np.clip(dk/.05,0,1);o+=v;o[-12000:]*=np.linspace(1,0,12000);w=wave.open('mix.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(o,-1,1)*32767).astype('<i2').tobytes());w.close()
if __name__=='__main__':
    print('length',TEND,[round(x,2) for x in S])
    if sys.argv[1]=='st':
        ts=[float(x) for x in sys.argv[2:]] or [.5,S[2]+.6,S[4]-.2,S[5]-1.2,S[5]+.7,S[5]+1.8,S[6]+.8,S[6]+2.1,S[7]+.8,S[7]+2.0,S[7]+end[7]-.8,TEND-.6];o=Image.new('RGB',(320*len(ts),569))
        for i,t in enumerate(ts):o.paste(Image.fromarray(frame(t)).resize((320,569),Image.LANCZOS),(i*320,0))
        o.save('sheet.jpg',quality=90)
    elif sys.argv[1]=='part':
        a,b_=int(sys.argv[2]),int(sys.argv[3]);p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','19','-maxrate','12M','-bufsize','24M','-preset','fast','-pix_fmt','yuv420p',f'p{a:05d}.mp4'],stdin=subprocess.PIPE)
        for i in range(a,min(b_,int(TEND*30))):p.stdin.write(frame(i/30).tobytes())
        p.stdin.close();p.wait()
    else:sound()
