import sys,time;t0=time.time();exec(open('/home/user/sh/kit.py').read())
a=sys.argv[sys.argv.index('--')+1:];S,W,SAM,OUT=a[0],int(a[1]),int(a[2]),a[3]
k=Mesh();ROAD=[(-90,-34),(110,-26),(110,-17),(-90,-24)]
def lines_x(ys,x0,x1,z,p=1.2):
    for y in ys:k.box('line',x0,x1,y-.03,y+.03,z-.03,z)
if S=='box':   # black box hanging over a stone base
    k.box('stone',-38,30,7,58,0,4.0);k.box('conc',-38.1,30.1,6.9,58.1,0,.25)
    k.box('metal',-46,46,-2,64,4.0,11.5,bottom='wood',top='roof');k.box('trim',-46.12,46.12,-2.12,64.12,4.0,4.35,bottom='wood');k.box('trim',-46.12,46.12,-2.12,64.12,11.2,11.6)
    k.box('wood',-45.9,45.9,-1.9,64,3.94,3.99)
    lines_x((.2,3.4),-44,44,3.93);[k.box('line',32.6+i*4.2,32.66+i*4.2,-1,60,3.9,3.93) for i in range(3)]
    for y in(1.8,):
        for x in range(-40,46,8):area((x,y,3.8),(x,y,0),45,7,2)
    for y in range(6,60,9):area((39,y,3.8),(39,y,0),50,8,6)
    for i in range(9):k.box('door',-40+i*1.1,-39.6+i*1.1,-2.16,-2.1,5.6,9.8)
    k.box('steel',20,28,6.6,7,0,3.4);[door(k,x,6.6) for x in(22.6,25.4)]
    dvw(11,6.9,1.35,2.6);sign(38,-2.12,5.55,1.35);[updown(k,x,6.88,2.4,0,-1) for x in(3,18,-6,-16,-26)]
    bed(k,-36,2,4.6,6.8);bed(k,30.2,32,14,50);[post(k,x,-7) for x in(-20,-8,4,16,28,40)]
    walk=[(-48,-5),(50,-5),(50,66),(-48,66)];cam=((57,-24,1.75),(17,8,5.3));lens=24;out=lambda x,y:not(-60<x<62 and y<76)
elif S=='wedge':   # folded black blade with one corner lifted off the ground
    A,P,C=(6,0,0),(48,-13,11),(40,34,0);BL,TL=(-56,4,0),(-56,8,3.4);BR,TR=(44,66,0),(44,66,7);BB,TB=(-56,60,0),(-56,60,3.4);F=(-14,3.5,7.4);R=(-6,34,10.5)
    k.quad('metal',BL,A,F);k.quad('metal',BL,F,TL);k.quad('metal',A,P,F);k.quad('metal',C,BR,TR);k.quad('metal',C,TR,P);k.quad('wood',A,C,P)
    for q in((TL,F,R),(F,P,R),(P,TR,R),(TR,TB,R),(TB,TL,R)):k.quad('roof',*q)
    k.quad('metal',BR,BB,TB,TR);k.quad('metal',BB,BL,TL,TB)
    for p,q in((A,P),(P,C),(TL,F),(F,P),(P,TR)):k.beam('trim',p,q,.3,.3)
    pa,pp,pc=V(A),V(P),V(C)
    for t in(.2,.4,.6,.8):
        p=pa.lerp(pp,t);q=pc.lerp(pp,t);k.beam('line',p.lerp(q,.05)-V((.03,.03,.1)),p.lerp(q,.95)-V((.03,.03,.1)),.07,.04)
        m=p.lerp(q,.5);area(m-V((0,0,.4)),(m.x,m.y,0),130 if t<.7 else 220,5,5)
    nrm=(pc-pa).cross(pp-pa);H=lambda x,y:pa.z-((x-pa.x)*nrm.x+(y-pa.y)*nrm.y)/nrm.z
    def clip(x0,y0,x1,y1,n=14):
        for i in range(n):
            u,v=[(x0+(x1-x0)*t/n,y0+(y1-y0)*t/n) for t in(i,i+1)];h1,h2=max(0,H(*u)),max(0,H(*v))
            if h1+h2>.05:k.quad('stone',(*u,0),(*v,0),(*v,h2+.05),(*u,h1+.05))
    clip(8,3.5,38,3.5);clip(38,3.5,38,34)
    k.box('steel',29.5,36.5,3.2,3.5,0,3.2);[door(k,x,3.2) for x in(31.4,34.6)];dvw(24.6,3.4,1.5,2.0);[updown(k,x,3.38,2.4,0,-1) for x in(20,28.4)];[updown(k,38.12,y,2.4,1,0) for y in(8,14,20)]
    e=(V(A)*.62+V(F)*.38);sign(-3.2,.9,.9,1.05,math.atan2(-4,62));bed(k,-50,2,-1.2,1.6) if 0 else None
    bed(k,-52,-12,-1.6,.4);bed(k,41,43,10,30);[post(k,x,-9) for x in(-24,-12,0,12,24,36)]
    walk=[(-56,-3),(-4,-6),(52,-17),(56,40),(40,66),(-56,20)];cam=((58,-35,1.8),(17,3,4.6));lens=22;out=lambda x,y:not(-66<x<66 and y<76)
