"""Blocky Nightmares "which one is not human?":  python fake/film.py ITEM.json FRAMES_DIR VOICE_DIR OUT_DIR  st | part A B | sound | info"""
import json,math,os,subprocess,sys
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1);W,H=1080,1920;IT=json.load(open(sys.argv[1]));FD,V,OD=[x.rstrip('/')+'/' for x in sys.argv[2:5]];CMD=sys.argv[5:];os.makedirs(OD,exist_ok=True)
PB=next(p for p in('/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf',os.path.expanduser('~/.fonts/Poppins-Bold.ttf')) if os.path.exists(p));w=json.load(open(V+'words.json'));SP=IT.get('speed',1.05);FK=IT['fake']-1;CL=IT['clue'];PLACE=IT['place'];ME={k:[(x*W,y*H) for x,y in v] for k,v in json.load(open(FD+'meta.json')).items()}
for x in w:
    for q in x['words']:q[1]/=SP;q[2]/=SP
end=[x['words'][-1][1]+x['words'][-1][2] for x in w];gap=[.25,.35,.35,.40,3.15,.45,0];S=[];t=.25
for i in range(7):S.append(t);t+=end[i]+gap[i]
CD=S[4]+end[4]+.15;RV=S[6]+w[6]['words'][2][1]+w[6]['words'][2][2]+.15;LAST=S[6]+end[6]-.35;TEND=round(LAST+1.25,2)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);rg=np.random.default_rng(5);g=np.clip(yy/1000,0,1)[...,None];SK=(np.array([.018,.030,.105])*(1-g)+np.array([.10,.11,.27])*g).astype(np.float32)
for _ in range(150):cv2.circle(SK,(int(rg.uniform(0,W)),int(rg.uniform(0,560))),int(rg.uniform(1,3)),(.75,.78,.9),-1,cv2.LINE_AA)
d=np.hypot(xx-900,yy-120);SK+=np.exp(-(d/190)**2)[...,None]*np.array([.14,.16,.24]);SK=np.where((np.maximum(abs(xx-900),abs(yy-120))<52)[...,None],np.array([.95,.94,.84],np.float32),SK).astype(np.float32)
cache={}
def pic(n):
    if n not in cache:
        while not os.path.exists(FD+f'f{n:03d}.png'):n=max(0,n-1)
        i=cv2.imread(FD+f'f{n:03d}.png',cv2.IMREAD_UNCHANGED).astype(np.float32)/255;i=np.clip(cv2.resize(i,(W,H),interpolation=cv2.INTER_CUBIC),0,1);a=i[...,3:];cache[n]=np.clip(i[...,:3][...,::-1]*a+SK*(1-a),0,1)**(.86 if PLACE!='street' else .74)
        if len(cache)>16:cache.pop(next(iter(cache)))
    return cache[n]
ease=lambda x:1-(1-min(1,max(0,x)))**4;sm=lambda x:max(0,min(1,x))**2*(3-2*max(0,min(1,x)));back=lambda x:1+2.4*(min(1,max(0,x))-1)**3+1.4*(min(1,max(0,x))-1)**2
def lerp(t,P):
    if t<=P[0][0]:return P[0][1]
    for (a,x),(b,y) in zip(P,P[1:]):
        if t<b:return x+(y-x)*sm((t-a)/(b-a))
    return P[-1][1]
mx=lambda k:sum(y for _,y in ME[k])/3
LK,FI,RG={'shadow':((540,1450,1.22),('front',1.45),(300,150)),'horns':((540,1400,1.12),('front',1.35),(290,230)),'reflect':((540,1420,1.12),('front',1.45),(270,210)),'prints':((540,1330,1.20),('front',1.6),(230,150)),
 'breath':((540,mx('mouth'),1.12),('mouth',1.9),(150,120)),'name':((540,mx('chest'),1.10),('chest',2.2),(150,85)),'float':((540,mx('feet'),1.22),('feet',1.9),(190,95)),'feet':((540,mx('feet'),1.22),('feet',1.9),(200,100)),'eyes':((540,mx('eyes'),1.14),('eyes',2.2),(125,75)),'late':((540,mx('chest'),1.03),('chest',1.35),None)}[CL]
