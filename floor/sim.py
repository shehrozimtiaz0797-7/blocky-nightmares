"""Falling floor: who survives? python sim.py SEED -> sim.json (positions of every person and tile for every picture). Nobody is chosen in advance: the seed only decides the order of the tiles."""
import json,math,random,sys
from collections import deque
FPS=24;N=6;SP=1.9;G=14.;P=48;COL=['BLUE','GREEN','YELLOW','PURPLE','ORANGE','PINK']
ROUND=[(2.6,7),(4.9,7),(7.0,7),(8.9,6),(10.7,4),(12.4,2),(13.9,1),(15.3,1)];WARN=.85;END=19.8
def run(seed,rec=True):
    R=random.Random(seed);cx=lambda i:(i-(N-1)/2)*SP;tiles={(i,j):dict(st=0,t=0) for i in range(N) for j in range(N)};cells=list(tiles)
    ppl=[];order=cells+R.sample(cells,P-len(cells));cols=[i%6 for i in range(P)];R.shuffle(cols)
    for k,c in enumerate(order):ppl.append(dict(x=cx(c[0])+R.uniform(-.5,.5),y=cx(c[1])+R.uniform(-.5,.5),z=0.,vx=0.,vy=0.,vz=0.,a=R.uniform(0,6.28),ph=R.uniform(0,6),col=cols[k],fall=None,tgt=None,wait=0,rest=R.uniform(0,2),nerve=R.uniform(.12,.86),v=R.uniform(2.0,3.2),sx=R.uniform(-5,5),sy=R.uniform(-5,5)))
    cell=lambda p:(round(p['x']/SP+(N-1)/2),round(p['y']/SP+(N-1)/2));alive_t=lambda c:c in tiles and tiles[c]['st']<2
    def conn(S):
        S=set(S)
        if not S:return True
        q=[next(iter(S))];seen={q[0]}
        while q:
            a=q.pop()
            for d in((1,0),(-1,0),(0,1),(0,-1)):
                b=(a[0]+d[0],a[1]+d[1])
                if b in S and b not in seen:seen.add(b);q.append(b)
        return len(seen)==len(S)
    F=[];ri=0;dt=1/FPS/4;hist=[]
    for f in range(int(END*FPS)):
        for sub in range(4):
            t=f/FPS+sub*dt
            if ri<len(ROUND) and t>=ROUND[ri][0]:
                S=[c for c in tiles if tiles[c]['st']==0];n=ROUND[ri][1]
                for _ in range(400):
                    X=R.sample(S,min(n,len(S)-1))
                    if conn(set(S)-set(X)):break
                for c in X:tiles[c].update(st=1,t=t)
                for p in ppl:
                    if p['fall'] is None:p['wait']=t+p['nerve']
                ri+=1
            for c,q in tiles.items():
                if q['st']==1 and t-q['t']>=WARN:q.update(st=2,t=t,r=(R.uniform(-1.6,1.6),R.uniform(-1.6,1.6)))
            for p in ppl:
                if p['fall'] is not None:
                    p['vz']-=G*dt;p['z']+=p['vz']*dt;p['x']+=p['vx']*dt;p['y']+=p['vy']*dt;continue
                c=cell(p);dng=c in tiles and tiles[c]['st']==1
                if dng and t>=p['wait'] and (p['tgt'] is None or tiles.get(p['tgt'],{'st':2})['st']!=0):
                    q=deque([(c,None)]);seen={c};hit=None
                    while q:
                        a,first=q.popleft()
                        if tiles[a]['st']==0:hit=first;goal=a;break
                        D=[(1,0),(-1,0),(0,1),(0,-1)];R.shuffle(D)
                        for d in D:
                            b=(a[0]+d[0],a[1]+d[1])
                            if b in tiles and b not in seen and alive_t(b):seen.add(b);q.append((b,first or b))
                    p['tgt']=hit;p['off']=(R.uniform(-.45,.45),R.uniform(-.45,.45))
                if p['tgt'] is not None:
                    gx,gy=cx(p['tgt'][0])+p['off'][0],cx(p['tgt'][1])+p['off'][1];dx,dy=gx-p['x'],gy-p['y'];L=math.hypot(dx,dy)
                    if L<.10 or (c==p['tgt'] and tiles[c]['st']==1):p['tgt']=None;wx=wy=0
                    else:wx,wy=dx/L*p['v'],dy/L*p['v']
                else:
                    wx=wy=0
                    if c in tiles and not dng:
                        hx,hy=cx(c[0])-p['x'],cx(c[1])-p['y']
                        if math.hypot(hx,hy)>.55:wx,wy=hx*1.6,hy*1.6
                for o in ppl:
                    if o is p or o['fall'] is not None:continue
                    dx,dy=p['x']-o['x'],p['y']-o['y'];L=math.hypot(dx,dy)
                    if 0<L<.50:k=(.50-L)*17;wx+=dx/L*k;wy+=dy/L*k
                p['vx']+=(wx-p['vx'])*min(1,dt*11);p['vy']+=(wy-p['vy'])*min(1,dt*11);p['x']+=p['vx']*dt;p['y']+=p['vy']*dt;s=math.hypot(p['vx'],p['vy']);p['ph']+=s*dt*5.2;p['s']=s
                if s>.5:
                    w=math.atan2(p['vx'],-p['vy']);d=(w-p['a']+math.pi)%(2*math.pi)-math.pi;p['a']+=d*min(1,dt*12)
                if not alive_t(cell(p)):p['fall']=t;p['vz']=.8
        al=sum(p['fall'] is None for p in ppl);hist.append(al)
        if rec:F.append(dict(p=[[round(p['x'],3),round(p['y'],3),round(p['z'],3),round(p['a'],3),round(p['ph'],3),round(min(1,p.get('s',0)/3),2),round(f/FPS-p['fall'],3) if p['fall'] is not None else -1] for p in ppl],t=[[c[0],c[1],q['st'],round(f/FPS-q['t'],3)] for c,q in tiles.items()],n=[sum(p['fall'] is None and p['col']==k for p in ppl) for k in range(6)]))
    return dict(seed=seed,cols=[p['col'] for p in ppl],spin=[[round(p['sx'],2),round(p['sy'],2)] for p in ppl],rot=[list(map(lambda v:round(v,2),q.get('r',(0,0)))) for q in tiles.values()],F=F),hist
if __name__=='__main__':
    if sys.argv[1]=='find':
        for s in range(int(sys.argv[2]),int(sys.argv[3])):
            _,h=run(s,False);k=[h[min(len(h)-1,int((a+WARN+.6)*FPS))] for a,_ in ROUND]
            if h[-1]==1 and 2<=k[-2]<=5 and 3<=k[-3]<=10 and k[0]>=36 and k[1]>=26 and k[2]>=16:print(s,k,h[-1])
    else:
        d,h=run(int(sys.argv[1]));json.dump(d,open('sim.json','w'),separators=(',',':'));print(len(d['F']),[h[int((a+WARN+.5)*FPS)] for a,_ in ROUND],COL[[k for k in range(6) if d['F'][-1]['n'][k]][0]] if h[-1]==1 else h[-1],[d['F'][int((a+WARN+.5)*FPS)]['n'] for a,_ in ROUND])