elif S=='canyon':   # two long walls with a deep lit cut between them
    k.box('stone',-52,-5,-6,62,0,9.6);k.box('trim',-52.1,-4.9,-6.1,62.1,9.6,9.95);k.box('stone',-5.9,-4.5,-20,-6,0,9.6);k.box('trim',-6,-4.4,-20.1,-6,9.6,9.95)
    k.box('metal',5,54,-1,62,0,7.4,top='roof');k.box('trim',4.9,54.1,-1.1,62.1,7.4,7.75)
    k.box('trim',-5,5,1,62,6.6,7.2);k.box('wood',-4.9,4.9,1.1,62,6.52,6.6);k.box('metal',-4.9,4.9,34,34.4,0,6.5)
    for i in range(9):
        y=3+i*3.6;k.box('line',-4.8,4.8,y-.04,y+.04,6.47,6.52);area((0,y,6.3),(0,y,0),70,8,.6)
        k.box('steel',-4.98,-4.7,y+1.5,y+2,0,6.52);k.box('steel',4.7,4.98,y+1.5,y+2,0,6.52)
    k.box('line',-4.99,-4.93,-19.5,34,.12,.18);k.box('line',4.93,4.99,-.8,34,.12,.18)
    k.box('glow',-2.6,2.6,33.94,33.98,2.9,3.0);[door(k,x,34) for x in(-1.5,1.5)]
    dvw(-5.2,-20.05,6.4,.72);sign(12,-1.02,1.5,1.5);[updown(k,x,-1.12,3,0,-1,150) for x in(20,29,38,47)];[updown(k,x,-6.12,3,0,-1,190) for x in(-12,-21,-30,-39)];[updown(k,-4.38,y,4.4,1,0,170) for y in(-16,-10)]
    k.box('trim',16,52,-1.2,-1,5.2,5.5);k.box('line',16,52,-1.24,-1.18,5.16,5.2)
    bed(k,7,52,-3.4,-1.4);bed(k,-50,-8,-8.6,-6.2);[post(k,x,y) for x,y in((7,-9),(7,-14),(7,-19),(-10,-14),(18,-9),(30,-9))]
    walk=[(-10,-21),(10,-21),(10,-5),(54,-5),(54,2),(-5,34),(-52,-6),(-52,-10),(-10,-10)];cam=((6.2,-38,1.8),(3.2,0,5));lens=24;out=lambda x,y:not(-66<x<66 and y<74)
elif S=='frame':   # giant black steel ribs carrying a hung hall
    k.box('stone',-44,44,0,60,0,3);k.box('metal',-44,44,.2,59.8,3,10.4,top='roof');k.box('trim',-44.1,44.1,.1,59.9,10.3,10.7)
    zt=14.2
    for i in range(8):
        x=-43+i*12.3
        k.beam('steel',(x,-9,0),(x,-3,zt),.75,.95);k.beam('steel',(x,69,0),(x,63,zt),.75,.95);k.beam('steel',(x,-3.3,zt),(x,63.3,zt),.75,1.3)
        k.beam('steel',(x,-7.6,3.6),(x,0,10.5),.35,.4);k.box('conc',x-.85,x+.85,-10,-8,0,.9)
        spot((x,-7.6,.9),(x,-3.6,12),420,38);spot((x+.0,-6.4,.3),(x,-.5,9),120,60)
    k.box('steel',-43,43.2,-3.3,-2.9,zt-.5,zt+.5);k.box('steel',-43,43.2,62.9,63.3,zt-.5,zt+.5)
    k.box('trim',-44,44,-3.2,.2,10.2,10.75);k.box('wood',-43.9,43.9,-3.1,.2,10.12,10.2);k.box('line',-43.5,43.5,-1.6,-1.52,10.07,10.12)
    for x in range(-40,44,8):area((x,-1.5,9.9),(x,-1.2,0),75,7,1.5)
    # tall recessed entrance between two ribs
    k.box('door',19.2,30.0,-.3,.21,0,9.4);k.box('wood',19.4,29.8,-.36,-.3,5.2,9.2);k.box('line',19.4,29.8,-.45,-.38,5.08,5.14);k.box('trim',18.9,19.3,-1.6,.2,0,9.7);k.box('trim',29.9,30.3,-1.6,.2,0,9.7);k.box('trim',18.9,30.3,-1.6,.2,9.4,9.8)
    [door(k,x,-.3) for x in(23,26.2)];area((24.6,-1.6,5),(24.6,-1,0),120,8,.6);area((24.6,-3,4.2),(24.6,0,8),90,8,.6)
    dvw(24.6,-.36,6.5,2.3);sign(36.9,.18,4.1,1.35);bed(k,-42,17,-2.2,-.2);bed(k,31,43,-2.2,-.2);[post(k,x,-13) for x in(-24,-12,0,12,24,36)]
    walk=[(-46,-11.5),(48,-11.5),(48,62),(-46,62)];cam=((38,-31,1.8),(19,0,6.4));lens=22;out=lambda x,y:not(-58<x<64 and y<82)
k.end();ground(cam,walk,ROAD);forest(out);world();fill();print('built',round(time.time()-t0));render(cam,OUT,lens,W,int(W*9/16),SAM);print('done',round(time.time()-t0))