fx_,fy_=ME[FI[0]][FK];hd=[ME['mouth'][i] for i in range(3)];Z1=1.7
KEY=[(0,(540,900,1.09)),(S[1]-.1,(540,930,1.03))]+[k for i in range(3) for k in((S[i+1]+(.3 if i==0 else .25),(hd[i][0],hd[i][1]+60,Z1)),(S[i+2]-.15,(hd[i][0],hd[i][1]+60,Z1+.07)))]+[(S[4]+.4,LK),(CD-.1,(LK[0],LK[1],LK[2]+.06)),(CD+.4,(540,960,1.02) if CL not in('eyes','breath','name','late') else (LK[0],LK[1]+40,1.05)),(S[5],(540,1000,1.10)),(S[6]-.05,(540,1000,1.10)),(S[6]+.35,(fx_,fy_,FI[1])),(RV,(fx_,fy_,FI[1]+.05)),(RV+.35,((540+hd[FK][0])/2,850,1.25)),(LAST,((540+hd[FK][0])/2,850,1.34)),(LAST+.05,(540+(hd[FK][0]-540)*.10,900,1.05)),(TEND,(540,900,1.05))]
KX,KY,KZ=[[(t,v[i]) for t,v in KEY] for i in range(3)]
def picture(t):
    if t<RV:return pic(int(t*12)%12)
    if t<LAST:return pic(100+min(13,int((t-RV)/(LAST-RV)*14)))
    return pic(min(123,114+int((t-LAST)*22)))
def matrix(t):
    z=lerp(t,KZ);fx,fy=lerp(t,KX),lerp(t,KY);q=max(0,1-abs(t-RV)/.35)*.5+(max(0,1-(t-LAST)/1.1) if t>LAST else 0);sx=2.5*math.sin(t*7)+26*q*math.sin(t*67);sy=2.5*math.cos(t*6)+26*q*math.cos(t*59);cx=min(max(fx,W/2/z),W-W/2/z);cy=min(max(fy,H/2/z),H-H/2/z);M=cv2.getRotationMatrix2D((cx,cy),1.5*q*math.sin(t*41),z*1.03);M[0,2]+=W/2-cx+sx;M[1,2]+=H/2-cy+sy;return M
FT={};FL=[(rg.uniform(0,W),rg.uniform(0,H),rg.uniform(1.5,5),rg.uniform(70,190)) for _ in range(150)]
def f(s):return FT.setdefault(s,ImageFont.truetype(PB,int(s)))
def tx(d,x,y,s,z,c,mw=980,sw=9,a=255):
    while d.textlength(s,font=f(z))>mw:z-=2
    d.text((x,y),s,font=f(z),fill=(*c,a),anchor='mm',stroke_width=sw,stroke_fill=(0,0,0,a))
