"""Would You Survive? choice Short, for any place in sets.py.   python film.py ITEM.json PLATES_DIR VOICE_DIR OUT_DIR  st [t..] | part A B | sound | info
Time points in an item are LINE.FRACTION: 5.40 = 40 % between the start of line 5 and the start of line 6."""
import json,math,os,subprocess,sys
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
W,H,FPS=1080,1920,30;IT=json.load(open(sys.argv[1]));PD,V,OD=[x.rstrip('/')+'/' for x in sys.argv[2:5]];CMD=sys.argv[5:]
def font(n):
    for d in('/usr/share/fonts/truetype/google-fonts/',os.path.expanduser('~/.fonts/')):
        if os.path.exists(d+n):return d+n
PB,PM=font('Poppins-Bold.ttf'),font('Poppins-Medium.ttf') or font('Poppins-Bold.ttf')
w0=json.load(open(V+'words.json'));SP=IT.get('speed',1.2)
for x in w0:
    for q in x['words']:q[1]/=SP;q[2]/=SP
end=[x['words'][-1][1]+x['words'][-1][2] for x in w0];gap=[.12,.12,.12,.15,2.35,.38,.55,.20,0];S=[];t=.15
for i in range(9):S.append(t);t+=end[i]+gap[i]
TEND=round(S[8]+end[8]+1.0,2);S2=[0]+S[1:]+[TEND]
T=lambda q:S2[int(q)]+(q-int(q))*(S2[int(q)+1]-S2[int(q)])
def load(p,c=3):
    i=cv2.imread(p,cv2.IMREAD_UNCHANGED).astype(np.float32);i/=65535 if i.max()>256 else 255
    if i.shape[0]!=H:i=cv2.resize(i,(W,H),interpolation=cv2.INTER_CUBIC)
    return np.clip(i[...,:3][...,::-1],0,1).copy(),np.clip(i[...,3:] if i.shape[2]>3 else np.ones((H,W,1),np.float32),0,1).reshape(H,W,1).copy()
P=PD+IT['set']+'_';base,A=load(P+'base.png');alt,_=load(P+'alt.png');done=load(P+'done.png')[0] if os.path.exists(P+'done.png') else base
mk=cv2.cvtColor(cv2.imread(P+'mask.png'),cv2.COLOR_BGR2RGB).astype(np.float32)/255
if mk.shape[0]!=H:mk=cv2.resize(mk,(W,H),interpolation=cv2.INTER_NEAREST)
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'sets.py')).read();ns={};a_=src.index('TAGS=[');exec(src[a_:src.index('def emis')],ns)
def tag(k):
    m=np.all(np.abs(mk-np.array(ns['PAL'][ns['TAGS'].index(k)]))<.12,2).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8));n,l,s,_c=cv2.connectedComponentsWithStats(m)
    keep=np.zeros_like(m);big=max(s[1:,4]) if n>1 else 0
    for i in range(1,n):
        if s[i,4]>max(12,big*.01):keep[l==i]=1
    assert keep.any(),'not in the picture: '+k
    y,x=np.where(keep);return keep.astype(np.float32),(float(np.median(x)),float(np.median(y))),(x.min(),y.min(),x.max(),y.max())
NEED=dict.fromkeys([c[0] for c in IT['choices']]+[f['on'] for f in IT['fx'] if f.get('on')]+[IT['focus']]);TG={k:tag(k) for k in NEED}
sm=lambda x:max(0,min(1,x))**2*(3-2*max(0,min(1,x)));ease=lambda x:1-(1-min(1,max(0,x)))**4;back=lambda x:1+2.4*(min(1,max(0,x))-1)**3+1.4*(min(1,max(0,x))-1)**2
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);rg=np.random.default_rng(4)
def lerp(t,P):
    if t<=P[0][0]:return P[0][1]
    for (a,x),(b,y) in zip(P,P[1:]):
        if t<b:return x+(y-x)*sm((t-a)/(b-a))
    return P[-1][1]
