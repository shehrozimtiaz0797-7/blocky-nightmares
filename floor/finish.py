"""python finish.py FRAMES_MP4 VOICES OUT.mp4 : words, score, sound. Everything follows sim.json."""
import json,math,os,subprocess,sys,wave
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
D=json.load(open('sim.json'));F=D['F'];FPS=24;N=len(F);T=N/FPS;W,H=1080,1920;P=len(D['cols']);NAMES=['BLUE','GREEN','YELLOW','PURPLE','ORANGE','PINK'];RGB=[(45,120,255),(40,205,80),(255,200,40),(160,85,255),(255,125,35),(255,95,165)]
al=[sum(f['n']) for f in F];win=[i for i in range(6) if F[-1]['n'][i]];WIN=win[0]
first=lambda k:next((i/FPS for i,a in enumerate(al) if a<=k),None)
over=next(i for i,a in enumerate(al) if a==al[-1])/FPS
def plan():
    'voice lines: name -> time'
    L=[('pick',.12),('now',1.32),('fall',2.75)];h=first(P//2)
    L+=[('half',h+.15)];s=first(6);n6=al[int(s*FPS)];L+=[('few%d'%n6,max(s+.15,h+1.9))];L+=[('win%d'%WIN,over+.35),('you',over+1.55)];return L
TXT={'pick':'Pick a color.','now':"Now don't look away.",'fall':'The floor is falling!','half':'Half of them are gone.','you':'Did you survive?',**{'few%d'%k:'Only %s left.'%w for k,w in {3:'three',4:'four',5:'five',6:'six'}.items()},**{'win%d'%i:'%s survives!'%n.capitalize() for i,n in enumerate(NAMES)}}
if sys.argv[1]=='plan':print(json.dumps([(k,t,TXT[k]) for k,t in plan()]));sys.exit()
FR,VD,OUT=sys.argv[1:4];PL=plan();FT={}
def fo(z):
    if z not in FT:FT[z]=ImageFont.truetype('NB.ttf',z)
    return FT[z]
back=lambda u:0 if u<=0 else 1 if u>=1 else 1+2.7*(u-1)**3+1.7*(u-1)**2
def txt(d,x,y,s,z,c,st=10):d.text((x,y),s,font=fo(int(z)),fill=c,anchor='mm',stroke_width=st,stroke_fill=(10,10,24,255))
def over_(im,t,i):
    o=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(o);n=F[i]['n'];a=al[i];chg=next((k for k in range(1,9) if i-k>=0 and al[i-k]!=a),9)
    d.rounded_rectangle((60,150,1020,330),44,fill=(8,10,26,175))
    for k in range(6):
        x=140+k*160;c=RGB[k];dead=n[k]==0;cg=next((q for q in range(1,8) if i-q>=0 and F[i-q]['n'][k]!=n[k]),8);r=40+(8-cg)*1.6;q=(70,74,92) if dead else c;d.ellipse((x-r,206-r,x+r,206+r),fill=(*q,255))
        for e in(-1,1):
            if dead:
                for s in(-1,1):d.line((x+e*15-7,200-7*s,x+e*15+7,200+7*s),fill=(20,22,34,255),width=5)
            else:d.ellipse((x+e*14-6,192,x+e*14+6,212),fill=(10,10,18,255))
        txt(d,x,284,str(n[k]),54,(110,114,130,255) if dead else (255,255,255,255),0)
    if t<over:z=92+(9-chg)*3;txt(d,540,412,'ALIVE %d'%a,z,(130,255,160,255) if a>P//2 else (255,211,77,255) if a>6 else (255,95,80,255))
    cur=[x for x in PL if x[1]-.05<=t];k,t0=cur[-1] if cur else (None,0)
    if k and t-t0<(9 if k=='you' else 1.15 if k=='pick' else 2.1):
        s=TXT[k].upper() if k[:3]=='win' else TXT[k];z=back((t-t0+.05)/.22);c=(255,255,255,255) if k not in('you',) else (255,211,77,255);c=(*RGB[WIN],255) if k[:3]=='win' else c;y=1470;L=ImageDraw.Draw(o).textlength(s,font=fo(118));m=min(118,118*950/L)*z
        if m>8:txt(d,540,y,s,m,c,14)
    if k=='you' and t-t0>1.1:txt(d,540,1610,'Comment your color 👇'.replace(' 👇',''),64*back((t-t0-1.1)/.25) or 1,(255,255,255,255),10)
    b=np.asarray(o).astype(np.float32);A=b[...,3:]/255;return im*(1-A)+b[...,:3]*A
def sound():
    sr=48000;n=int(T*sr);v=np.zeros(n);m=np.zeros(n);f=np.zeros(n);r=np.random.default_rng(3);U=lambda s:np.arange(int(s*sr))/sr;PI=np.pi
    def add(d,x,t,g=1):a=max(0,int(t*sr));x=x[:max(0,n-a)];d[a:a+len(x)]+=x*g
    lp=lambda x,k:np.convolve(x,np.hanning(k)/np.hanning(k).sum(),'same')
    for k,t in PL:
        x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'{VD}/{k}.mp3','-af','highpass=f=80,acompressor=ratio=3:threshold=0.1','-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,np.float32).astype(float);add(v,x*.175/np.sqrt((x[np.abs(x)>.02]**2).mean()),t)
    # beat, gets faster and higher with every round
    t=.05;k=0;ch=[45,45,48,43]
    while t<over-.1:
        p=t/over;bt=.36-.15*p;c=ch[(k//8)%4]+(0 if p<.6 else 2);u=U(.22);add(m,np.sin(2*PI*(50*u+5*(1-np.exp(-u*30))))*np.exp(-u*13),t,.34 if k%2==0 else .0)
        x=r.standard_normal(int(.05*sr));add(m,(x-lp(x,7))*np.exp(-U(.05)*90),t,.035+.03*(k%2));q=440*2**((c-69)/12);u=U(bt*.95);add(m,np.tanh(2.2*np.sin(2*PI*q*u)+.8*np.sin(4*PI*q*u))*np.exp(-u*5)*np.minimum(1,u*200),t,.060)
        if k%4==2:
            for h in(12,15,19):q2=q*2**(h/12)*2;u=U(.3);add(m,np.sin(2*PI*q2*u)*np.exp(-u*9),t,.016)
        t+=bt;k+=1
    R=sorted({round(i/FPS,2) for i in range(1,N) if any(a[2]==1 and b[2]==0 for a,b in zip(F[i]['t'],F[i-1]['t']))});E=sorted({round(i/FPS,2) for i in range(1,N) if any(a[2]==2 and b[2]==1 for a,b in zip(F[i]['t'],F[i-1]['t']))})
    for t in R:
        for q in range(3):u=U(.10);add(f,np.sign(np.sin(2*PI*880*u))*np.exp(-u*18),t+q*.24,.045)
    for t in E:
        u=U(.9);x=lp(r.standard_normal(len(u)),90);add(f,(np.sin(2*PI*(44*u+9*(1-np.exp(-u*12))))+x/x.std()*.5)*np.exp(-u*5),t,.26);x=r.standard_normal(int(.14*sr));add(f,lp(x,5)*np.exp(-U(.14)*34),t,.20)
    for i in range(1,N):
        for a,b,c,sp in zip(F[i]['p'],F[i-1]['p'],D['cols'],D['spin']):
            if a[6]>=0 and b[6]<0:L=.55;u=U(L);h=780+c*70+abs(sp[0])*40;add(f,np.sin(2*PI*(h*u-h*.42*u*u/L)+2.2*np.sin(2*PI*11*u))*np.sin(PI*np.minimum(1,u/L*1.15)**.6)*np.exp(-u*2.2),i/FPS+.05,.022)
    for h,q in((0,523.3),(.10,659.3),(.20,784),(.32,1046.5)):u=U(1.5);add(f,(np.sin(2*PI*q*u)+.4*np.sin(4*PI*q*u)*np.exp(-u*5))*np.exp(-u*2.6)*np.minimum(1,u*300),over+.28+h,.075)
    g=lp((np.abs(v)>.02).astype(float),9600);m*=1-.45*np.clip(g*1.5,0,1);f*=1-.3*np.clip(g*1.5,0,1);x=np.tanh((v*1.3+m+f)*1.1);x[-int(.2*sr):]*=np.linspace(1,0,int(.2*sr));print('RESULT voice over music dB',round(20*np.log10(np.sqrt((v[np.abs(v)>.01]**2).mean())/np.sqrt((m**2).mean())),1))
    w=wave.open('raw.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(x,-1,1)*32000).astype('<i2').tobytes());w.close();subprocess.run('ffmpeg -v error -y -i raw.wav -af loudnorm=I=-14:TP=-1.2:LRA=9 -ar 48000 -ac 2 mix.wav',shell=True,check=True)
sound();rd=subprocess.Popen(['ffmpeg','-v','error','-i',FR,'-vf',f'scale={W}:{H}:flags=lanczos,unsharp=5:5:.4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE);wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','mix.wav','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',OUT],stdin=subprocess.PIPE);i=0
while 1:
    b=rd.stdout.read(W*H*3)
    if len(b)<W*H*3 or i>=N:break
    im=np.frombuffer(b,np.uint8).reshape(H,W,3).astype(np.float32);wr.stdin.write(np.clip(over_(im,i/FPS,i),0,255).astype(np.uint8).tobytes());i+=1
wr.stdin.close();wr.wait();print('RESULT frames',i,'of',N,'| winner',NAMES[WIN],'| seconds',round(T,1));sys.exit(0 if i==N else 1)