YE,RE,WH,GR=(255,222,70),(255,64,52),(255,255,255),(80,240,130)
def frame(t):
    M=matrix(t);im=cv2.warpAffine(picture(t),M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    if t>=RV and int((t-RV)*22)%5==0 and t<RV+1.2:im=im*.35
    if t>=LAST:im=im*np.array([1.12,.80,.78],np.float32)
    if CL=='breath' and t<RV+.2:
        for i in range(3):
            if i==FK:continue
            u=(t*.55+i*.23)%1
            if u<.8:x,y=M@np.array([*ME['mouth'][i],1.]);z=lerp(t,KZ);r_=(34+120*u)*z;x+=(18+70*u)*z*(1 if i<2 else -1);y-=95*u*z;a=(np.exp(-(((xx-x)/r_)**2+((yy-y)/(r_*.75))**2)*1.7)*math.sin(min(1,u/.8)*math.pi)*.75)[...,None];im=im*(1-a)+a*np.array([.86,.92,1.],np.float32)
    if PLACE=='snow':
        for x,y,q,v_ in FL:cv2.circle(im,(int((x-t*v_*.25)%W),int((y+t*v_)%H)),int(q),(.92,.95,1.),-1,cv2.LINE_AA)
    if PLACE=='street' and t<LAST:
        for x,y,q,v_ in FL:X=int((x-t*v_*2)%W);Y=int((y+t*v_*13)%H);cv2.line(im,(X,Y),(X-7,Y+int(18+q*9)),(.42,.48,.60),1,cv2.LINE_AA)
    im=im*np.clip(1.12-.60*(((xx/W-.5)*1.4)**2+((yy/H-.5)*1.3)**2),0,1)[...,None];ov=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(ov);P=lambda x,y:M@np.array([x,y,1.])
    def two(l,y,c,s1=92,s2=112,g=1.):tx(d,W/2,y,l[0],int(s1*g),WH);tx(d,W/2,y+112,l[1],int(s2*g),c)
    if t<S[1]-.08:
        W_=w[0]['words'];q=S[0]+next((W_[i][1] for i in range(3,len(W_)) if W_[i][0].lower().strip('.')=='one' or (W_[i-1][1]+W_[i-1][2]+.25<W_[i][1])),W_[len(W_)//2][1])-.1
        if t<q:two(IT['head'],250,YE,96,112,1+.15*max(0,1-t/.25))
        else:two(IT['head2'],250,RE)
    elif t<S[4]-.08:
        i=0 if t<S[2]-.08 else 1 if t<S[3]-.08 else 2;V_={'smile':'IS SMILING','wave':'IS WAVING','cry':'IS CRYING','laugh':'IS LAUGHING','nod':'IS NODDING','stare':'IS STARING','point':'IS POINTING','dance':'IS DANCING'}[IT['acts'][i]];tx(d,W/2,300,f'NUMBER {i+1} '+V_,92,YE)
    elif t<CD:two(IT['look'],250,YE)
    elif t<S[5]-.1:
        u=t-CD;n=3-int(u/1.0);p=u%1.0;tx(d,W/2,250,'WHICH ONE IS IT?',92,WH)
        if n>0:tx(d,W/2,1600,str(n),int(300*(1.3-.3*ease(p*3))),YE)
    elif t<S[6]-.05:tx(d,W/2,300,'DID YOU FIND '+('HER?' if IT.get('she') else 'IT?'),92,WH)
    elif t<RV+.1:tx(d,W/2,300,f"IT'S NUMBER {FK+1}",int(116*max(.4,back((t-S[6])/.3))),RE)
    elif t<LAST:
        if t>S[6]+w[6]['words'][3][1]+.35:tx(d,W/2,300,('SHE' if IT.get('she') else 'HE')+' KNOWS',120,RE)
        else:tx(d,W/2,300,IT['answer'],110,RE)
    if t<RV:
        for i in range(3):
            if not(S[1]-.1<=t<S[4]) or (S[i+1]-.1<=t<(S[i+2]-.1)):
                x,y=P(ME['head'][i][0],ME['head'][i][1]-62);z=56
                if 60<x<W-60 and y>420:c=YE if not(t>S[6]-.05 and i==FK) else RE;d.ellipse((x-z,y-z,x+z,y+z),fill=(12,12,20,225),outline=(*c,255),width=7);d.text((x,y+3),str(i+1),font=f(72),fill=(*c,255),anchor='mm')
        if t>S[6]+.25 and RG:x,y=P(fx_,fy_);p=ease((t-S[6]-.25)/.3);z_=lerp(t,KZ)/1.45;d.ellipse((x-RG[0]*p*z_,y-RG[1]*p*z_,x+RG[0]*p*z_,y+RG[1]*p*z_),outline=(*RE,255),width=11)
    a=np.asarray(ov).astype(np.float32)/255;im=im*(1-a[...,3:])+a[...,:3]*a[...,3:]
    if t<.1:im=im*(1+.5*(1-t/.1))
    if t>TEND-.38:
        im=im*0;o=Image.fromarray(np.zeros((H,W,3),np.uint8));q=ImageDraw.Draw(o);q.text((W/2,900),'WHICH ONE',font=f(110),fill=WH,anchor='mm');q.text((W/2,1030),'DID YOU PICK?',font=f(110),fill=YE,anchor='mm');return np.asarray(o)
    return (np.clip(im,0,1)*255).astype(np.uint8)
def sound():
    import wave
    sr=48000;n=int(TEND*sr);o=np.zeros(n);r=np.random.default_rng(1);tt=np.arange(n)/sr;v=np.zeros(n)
    for i in range(7):x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',V+f's{i}.mp3','-af',f'atempo={SP}','-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,np.float32);a=int(S[i]*sr);x=x[:n-a];v[a:a+len(x)]+=x
    v*=.16/np.sqrt((v[np.abs(v)>.01]**2).mean())
    def lp(x,k):return np.convolve(x,np.hanning(k)/np.hanning(k).sum(),'same')
    def add(x,t,g=1):a=max(0,int(t*sr));x=x[:max(0,n-a)];o[a:a+len(x)]+=x*g
    z=lp(r.standard_normal(n),900);z/=z.std();o+=z*.016
    # music box, a little out of tune
    tr=2**((IT.get('n',1)*5%9-4)/12);N=[x*tr for x in [(659,784,880,784,659,523,587,494),(523,622,784,622,587,698,622,494),(698,659,523,440,523,659,587,440),(587,698,880,698,622,587,466,440)][IT.get('n',1)%4]];q=.0;i=0
    while q<RV-.1:
        k=int(1.1*sr);u=np.arange(k)/sr;fq=N[i%8]*(1+.006*math.sin(i*1.7));add((np.sin(2*np.pi*fq*u)+.35*np.sin(2*np.pi*fq*2.76*u)*np.exp(-u*7))*np.exp(-u*4.2),q,.045);q+=.40;i+=1
    for q in np.arange(.4,RV,.52):k=int(.05*sr);u=np.arange(k)/sr;add(np.sin(2*np.pi*4100*u)*(np.sin(2*np.pi*60*u)>0),q,.007)
    def low(t,g,l=2.):k=int(l*sr);u=np.arange(k)/sr;x=lp(r.standard_normal(k),300);x/=x.std();add((np.sin(2*np.pi*(36*u+12*(1-np.exp(-u*9))))*.8+x*.18)*np.exp(-u*2)*np.minimum(1,u*90),t,g)
    low(0,.4);low(RV,.55);low(LAST,.8,1.2)
    for i in range(1,4):k=int(.18*sr);u=np.linspace(0,1,k);add(lp(r.standard_normal(k),14)*np.sin(np.pi*u),S[i]-.12,.25)
    for i in range(3):k=int(.14*sr);u=np.arange(k)/sr;add(np.sin(2*np.pi*980*u)*np.exp(-u*28),CD+i,.18)
    k=int((LAST-RV)*sr);u=np.linspace(0,1,k);add(sum(np.sin(2*np.pi*np.cumsum(f0*(1+.9*u*u))/sr) for f0 in(110,116.5,155.6,164.8))/4*u**2,RV,.22)
    k=int(1.0*sr);u=np.arange(k)/sr;x=sum(np.sign(np.sin(2*np.pi*(f0*(1+.06*np.sin(u*43+f0)))*u)) for f0 in(277,293,415,440,622))/5;add(x*np.exp(-u*1.6)*np.minimum(1,u*200),LAST+.02,.20)
    o*=1-.45*np.clip(lp(np.abs(v),4800)/.05,0,1);o+=v;o[int((TEND-.38)*sr):]*=.0;f_=wave.open(OD+'mix.wav','wb');f_.setnchannels(1);f_.setsampwidth(2);f_.setframerate(sr);f_.writeframes((np.clip(o,-1,1)*32767).astype('<i2').tobytes());f_.close()
if __name__=='__main__':
    if CMD[0]=='info':print(int(TEND*30),TEND,[round(x,2) for x in S])
    elif CMD[0]=='st':
        ts=[float(x) for x in CMD[1:]] or [.8,S[1]-.5,S[1]+.7,S[2]+.7,S[3]+.7,S[4]+1.4,CD+1.3,S[6]+.8,RV+.7,LAST-.3,LAST+.25,LAST+.6];o=Image.new('RGB',(320*len(ts),569))
        for i,t in enumerate(ts):o.paste(Image.fromarray(frame(t)).resize((320,569),Image.LANCZOS),(i*320,0))
        o.save(OD+'sheet.jpg',quality=88)
    elif CMD[0]=='part':
        a,b=int(CMD[1]),int(CMD[2]);p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','18','-maxrate','12M','-bufsize','24M','-preset','fast','-pix_fmt','yuv420p',OD+f'p{a:05d}.mp4'],stdin=subprocess.PIPE)
        for i in range(a,min(b,int(TEND*30))):p.stdin.write(frame(i/30).tobytes())
        p.stdin.close();p.wait()
    else:sound()