n0=rg.standard_normal((512,512)).astype(np.float32)
def tileblur(s):n=cv2.GaussianBlur(np.tile(n0,(3,3)),(0,0),s)[512:1024,512:1024].copy();return n/n.std()
n1=tileblur(5);n2=tileblur(14);n3=(n1*.5+n2);n3/=n3.std()
def noise(n,u,v):return cv2.remap(n,np.mod(u,512).astype(np.float32),np.mod(v,512).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
KF={}
for f in IT['fx']:
    if 'p' in f:f['p']=[[T(q),v] for q,v in f['p']]
val=lambda k,t,d=0:next((lerp(t,f['p']) for f in IT['fx'] if f['k']==k),d)
BO=[(T(q),f,i) for f in IT['fx'] if f['k']=='bolt' for i,q in enumerate(f['at'])]
def flash(t):
    o=0
    for b,f,i in BO:
        u=t-b
        if 0<=u<.55:o=max(o,f['s'][i]*max(math.exp(-u*16),.75*math.exp(-abs(u-.13)*22),.5*math.exp(-abs(u-.24)*18)))
    return o
SKY=IT.get('sky')
if SKY=='dusk':
    g=np.clip(yy/900,0,1)[...,None];sk0=np.array([.020,.045,.120])*(1-g)+np.array([.42,.30,.36])*g**2.2+np.array([.06,.10,.18])*g;sk0=sk0.astype(np.float32)
    for _ in range(160):x,y=rg.uniform(0,W),rg.uniform(0,520);cv2.circle(sk0,(int(x),int(y)),1,(.55,.6,.7),-1)
elif SKY=='night':
    g=np.clip(yy/1000,0,1)[...,None];sk0=(np.array([.010,.018,.050])*(1-g)+np.array([.05,.09,.16])*g).astype(np.float32)
    for _ in range(240):x,y=rg.uniform(0,W),rg.uniform(0,800);cv2.circle(sk0,(int(x),int(y)),1,(.45,.5,.6),-1)
elif SKY=='day':g=np.clip(yy/1000,0,1)[...,None];sk0=(np.array([.16,.36,.68])*(1-g)+np.array([.62,.78,.90])*g).astype(np.float32)
def sky(t):
    if not SKY:return 0
    if SKY=='storm':
        d=np.clip(1-yy/1050,.10,1);u=(xx-W/2)/d*.10;v=60/d;c=noise(n3,u+t*9,v*1.4+t*5)+.55*noise(n1,u*2+t*15,v*3);c=np.clip(c*.28+.45,0,1)[...,None];g=np.clip(yy/900,0,1)[...,None]
        o=((np.array([.030,.040,.060])+c*np.array([.085,.100,.125]))*(1-.3*g)+g**4*np.array([.10,.13,.13])).astype(np.float32)*(1+3.2*flash(t))+flash(t)*.10*c
        p=val('tornado',t)
        if p>0:
            hz=1010;o=o*1.25+((np.exp(-((yy-hz)/420)**2)+.28)*(.78+.22*noise(n3,xx*.12+t*6,yy*.3)))[...,None]*np.array([.30,.33,.25]);v=np.clip(yy/hz,0,1);cx=W*.43+90*np.sin(v*3.2+t*.7)*(1-v*.4)+60*np.sin(t*.5);wd=(26+330*(1-v)**1.9)*(.55+.75*p);q=(xx-cx)/wd;ed=noise(n2,q*60+t*260,yy*.35-t*40)*.12;al=np.clip((1.02-np.abs(q)+ed)*5,0,1)*(yy<hz+8);tw=noise(n1,np.arcsin(np.clip(q,-1,1))*110+t*300,yy*.30+q*30-t*60);lm=(.55+.35*q)*(.75+.20*tw)
            o=o*(1-al[...,None]*.96)+(lm[...,None]*np.array([.040,.044,.050]))*al[...,None]*(1+2.4*flash(t));ds=np.exp(-((xx-cx)/(wd*3.4+60))**2-((yy-hz+20)/(70+50*p))**2)*np.clip(.65+.4*noise(n2,xx*.4-t*200,yy*.4),0,1);o=o*(1-ds[...,None]*.85)+ds[...,None]*np.array([.135,.115,.095])*.85
            for i in range(26):e=(i*2.4+t*(3.2+i%5*.4));r_=wd[hz-120-(i%9)*70,0]*(1.3+.5*(i%4));X,Y=cx[hz-120-(i%9)*70,0]+r_*math.cos(e),hz-60-(i%9)*70+26*math.sin(e);cv2.rectangle(o,(int(X),int(Y)),(int(X+5+i%7),int(Y+4+i%4)),(.03,.03,.035),-1)
        return o.astype(np.float32)
    if SKY=='day':c=np.clip(noise(n3,xx*.09+t*4,yy*.22)*.5+.1,0,1)[...,None]*np.clip(1-yy/1000,0,1)[...,None];return sk0*(1-.6*c)+.6*c
    return sk0
def fire(im,cx,cy,w,h,p,t):
    'flames that climb: moving noise inside a pointed shape'
    if p<=.03:return
    w=w*(.7+.3*p) if p<1 else w*p**.9;h=h*p**(.8 if p<1 else .75);x0,x1=int(max(0,cx-w*2.1)),int(min(W,cx+w*2.1));y0,y1=int(max(0,cy-h*1.6)),int(min(H,cy+h*.16))
    if x1<=x0 or y1<=y0:return
    X=xx[y0:y1,x0:x1];Y=yy[y0:y1,x0:x1];u=(X-cx)/w;v=(cy-Y)/h;k=430/max(h,200);s=noise(n2,X*.55*k+40,Y*.42*k+t*330);u=u+s*.16*np.clip(v,0,1.4)
    n=noise(n1,X*.42*k,Y*.24*k+t*430)*.6+noise(n2,X*.8*k+90,Y*.5*k+t*560)*.5
    sh=1-np.abs(u)**1.7/np.clip(1.02-.66*np.clip(v,0,1.5),.05,1.2)**1.7;f=sh*1.15-np.clip(v,0,2)**1.25*.95+n*.30*(.35+np.clip(v,0,1.2))-np.clip(-v,0,1)*7
    f=np.clip(f,0,1);c=np.stack([np.clip(f*3.0,0,1),np.clip(f*1.9-.32,0,1)**1.25,np.clip(f*1.7-.95,0,1)**1.5],2);a=np.clip(f*2.6,0,1)[...,None];r=im[y0:y1,x0:x1];r[:]=r*(1-a*.88)+c*a*1.12
    e=np.random.default_rng(11)
    for i in range(int(16*min(2,p))):
        q=(t*e.uniform(.5,1.1)+e.uniform())%1;x=cx+e.uniform(-1,1)*w*.7+30*math.sin(q*9+i);y=cy-h*(.25+1.5*q)
        cv2.circle(im,(int(x),int(y)),int(e.uniform(1.5,4)),(1.2*(1-q),.62*(1-q),.15*(1-q)),-1,cv2.LINE_AA)
def bolt(x0,y0,x1,y1,seed):
    r=np.random.default_rng(seed);p=[(x0,y0),(x1,y1)];d=(y1-y0)*.16
    while len(p)<60:
        q=[p[0]]
        for a,b in zip(p,p[1:]):q+=[((a[0]+b[0])/2+r.normal()*d*.55,(a[1]+b[1])/2+r.normal()*d*.15),b]
        p=q;d*=.52
    return p
def drawbolt(im,x,y,seed,a):
    m=np.zeros((H//2,W//2),np.float32);r=np.random.default_rng(seed);p=bolt(x+r.uniform(-240,240),-30,x,y,seed);z=lambda q:np.int32([(c[0]/2,c[1]/2) for c in q]);cv2.polylines(m,[z(p)],False,1.,4,cv2.LINE_AA)
    for k in range(5):i=int(r.integers(8,48));b=bolt(*p[i],p[i][0]+r.choice((-1,1))*r.uniform(90,260),p[i][1]+r.uniform(90,300),seed+k+1);cv2.polylines(m,[z(b)],False,.7,2,cv2.LINE_AA)
    g=cv2.GaussianBlur(m,(0,0),7)*2.2+cv2.GaussianBlur(m,(0,0),26)*3;im+=cv2.resize(g,(W,H))[...,None]*np.array([.35,.45,.95],np.float32)*a;im+=cv2.resize(m,(W,H))[...,None]*1.6*min(1,a*1.6)
RL=np.zeros((1024,1080),np.float32)
if any(f['k']=='rain' for f in IT['fx']):
    for _ in range(620):x,y,l=rg.uniform(0,1080),rg.uniform(0,1024),rg.uniform(26,85);[cv2.line(RL,(int(x),int(y+o)),(int(x-l*.16),int(y+l+o)),float(rg.uniform(.25,.8)),1,cv2.LINE_AA) for o in(-1024,0)]
def rain(im,p,t):
    for s,v,a,o in((1.,2100,.16,0),(1.9,3300,.20,500)):
        u=(xx/s+o+t*v*.16/s);w=(yy/s-t*v/s);m=cv2.remap(RL,np.mod(u,1080).astype(np.float32),np.mod(w,1024).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP);im+=m[...,None]*np.array([.62,.74,.95],np.float32)*a*p*(1+2*flash(t))
FL=[(rg.uniform(0,W),rg.uniform(0,H),rg.uniform(1.5,6),rg.uniform(60,190),rg.uniform(0,6)) for _ in range(170)]
def snow(im,p,t):
    for x,y,s,v,q in FL[:int(170*p)]:cv2.circle(im,(int((x-t*v*.35+22*math.sin(t*1.4+q))%W),int((y+t*v)%H)),int(s),(.85,.9,1.) if s>3 else (.5,.56,.66),-1,cv2.LINE_AA)
cr=[]
for i in range(16):
    a=2*math.pi*i/16+rg.uniform(-.15,.15);q=[(0.,0.)];d=a
    for k in range(9):d+=rg.uniform(-.5,.5);l=rg.uniform(.08,.20);q.append((q[-1][0]+math.cos(d)*l,q[-1][1]+math.sin(d)*l*.55))
    cr.append(q)
def glow(m,s=10):return cv2.GaussianBlur(cv2.dilate(m,np.ones((9,9))),(0,0),s)[...,None]
GL={k:(glow(TG[k][0]),np.clip(cv2.dilate(TG[k][0],np.ones((7,7)))-TG[k][0],0,1)[...,None]) for k in dict.fromkeys(c[0] for c in IT['choices'])}
YE,RE,GR=np.array([1,.86,.30],np.float32),np.array([1,.25,.18],np.float32),np.array([.25,1,.45],np.float32)
CH=[(str(i+1),c[1],TG[c[0]][1],c[0]) for i,c in enumerate(IT['choices'])];SH=[S[1],S[2],S[3]];WR=IT['wrong'];CUT=[S[5]-.1,S[6]-.1,S[7]-.4]
def world(t):
    a=val('alt',t);fl=flash(t);k=val('done',t);im=base*(1-k)+done*k if k>0 else base.copy()
    if any(f['k']=='fire' for f in IT['fx']):a*=.86+.10*math.sin(t*23)+.08*math.sin(t*37+1)+.05*math.sin(t*61)
    a=a+fl*1.1;im=im*max(0,1-min(a,1))+alt*a
    if SKY:im=im*A+sky(t)*(1-A)
    else:im=im*A
    for f in IT['fx']:
        if f['k']=='ground':
            q=lerp(t,f['p'])
            if q>.02:
                _,(cx,cy),bb=TG[f['on']];r=np.hypot((xx-cx)/2.0,yy-cy);w=np.sin(r*.05-t*26+noise(n2,xx*.4,yy*.4)*1.2);im+=(np.clip(w-.45,0,1)*np.exp(-r/210)*(yy>880))[...,None]*np.array([.55,.75,1.5],np.float32)*q*1.5
        if f['k']=='crack':
            q=lerp(t,f['p'])
            if q>.01:
                _,(cx,cy),bb=TG[f['on']];s=(bb[2]-bb[0])*.9
                for c in cr:
                    n=max(2,int(len(c)*q)+1);pt=np.int32([(cx+x*s,cy+y*s) for x,y in c[:n]]);cv2.polylines(im,[pt],False,(.95,1.05,1.1),5,cv2.LINE_AA);cv2.polylines(im,[pt+[2,5]],False,(.02,.08,.12),3,cv2.LINE_AA)
    for k,(b,f,i) in enumerate(BO):
        if 0<=t-b<.34 and (t-b<.09 or .12<t-b<.20 or t-b>.23):
            if f.get('on'):_,(x,y),bb=TG[f['on']];y=bb[1]+40
            else:x,y=f['x'][i],f['y']
            drawbolt(im,x,y,20+k,f['s'][i]*math.exp(-(t-b)*4))
    for f in IT['fx']:
        if f['k']=='fire':
            q=lerp(t,f['p'])
            if q>.03:_,(cx,cy),bb=TG[f['on']];fire(im,f.get('x',(bb[0]+min(bb[2],bb[0]+f['w']*2))/2 if f.get('left') else cx),cy+f.get('dy',0),f['w'],f['h'],q,t)
        if f['k']=='splash':
            u=t-T(f['at'])
            if 0<u<.75:
                _,(cx,cy),bb=TG[f['on']];r=np.random.default_rng(3)
                for i in range(150):
                    vx,vy=r.normal()*430,-r.uniform(150,900);x=cx+vx*u;y=cy+vy*u+1100*u*u;cv2.circle(im,(int(x),int(y)),int(r.uniform(2,8)),tuple(float(z)*(1-u) for z in f['c']),-1,cv2.LINE_AA)
    return im
# the camera looks at one thing at a time
def F(k,z):x,y=TG[k][1];return x,y,z
def track():
    fo=F(IT['focus'],1.10);A1,A2=[F(IT['choices'][w[0]-1][0],IT.get('zoom',1.55)) for w in WR];R_=F(IT['choices'][IT['right']-1][0],1.35);fr=IT.get('wfocus',{})
    for i,a in enumerate(('0','1')):
        if a in fr:
            if i:A2=F(fr[a][0],fr[a][1])
            else:A1=F(fr[a][0],fr[a][1])
    if 'rfocus' in IT:R_=F(IT['rfocus'][0],IT['rfocus'][1])
    M=(W/2,H*.52,1.05);K=[(0,(fo[0],fo[1],1.22)),(S[1]-.05,M),(S[4],M),(S[5]-.25,(W/2,H*.52,1.10)),(S[5]+.35,A1),(S[6]-.25,(A1[0],A1[1],A1[2]+.12)),(S[6]+.30,A2),(S[7]-.5,(A2[0],A2[1],A2[2]+.12)),(S[7]-.1,(W/2,H*.52,1.06)),(S[7]+1.2,R_),(S[8]-.1,(R_[0],R_[1],R_[2]+.22)),(TEND,(R_[0],R_[1],R_[2]+.34))]
    return [[(t,v[i]) for t,v in K] for i in range(3)]
KX,KY,KZ=track()
def matrix(t):
    z=lerp(t,KZ);fx,fy=lerp(t,KX),lerp(t,KY);q=val('shake',t);sx=3*math.sin(t*9.1)+2.5*math.sin(t*15.7)+(20 if q<1.5 else 26)*q*math.sin(t*61);sy=3*math.sin(t*8.3+1)+2.5*math.sin(t*17.1)+20*q*math.cos(t*55);hit=max(0,1-t/.45);sx+=24*hit*math.sin(t*60);sy+=26*hit*math.cos(t*55)
    r=.7*math.sin(t*1.1)+1.4*q*math.sin(t*33);m=26;cx=min(max(fx,W/2/z+m),W-W/2/z-m) if z>1.05 else W/2;cy=min(max(fy,H/2/z+m),H-H/2/z-m) if z>1.05 else H/2;M=cv2.getRotationMatrix2D((cx,cy),r,z*1.02);M[0,2]+=W/2-cx+sx;M[1,2]+=H/2-cy+sy;return M
FT={}
def f(p,s):
    if (p,s) not in FT:FT[p,s]=ImageFont.truetype(p,s)
    return FT[p,s]
def mark(d,x,y,s,ok):
    c=(60,225,115,255) if ok else (255,62,52,255);d.ellipse((x-s,y-s,x+s,y+s),fill=c);w=int(s*.22)
    if ok:d.line((x-s*.45,y+s*.02,x-s*.10,y+s*.38,x+s*.48,y-s*.34),fill=(255,255,255,255),width=w,joint='curve')
    else:d.line((x-s*.38,y-s*.38,x+s*.38,y+s*.38),fill=(255,255,255,255),width=w);d.line((x+s*.38,y-s*.38,x-s*.38,y+s*.38),fill=(255,255,255,255),width=w)
def head(d,l,y,c=(255,255,255),s=92):
    for i,x in enumerate(l):
        z=s
        while d.textlength(x,font=f(PB,z))>980:z-=2
        d.text((W/2,y+i*(s+8)),x,font=f(PB,z),fill=(*(c if i==len(l)-1 else (255,255,255)),255),anchor='mm',stroke_width=8,stroke_fill=(0,0,0,255))
CK=IT.get('clock');CP=[(0,CK[0]),(S[5],CK[1]),(S[6],CK[2]),(S[7]-.5,CK[3]),(S[7]-.1,CK[4]),(TEND,CK[5])] if CK else None
def frame(t):
    im=world(t);on={}
    for i,(no,nm,c,k) in enumerate(CH):
        q=ease((t-SH[i])/.3)*(t<CUT[0]);pu=.75+.25*math.sin(t*6+i)
        if q>0:im=im*(1-.35*q*TG[k][0][...,None])+(GL[k][0]*.50*pu+GL[k][1]*.9)*YE*q
    for i,w in enumerate(WR):
        a,b=CUT[i],CUT[i+1];k=CH[w[0]-1][3]
        if a<=t<b:q=1-sm((t-a-.9)/.5);im+=(GL[k][0]*.6+GL[k][1])*RE*q
    k=CH[IT['right']-1][3]
    if t>=S[7]:q=(1-sm((t-S[8]+.3)/.4))*(.7+.3*math.sin(t*6));im+=(GL[k][0]*.45+GL[k][1])*GR*q*(1-val('done',t))
    for f_ in IT['fx']:
        if f_['k']=='arrow':
            q=lerp(t,f_['p'])
            if q>.02:
                (ax,ay),(bx,by)=f_['a'],f_['b']
                for i in range(4):
                    u=((t*.55+i/4)%1);x,y=ax+(bx-ax)*u,ay+(by-ay)*u;d_=math.atan2(by-ay,bx-ax);w=q*math.sin(u*math.pi);z=46
                    P_=np.int32([(x+math.cos(d_+a_)*z,y+math.sin(d_+a_)*z*.75) for a_ in(2.45,0,-2.45)]);l_=np.zeros((H,W),np.float32);cv2.polylines(l_,[P_],False,1.,17,cv2.LINE_AA);im=im*(1-l_[...,None]*w)+l_[...,None]*w*np.array(f_.get('c',[.3,1.05,.5]),np.float32)
    M=matrix(t);im=cv2.warpAffine(im.astype(np.float32),M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    p=val('smoke',t)
    if p>.01:
        n=noise(n3,xx*.16+t*14,yy*.16+t*62)*.5+noise(n2,xx*.34-t*20,yy*.30+t*95)*.35;g=np.clip(1.15-yy/1250,0,1);a=np.clip((n*.32+.42)*g*p*1.5,0,.93)[...,None];lit=np.array([.17,.13,.11])+val('alt',t)*np.array([.16,.06,.02])*np.clip(yy/900,0,1)[...,None];im=im*(1-a)+lit*a
    if val('rain',t)>0:rain(im,val('rain',t),t)
    if val('snow',t)>0:snow(im,val('snow',t),t)
    if val('breath',t)>0:
        u=(t%1.9)/1.9
        if u<.8:r=150+330*u;a=np.exp(-(((xx-W/2-30)/r)**2+((yy-1500+430*u)/(r*.8))**2)*1.6)*np.clip(noise(n2,xx*.35,yy*.35+t*60)*.4+.6,0,1)*math.sin(min(1,u/.8)*math.pi)*.42;im=im*(1-a[...,None])+a[...,None]*np.array([.70,.78,.88])
    lv=val('water',t,9999)
    if lv<H+30:
        wv=lv+20*np.sin(xx*.007+t*4.2)+10*np.sin(xx*.021-t*5.1);m=np.clip((yy-wv)/3,0,1)[...,None];rf=cv2.remap(im.astype(np.float32),xx+14*np.sin(yy*.022+t*5),yy+9*np.sin(xx*.016+t*4),cv2.INTER_LINEAR);dd=np.clip((yy-wv)/800,0,1)[...,None];im=im*(1-m)+(rf*(.50-.35*dd)+np.array([.010,.095,.125])*(1-.6*dd))*m;im+=np.exp(-((yy-wv)/5)**2)[...,None]*np.array([.22,.40,.46])
        for i in range(46):
            x,y,s,v,q=FL[i];Y=(y-v*2.4*t)%H
            if Y>lv+20:cv2.circle(im,(int(x),int(Y)),int(s*1.6),(.25,.55,.62),2,cv2.LINE_AA)
    p=val('frost',t)
    if p>.01:e=np.maximum(np.abs(xx/W-.5)*2,np.abs(yy/H-.5)*2);n=noise(n1,xx*.8,yy*.8)*.10+noise(n2,xx*.6,yy*.6)*.08;a=np.clip((e+n-1.12+.42*p)*2.6,0,1)[...,None]*.85;im=im*(1-a)+a*(np.array([.62,.78,.92])+np.clip(noise(n1,xx*2.2,yy*2.2),-1,1)[...,None]*.10)
    d=val('dizzy',t)
    if d>.02:
        k=int(4+26*d*(.6+.4*math.sin(t*2.2)))|1;b=cv2.blur(im.astype(np.float32),(k,1));o_=int(20*d*math.sin(t*1.7));im=b*.55+np.roll(b,o_,1)*.45;im=im*(1-.35*d*(.5+.5*math.sin(t*2.2)))
    if val('dust',t)>0:
        p=val('dust',t)
        for i in range(int(90*p)):x,y,s_,v,q=FL[i];Y=(y+t*v*4.2)%H;cv2.circle(im,(int(x+8*math.sin(t*20+q)),int(Y)),int(s_*(1.4 if i%6 else 3.2)),(.40,.38,.35) if i%2 else (.55,.53,.50),-1)
    d=val('dark',t);im=im*(1-d)
    sml=cv2.resize(np.clip(im-.62,0,1).astype(np.float32),(270,480),interpolation=cv2.INTER_AREA);im=im+cv2.resize(cv2.GaussianBlur(sml,(0,0),9),(W,H))*.7
    im=im*np.clip(1.12-.55*(((xx/W-.5)*1.45)**2+((yy/H-.5)*1.3)**2),0,1)[...,None]
    if yy is not None:g=np.exp(-((yy-340)/230)**2)[...,None]*.34;im=im*(1-g)
    im=np.clip(im,0,1)**.90;r0=S[7]-.28
    if abs(t-r0)<.22:s=int(24*(1-abs(t-r0)/.22));im=np.stack([np.roll(im[...,0],s,1),im[...,1],np.roll(im[...,2],-s,1)],2);im=im*(1-.35*((yy.astype(int)//6)%2)[...,None])
    if t<.10:im=im*(1+.5*(1-t/.10))
    ov=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(ov)
    if CP and t<S[8]-.1:
        sec=int(round(lerp(t,CP)));cc=(255,60,50) if t>S[5] and t<S[7]-.3 else (255,255,255);d.rounded_rectangle((W/2-126,96,W/2+126,196),26,fill=(8,10,16,190),outline=(*cc,235),width=4);d.text((W/2,148),'%d:%02d'%(sec//60,sec%60),font=f(PB,72),fill=(*cc,255),anchor='mm')
    if t<S[1]-.05:head(d,IT['head'],300,(255,70,56),int(118*(1+.16*max(0,1-t/.25))))
    elif t<S[5]-.15:
        if t>=S[4]-.05:
            u=t-S[4]-end[4]*.6;n=3-int(max(0,u)/.80);p=(max(0,u)%.80)/.80;head(d,['WHAT DO YOU DO?'],285,(255,255,255),94)
            if u>0 and n>0:z=int(260*(1.35-.35*ease(p*3)));d.text((W/2,470),str(n),font=f(PB,z),fill=(255,226,80,int(255*(1-.4*p))),anchor='mm',stroke_width=9,stroke_fill=(0,0,0,255))
        else:head(d,IT.get('ask',['WHICH ONE','SAVES YOU?']),285,(255,226,80),98)
        for i,(no,nm,p0,k) in enumerate(CH):
            u=(t-SH[i])/.35
            if u<=0:continue
            c=(255,226,80);p=back(u);x=W/2+(i-1)*340;y=1610+120*(1-ease(u));a=int(255*min(1,u*2));q=M@np.array([p0[0],p0[1],1]);d.line((x,y-92,q[0],q[1]+10),fill=(*c,int(a*.85)),width=5);d.ellipse((q[0]-9,q[1]+1,q[0]+9,q[1]+19),fill=(*c,a));w=max(4,158*p)
            d.rounded_rectangle((x-w,y-92,x+w,y+92),30,fill=(10,12,20,int(a*.90)),outline=(*c,a),width=6);d.text((x,y-28),no,font=f(PB,88),fill=(*c,a),anchor='mm');z=46
            while d.textlength(nm,font=f(PB,z))>285:z-=1
            d.text((x,y+50),nm,font=f(PB,z),fill=(255,255,255,a),anchor='mm')
    elif t<S[7]-.42:
        i=0 if t<S[6]-.15 else 1;u=t-S[5+i];hh=min(1.15,w0[5+i]['words'][min(2,len(w0[5+i]['words'])-1)][1]+.45);head(d,[WR[i][1]] if u<hh else WR[i][2],310,(255,70,56),106)
        if u>hh:mark(d,W/2,1560,int(120*max(.05,back((u-hh)/.3))),False)
    elif t<S[7]-.05:head(d,['REWIND'],330,(255,226,80),130)
    elif t<S[8]-.1:
        ws=w0[7]['words'];u=t-S[7];TT=[ws[min(c,len(ws)-1)][1] for c in IT['cues']]
        for i,(x,k) in enumerate(zip(IT['steps'],TT)):
            if u>=k-.05:
                p=ease((u-k+.05)/.25);z=80
                while d.textlength(x,font=f(PB,z))>960:z-=2
                d.text((W/2,300+i*104),x,font=f(PB,z),fill=(80,240,130,int(255*p)),anchor='mm',stroke_width=8,stroke_fill=(0,0,0,int(255*p)))
        if u>TT[0]+.3:mark(d,W/2,1570,int(120*max(.05,back((u-TT[0]-.3)/.3))),True)
        if u>TT[2] and IT.get('note'):
            p=ease((u-TT[2])/.3);z=46
            while d.textlength(IT['note'],font=f(PM,z))>940:z-=1
            d.text((W/2,1745),IT['note'],font=f(PM,z),fill=(255,255,255,int(255*p)),anchor='mm',stroke_width=5,stroke_fill=(0,0,0,int(255*p)))
    else:
        u=t-S[8];head(d,['DID YOU',f"PICK {IT['right']}?"],330,(80,240,130),int(136*max(.3,back((u+.1)/.35))));p=int(255*ease((u-.4)/.3))
        if p>0:d.text((W/2,1640),'Comment your number',font=f(PB,64),fill=(255,255,255,p),anchor='mm',stroke_width=6,stroke_fill=(0,0,0,p))
    a=np.asarray(ov).astype(np.float32)/255;im=im*(1-a[...,3:])+a[...,:3]*a[...,3:];return (np.clip(im*min(1,(TEND-t)/.25),0,1)*255).astype(np.uint8)
def sound():
    import wave
    sr=48000;n=int(TEND*sr);o=np.zeros(n);r=np.random.default_rng(1);tt=np.arange(n)/sr;v=np.zeros(n)
    for i in range(9):
        x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',V+f's{i}.mp3','-af',f'atempo={SP}','-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,np.float32);a=int(S[i]*sr);x=x[:n-a];v[a:a+len(x)]+=x
    v*=.16/np.sqrt((v[np.abs(v)>.01]**2).mean())
    def add(x,t,g=1):a=max(0,int(t*sr));x=x[:max(0,n-a)];o[a:a+len(x)]+=x*g
    def lp(x,k):return np.convolve(x,np.hanning(k)/np.hanning(k).sum(),'same')
    z=r.standard_normal(n);rum=lp(z,900);rum/=rum.std();mid=lp(z,40);mid/=mid.std();hi=z-lp(z,12);hi/=hi.std();bed=IT['snd']['bed'];sl=lp(r.standard_normal(n//400+1),60);sl=np.interp(np.arange(n),np.arange(len(sl))*400,sl/sl.std())
    if bed=='fire':
        pw=np.interp(tt,np.arange(0,TEND,.05),[next((lerp(q,f['p']) for f in IT['fx'] if f['k']=='fire'),0) for q in np.arange(0,TEND,.05)]);o+=(rum*.030+mid*.010)*pw*(1+.25*sl)
        for q in np.arange(0,TEND,.045):
            if r.random()<.55*pw[min(n-1,int(q*sr))]:k=int(r.uniform(60,420));add(r.standard_normal(k)*np.exp(-np.arange(k)/(k/5)),q+r.uniform(0,.04),r.uniform(.02,.10))
        o+=rum*.010
    elif bed=='rain':o+=hi*.013*(1+.2*sl)+mid*.008+rum*.016
    elif bed=='wind':o+=mid*.013*(1+.6*sl)+rum*.022*(1+.4*sl)
    elif bed=='room':o+=rum*.014
    elif bed=='forest':
        o+=mid*.006*(1+.5*sl)+rum*.010
        for q in np.arange(.2,TEND,.5):k=int(.22*sr);u=np.arange(k)/sr;add(np.sin(2*np.pi*4300*u)*(np.sin(2*np.pi*34*u)>0)*np.sin(np.pi*u/.22),q,.012)
    elif bed=='quake':
        pw=np.interp(tt,np.arange(0,TEND,.05),[val('shake',q) for q in np.arange(0,TEND,.05)]);o+=rum*(.012+.075*np.clip(pw,0,1.4))+mid*.020*pw
        for q in np.arange(0,TEND,.11):
            if r.random()<pw[min(n-1,int(q*sr))]*.5:k=int(r.uniform(500,2600));add(r.standard_normal(k)*np.exp(-np.arange(k)/(k/5)),q,r.uniform(.03,.10))
    elif bed=='storm':o+=mid*.024*(1+.5*sl)+rum*.060*(1+.3*sl)+hi*.004
    elif bed=='sea':o+=mid*.018*(1+.7*np.sin(2*np.pi*tt/4.5))+hi*.005*(1+np.sin(2*np.pi*tt/4.5))
    elif bed=='alarm':
        o+=rum*.014
        for q in np.arange(.3,S[7]-.5,1.6):
            for j in range(3):k=int(.13*sr);u=np.arange(k)/sr;add(np.sin(2*np.pi*3100*u)*np.minimum(1,np.minimum(u*200,(.13-u)*200)),q+j*.24,.030)
    def hit(k_,t):
        if k_ in('thunder','far'):k=int(2.6*sr);u=np.arange(k)/sr;x=lp(r.standard_normal(k),500);x/=x.std();c=r.standard_normal(k)*np.exp(-u*26);add(x*np.exp(-u*1.7)*(1+.6*np.sin(u*19))*.10+(c*.30 if k_=='thunder' else 0),t+(0 if k_=='thunder' else .25),1 if k_=='thunder' else .45)
        if k_=='boom':k=int(1.3*sr);u=np.arange(k)/sr;x=lp(r.standard_normal(k),90);x/=x.std();add(np.sin(2*np.pi*(46*u+18*(1-np.exp(-u*14))))*np.exp(-u*3.5)*.55+x*np.exp(-u*4)*np.minimum(1,u*30)*.16,t)
        if k_=='clang':
            k=int(1.1*sr);u=np.arange(k)/sr
            for fq,g in((430,.10),(1130,.07),(1870,.05),(2900,.03)):add(np.sin(2*np.pi*fq*u)*np.exp(-u*7),t,g)
        if k_=='crack':
            for j in range(9):k=int(.05*sr);add(r.standard_normal(k)*np.exp(-np.arange(k)/260),t+j*.035+r.uniform(0,.02),r.uniform(.10,.30))
        if k_=='plunge':k=int(1.2*sr);u=np.arange(k)/sr;x=lp(r.standard_normal(k),26);x/=x.std();add(x*np.exp(-u*3)*.16+np.sin(2*np.pi*(70*u-14*u*u))*np.exp(-u*3)*.25,t)
        if k_=='creak':k=int(1.0*sr);u=np.arange(k)/sr;add(np.sign(np.sin(2*np.pi*(90+30*np.sin(u*7))*u))*lp(r.standard_normal(k),9)*np.sin(np.pi*u)*.25,t)
        if k_=='knock':
            for j in range(3):k=int(.12*sr);u=np.arange(k)/sr;add(np.sin(2*np.pi*120*u)*np.exp(-u*35),t+j*.19,.35)
        if k_=='bell':k=int(1.2*sr);u=np.arange(k)/sr;add(np.sin(2*np.pi*1320*u)*np.exp(-u*4)+.5*np.sin(2*np.pi*2640*u)*np.exp(-u*6),t,.10)
        if k_=='growl':k=int(1.5*sr);u=np.arange(k)/sr;x=lp(r.standard_normal(k),260);x/=x.std();add(x*(1+np.sign(np.sin(2*np.pi*31*u)))*np.sin(np.pi*u/1.5)*.11,t)
    for q,k in IT['snd'].get('hits',[]):hit(k,T(q))
    k=int(1.5*sr);u=np.arange(k)/sr;add(np.sin(2*np.pi*(40*u+14*(1-np.exp(-u*18))))*np.exp(-u*3),0,.45)
    def beat():k=int(.22*sr);u=np.arange(k)/sr;return np.sin(2*np.pi*(52*u+3*(1-np.exp(-u*40))))*np.exp(-u*17)*np.minimum(1,u*300)
    q=S[1]
    while q<S[7]-.4:add(beat(),q,.30);add(beat(),q+.20,.20);q+=.82 if q<S[4] else .62
    for i in range(3):add(np.sin(2*np.pi*(880+220*i)*np.arange(5000)/sr)*np.exp(-np.arange(5000)/900),S[1+i],.10)
    c0=S[4]+end[4]*.6
    for i in range(3):
        for j in range(2):add(np.sin(2*np.pi*1900*np.arange(1800)/sr)*np.exp(-np.arange(1800)/160),c0+i*.80+j*.40,.17 if j==0 else .09)
    k=int(.5*sr);u=np.arange(k)/sr
    for a in(S[5]+1.0,S[6]+1.0):add(np.sign(np.sin(2*np.pi*(150-60*u)*u))*np.exp(-u*7),a,.09)
    k=int(.42*sr);u=np.linspace(0,1,k);add(np.sin(2*np.pi*np.cumsum(1500-1200*u)/sr)*np.sin(np.pi*u)*.5+lp(r.standard_normal(k),12)*np.sin(np.pi*u),S[7]-.48,.20)
    for i,fq in enumerate((523,659,784,1046)):k=int(.8*sr);u=np.arange(k)/sr;add(np.sin(2*np.pi*fq*u)*np.exp(-u*5),S[7]+end[7]-.2+i*.07,.06)
    dk=lp(np.abs(v),4800);o*=1-.5*np.clip(dk/.05,0,1);o+=v;o[-12000:]*=np.linspace(1,0,12000);w=wave.open(OD+'mix.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(o,-1,1)*32767).astype('<i2').tobytes());w.close()
if __name__=='__main__':
    os.makedirs(OD,exist_ok=True)
    if CMD[0]=='info':print(int(TEND*30),TEND,[round(x,2) for x in S])
    elif CMD[0]=='st':
        ts=[T(float(x)) for x in CMD[1:]] or [T(q) for q in(.25,2.6,3.7,4.6,5.25,5.62,5.9,6.25,6.6,7.12,7.5,7.9,8.6)];o=Image.new('RGB',(320*len(ts),569))
        for i,t in enumerate(ts):o.paste(Image.fromarray(frame(t)).resize((320,569),Image.LANCZOS),(i*320,0))
        o.save(OD+'sheet.jpg',quality=90)
    elif CMD[0]=='part':
        a,b=int(CMD[1]),int(CMD[2]);p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','19','-maxrate','12M','-bufsize','24M','-preset','fast','-pix_fmt','yuv420p',OD+f'p{a:05d}.mp4'],stdin=subprocess.PIPE)
        for i in range(a,min(b,int(TEND*30))):p.stdin.write(frame(i/30).tobytes())
        p.stdin.close();p.wait()
    else:sound()
