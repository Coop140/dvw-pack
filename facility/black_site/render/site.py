# The whole Black Site from site.json (made from spec.js). x = east, y = north (-z of the plan), metres.
import sys,time,json;t0=time.time();exec(open('/home/user/sh/kit.py').read())
a=sys.argv[sys.argv.index('--')+1:];VIEW,W,SAM,OUT=a[0],int(a[1]),int(a[2]),a[3]
J=json.load(open('/home/user/sh/site.json'));B,SITE=J['B'],J['SITE'];R90=math.pi/2
exec(open('/home/user/sh/parts.py').read())
Tm=Matrix.Translation;Rz=lambda a:Matrix.Rotation(a,4,'Z')
CAMS={ # camera, look-at (plan metres), lens, buildings shown in full detail
 'site':((-70,525,185),(150,212,0),24,'*'),'lot':((136,238,92),(136,84,0),24,'*'),
 'train':((112,277,1.8),(72,240,3.4),22,'train'),'mod':((160,247,1.8),(204,214,3.2),23,'mod'),'canopy':((190,331,1.8),(226,300,3.4),23,'canopy'),
 'cutaway':((196,337,27),(228,301,0),27,'canopy'),'arch':((188,372,1.8),(222,349,4.4),22,'arch'),'frame':((197,419,1.8),(226,394,4),24,'frame'),'consul':((54,88,1.8),(70,58,3.6),23,'consul'),
 'station':((44,85,1.8),(76,107,2.8),22,'station'),'row':((213,89,1.8),(192,109,3.3),23,'row'),'raid':((226,92,10),(195,48,1),24,'raid house shop guest cells gatehut'),'fuel':((253,90,1.8),(236,114,3),24,'fuel')}
c0,c1,LENS,NEAR=CAMS[VIEW];WIDE=NEAR=='*';cam=((c0[0],-c0[1],c0[2]),(c1[0],-c1[1],c1[2]));tgt=V(cam[1])
LIGHTS=lambda p,big:big if WIDE else (V(p)-tgt).length<48
near=lambda i:not WIDE and i in NEAR.split()
def at(b,w=None):
    m=Tm((b['at'][0],-b['at'][1],0))@Rz(math.radians(b['turn']))@Tm((-b['w']/2,-b['d']/2,0))
    return (Tm((SITE['raid']['at'][0],-SITE['raid']['at'][1],0))@m) if b['in'] else m
def begin(m,far):
    global XF,FAR;XF=m;FAR=far
def outdoors(b,f=0):   # outside doors by face: front, back, left, right -> distance along that face
    w,d=b['w'],b['d'];r={'f':[],'b':[],'l':[],'r':[]}
    for o in b['floors'][f]['D']:
        if not o['out']:continue
        if o['ax']=='z':
            if abs(o['z']-d)<.1:r['f'].append((o['x'],o['w']))
            elif abs(o['z'])<.1:r['b'].append((w-o['x'],o['w']))
        else:
            if abs(o['x'])<.1:r['l'].append((o['z'],o['w']))
            elif abs(o['x']-w)<.1:r['r'].append((d-o['z'],o['w']))
    return r
def faces(w,d):return{'f':(Matrix.Identity(4),w),'b':(Tm((w,d,0))@Rz(math.pi),w),'l':(Tm((0,d,0))@Rz(-R90),d),'r':(Tm((w,0,0))@Rz(R90),d)}
def exdoor(x,w,wide=1):
    if w>1.5:
        k.box('steel',x-w/2-.12,x+w/2+.12,-.12,.02,0,3.1)
        if w>=4:k.box('trim',x-w/2,x+w/2,-.15,-.1,.03,2.95);[k.box('steel',x-w/2,x+w/2,-.17,-.14,.4+i*.42,.43+i*.42) for i in range(6)]
        else:k.box('glass',x-w/2,x+w/2,-.14,-.1,.1,2.4)
        return
    door(k,x,-.02);k.box('trim',x-1.1,x+1.1,-1.35,0,2.7,2.88);k.box('wood',x-1.05,x+1.05,-1.3,0,2.67,2.7);k.box('line',x-.7,x+.7,-.75,-.69,2.63,2.67);area((x,-.75,2.55),(x,-.75,0),28,1.4,.3)
def dress(b,h,base,win_z=None,ww=2.6,wh=1.1,bay=8.5,floors=((0),),skip=(),sill2=None,piers=False,lights=True,only=None):
    global XF,k
    k.end();m0=XF;od=outdoors(b)
    for f,(m,L) in faces(b['w'],b['d']).items():
        if f in skip or(only and f not in only):continue
        XF=m0@m;k=Mesh();ds=od[f];clear=lambda x,g:all(abs(x-u)>g+w/2 for u,w in ds)
        for u,w in ds:exdoor(u,w)
        n=max(1,round(L/bay));s=L/n
        for i in range(n):
            c=(i+.5)*s
            if win_z is not None and (win_z>2.4 or clear(c,ww/2+.8)):win(c,0,win_z,ww,wh,n=3 if ww>2 else 2)
            if sill2 is not None:win(c,0,sill2,ww,wh,n=3 if ww>2 else 2)
            if i and piers and clear(i*s,1.5):
                k.box('stone',i*s-.6,i*s+.6,-.38,0,.2,h-.34);k.box('conc',i*s-.7,i*s+.7,-.46,0,0,.2);k.box('trim',i*s-.68,i*s+.68,-.46,.1,h-.36,h+.08)
            if i and lights and clear(i*s,1.0):wlight(i*s,-.52 if piers and clear(i*s,1.5) else -.14,2.4,e=90)
        for u in(.7,L-.7):
            if clear(u,.8):spout(u,0,h)
        k.end()
    XF=m0;k=Mesh()
def gable(x0,x1,y0,y1,h,rise,over=.7,wall='metal',under='wood',t=.22):
    ym=(y0+y1)/2;e=rise*over/((y1-y0)/2);a,b,c,d=x0-over,x1+over,y0-over,y1+over
    k.quad('roof',(a,c,h-e+t),(b,c,h-e+t),(b,ym,h+rise+t),(a,ym,h+rise+t));k.quad('roof',(b,d,h-e+t),(a,d,h-e+t),(a,ym,h+rise+t),(b,ym,h+rise+t))
    k.quad(under,(a,c,h-e),(a,ym,h+rise),(b,ym,h+rise),(b,c,h-e));k.quad(under,(b,d,h-e),(b,ym,h+rise),(a,ym,h+rise),(a,d,h-e))
    for x in(a,b):k.beam('trim',(x,c,h-e+t/2),(x,ym,h+rise+t/2),.14,t+.12);k.beam('trim',(x,ym,h+rise+t/2),(x,d,h-e+t/2),.14,t+.12)
    for y in(c,d):k.beam('trim',(a,y,h-e+t/2),(b,y,h-e+t/2),.16,t+.12)
    if wall:
        k.quad(wall,(x0,y1,h),(x0,y0,h),(x0,ym,h+rise));k.quad(wall,(x1,y0,h),(x1,y1,h),(x1,ym,h+rise))
def entry(x,w,label,num,hs=6.85):   # the same stone entrance and covered walk as the Test House
    e0,e1=x-w/2,x+w/2
    k.box('stone',e0,e1,-2.6,1,.2,hs);k.box('conc',e0-.09,e1+.09,-2.69,1,0,.2);k.box('memb',e0,e1,-2.6,1,hs-.4,hs-.3);cap(e0,e1,-2.6,1,hs+.35)
    cz=3.35;k.box('trim',e0-1.2,e1+1.2,-7.4,-2.6,cz,cz+.42);k.box('wood',e0-1.1,e1+1.1,-7.3,-2.6,cz-.05,cz)
    for u in(e0-.6,x-2.1,x+2.1,e1+.6):k.box('conc',u-.32,u+.32,-7.12,-6.48,0,.55);k.box('steel',u-.13,u+.13,-6.93,-6.67,.55,cz-.05);k.box('steel',u-.1,u+.1,-7.2,-2.6,cz-.27,cz-.05)
    for y in(-6.0,-4.0):
        k.box('line',e0,e1,y-.03,y+.03,cz-.09,cz-.05);[area((u,y,cz-.15),(u,y,0),42,3,.5) for u in(x-w*.32,x,x+w*.32)]
    k.box('steel',x-2.6,x+2.6,-2.78,-2.55,.03,2.95);k.box('glass',x-2.5,x-.75,-2.8,-2.78,.25,2.8);k.box('glass',x+.75,x+2.5,-2.8,-2.78,.25,2.8);k.box('glass',x-.65,x+.65,-2.8,-2.78,2.42,2.8);door(k,x,-2.74)
    for u in(e0+.6,e1-.6):wlight(u,-2.75,2.0)
    text(label,.95,(x,-2.72,5.15),(R90,0,0));k.quad('orange',(x-1.6,-2.66,4.85),(x+1.6,-2.66,4.85),(x+1.6,-2.66,4.92),(x-1.6,-2.66,4.92))
def number(n,x,y,z,s):
    text('%02d'%n,s,(x,y-.03,z),(R90,0,0));k.quad('orange',(x-.5*s,y-.03,z-.2*s),(x+.5*s,y-.03,z-.2*s),(x+.5*s,y-.03,z-.15*s),(x-.5*s,y-.03,z-.15*s))
def cwall(x0,x1,y0,y1,z0,z1):k.box('cw',x0,x1,y0,y1,z0,z1)
def inside(f,d,mat,h,z=0,ox=0,oy=0,ext=True,capm='trim',shut=.25,shell=False):   # inside walls with real door openings
    T=.2
    def seg(ax,c,a,b,z0,z1,m):
        if b-a<.01 or(cur[0] and m==mat):return
        if cur[0]:T=.36
        else:T=.2
        if ax=='x':k.box(m,ox+c-T/2,ox+c+T/2,oy+d-b,oy+d-a,z0,z1)
        else:k.box(m,ox+a,ox+b,oy+d-c-T/2,oy+d-c+T/2,z0,z1)
    cur=[False]
    for w in f['W']:
        cur[0]=w['ext'] and shell
        if w['ext'] and not ext:continue
        p=w['a']-T/2;top=z+h
        if w['ext'] and shell:   # concrete outside, plywood lining inside
            S=w['side'];run=[];c0_=w['a']-T/2
            for o in sorted(w['o'],key=lambda o:o['t']):run.append((c0_,o['t']-o['w']/2,z));run.append((o['t']-o['w']/2,o['t']+o['w']/2,z+(2.2 if o['w']<=1.01 else h-.4)));c0_=o['t']+o['w']/2
            run.append((c0_,w['b']+T/2,z))
            for a,b,zz in run:
                if b-a<.02:continue
                for m,u,v,hh in(('cw',.02,.24,h+.22),('ply',-.03,.02,h)):
                    u,v=(u,v) if S>0 else(-v,-u);C=w['c']
                    if w['ax']=='x':k.box(m,ox+C+u,ox+C+v,oy+d-b-(.2 if m=='cw' and b==w['b']+T/2 else 0),oy+d-a+(.2 if m=='cw' and a==w['a']-T/2 else 0),zz,z+hh)
                    else:k.box(m,ox+a,ox+b,oy+d-C-v,oy+d-C-u,zz,z+hh)
        for o in sorted(w['o'],key=lambda o:o['t']):
            a,b=o['t']-o['w']/2,o['t']+o['w']/2;seg(w['ax'],w['c'],p,a,z,top,mat)
            if o['w']<=1.01:
                seg(w['ax'],w['c'],a-.06,a,z,z+2.2,'steel');seg(w['ax'],w['c'],b,b+.06,z,z+2.2,'steel');seg(w['ax'],w['c'],a,b,z+2.12,top,mat)
                X,Y=(ox+w['c'],oy+d-o['t']) if w['ax']=='x' else(ox+o['t'],oy+d-w['c'])
                if random.random()<shut:k.box('door',*((X-.03,X+.03,Y-.5,Y+.5) if w['ax']=='x' else(X-.5,X+.5,Y-.03,Y+.03)),z+.02,z+2.12)
                else:k.box('door',*((X,X+.95,Y+.47,Y+.52) if w['ax']=='x' else(X+.47,X+.52,Y,Y+.95)),z+.02,z+2.12)
            elif o['w']<4:seg(w['ax'],w['c'],a,b,top-.4,top,mat)
            p=b
        seg(w['ax'],w['c'],p,w['b']+T/2,z,top,mat)
def target(x,y,z=0,a=0):
    c,s=math.cos(a),math.sin(a);k.box('steel',x-.25,x+.25,y-.2,y+.2,z,z+.05);k.box('steel',x-.03,x+.03,y-.03,y+.03,z,z+.8)
    P=lambda u,h:(x+u*c,y+u*s,z+h)
    k.quad('white',P(-.23,.8),P(.23,.8),P(.23,1.45),P(-.23,1.45));k.quad('white',P(-.1,1.45),P(.1,1.45),P(.1,1.68),P(-.1,1.68));k.quad('tgt',*[(q[0]+s*.01,q[1]-c*.01,q[2]) for q in(P(-.1,1.0),P(.1,1.0),P(.1,1.28),P(-.1,1.28))])
def cols(w,d,ny,h,inset=.5,conc=True,nx=None):
    nx=nx or max(1,round(w/9));P=[]
    for i in range(nx+1):
        for j in range(ny+1):
            x,y=inset+(w-2*inset)*i/nx,inset+(d-2*inset)*j/ny;P.append((x,y,j))
            k.box('conc',x-.36,x+.36,y-.36,y+.36,0,.6)
            if conc:k.box('steel',x-.15,x+.15,y-.15,y+.15,.6,h);k.box('steel',x-.24,x+.24,y-.24,y+.24,.6,.64)
    return P
def panelstand(x,y):   # start panel with its orange start line
    k.box('trim',x-.75,x+.75,y-.08,y+.08,.35,2.4);k.box('steel',x-.85,x+.85,y-.25,y+.25,0,.35);k.box('white',x-.6,x+.6,y-.1,y-.08,1.35,1.95);k.box('orange',x-.6,x+.6,y-.1,y-.08,.95,1.15);text('PICK A RUN',.24,(x,y-.09,2.08),(R90,0,0),ex=.004);k.box('orange',x-1.5,x+1.5,y-2.3,y-2.2,.05,.07)
def roofline(x0,x1,ys,z,n=4,e=70):
    for y in ys:
        k.box('line',x0,x1,y-.03,y+.03,z-.05,z)
        for i in range(n):area((x0+(x1-x0)*(i+.5)/n,y,z-.12),(x0+(x1-x0)*(i+.5)/n,y,0),e,(x1-x0)/n*.8,.4)
def slabpad(w,d,m=2.5):k.box('conc',-m,w+m,-m,d+m,-.1,.02);k.quad('slab',(-m,-m,.035),(w+m,-m,.035),(w+m,d+m,.035),(-m,d+m,.035))
# ---- the buildings
def b_test(b):
    global XF;XF=XF@Tm((52,0,0));slab=Mesh();slab.quad('slab',(-53,-9,.03),(53,-9,.03),(53,-1,.03),(-53,-1,.03));slab.end();test()
def b_train(b):
    w,d=b['w'],b['d'];body(0,w,0,d,5.2,1.25);gable(0,w,0,d,5.2,5.2,.8);dress(b,5.2,1.25,skip=('f',),bay=11)
    global k
    k=Mesh();n=8
    for i in range(1,n+1):
        x=i*9.6;k.box('stone',x-.7,x+.7,-.42,0,.2,4.7);k.box('conc',x-.8,x+.8,-.5,0,0,.2);wlight(x,-.56,2.5)
        if i<n:win(x+4.8,0,3.3,4.4,.9,n=4)
    entry(88-1.2,8.2,'NIGHT HOUSE',2);number(2,4.4,0,2.2,2.2);bed(k,1,81,-2.7,-.7)
    k.quad('slab',(-1,-9,.03),(w+1,-9,.03),(w+1,0,.03),(-1,0,.03));[post(k,x,-8) for x in range(6,80,10)]
def b_mod(b):
    w,d=b['w'],b['d'];slabpad(w,d);P=cols(w,d,1,6.3);k.box('trim',-1.4,w+1.4,-1.4,d+1.4,6.75,7.35,bottom='wood',top='memb');k.box('wood',-1.3,w+1.3,-1.3,d+1.3,6.7,6.75)
    for x,y,j in P:
        if j==0:k.box('steel',x-.16,x+.16,.2,d-.2,6.05,6.68)
    for y in(.5,d-.5):k.box('steel',0,w,y-.14,y+.14,6.2,6.68)
    roofline(2,w-2,(5,14,23,32,39),6.68,5,110);
    # concrete ring around the moving plywood, 3 m gaps on all four sides
    X0,X1,Y0,Y1=10,60,8,39
    for a,b_ in((X0,33.5),(36.5,X1)):cwall(a,b_,Y0-.12,Y0+.12,0,3);cwall(a,b_,Y1-.12,Y1+.12,0,3)
    for a,b_ in((Y0,22),(25,Y1)):cwall(X0-.12,X0+.12,a+.12 if a==Y0 else a,b_-.12 if b_==Y1 else b_,0,3);cwall(X1-.12,X1+.12,a+.12 if a==Y0 else a,b_-.12 if b_==Y1 else b_,0,3)
    f=J['L'];inside(f,22,'ply',2.44,0,f['off'][0],d-f['off'][1]-22)
    for x,y in((25,20),(36,28),(45,16),(49,26),(24,14)):target(x,y,0,random.uniform(-.5,.5))
    for i in range(5):k.box('ply',64+i*.25,64.12+i*.25,30,34,.04,2.44)
    panelstand(28,2.6);number(3,w-7,-1.4,6.82,.42)
def b_canopy(b):
    w,d=b['w'],b['d'];slabpad(w,d)
    if VIEW=='cutaway':
        for y in(4,12,20,28):[area((w*(i+.5)/4,y,5.5),(w*(i+.5)/4,y,0),85,w/5,.5) for i in range(4)]
        inside(b['floors'][0],d,'ply',2.8,shell=True,shut=0);[target(x,y,0,random.uniform(-.6,.6)) for x,y in((12,26),(26,24),(38,8),(38,18),(27,10),(11,9))];panelstand(30,2.4);return
    P=cols(w,d,1,5.1);gable(0,w,0,d,5.6,5,1.2,None);n=round(w/9)
    for i in range(n+1):
        x=.5+(w-1)*i/n;k.box('steel',x-.13,x+.13,.4,d-.4,5.0,5.35);k.box('steel',x-.1,x+.1,d/2-.1,d/2+.1,5.3,10.3)
        for s in(-1,1):
            k.beam('steel',(x,d/2+s*(d/2+.6),5.42),(x,d/2,10.42),.2,.34)
            for q in(.33,.66):y=d/2+s*d/2*q;zt=5.6+5*(1-q)-.15;k.beam('steel',(x,y,5.2),(x,y,zt),.12,.12);k.beam('steel',(x,y,5.2),(x,d/2+s*d/2*(q-.33),5.6+5*(1-q+.33)-.2),.1,.1)
    for y in(.5,d-.5):k.box('steel',0,w,y-.12,y+.12,5.0,5.4)
    roofline(2,w-2,(4,12,24,32),4.98,4,95);inside(b['floors'][0],d,'ply',2.8,shell=True)
    for x,y in((12,26),(26,24),(38,8),(38,18),(27,10),(11,9),(47,7)):target(x,y,0,random.uniform(-.6,.6))
    panelstand(30,2.4);number(4,w/2,-1.36,4.98,.5) if 0 else None
def b_arch(b):
    w,d=b['w'],b['d'];slabpad(w,d);H=10.4;N=28
    P=lambda t,r=0:(d/2-(d/2+r)*math.cos(math.pi*t),.9+(H-.9+r)*math.sin(math.pi*t)**.86)
    for i in range(N):
        (y0,z0),(y1,z1)=P(i/N,.18),P((i+1)/N,.18);k.quad('roof',(0,y0,z0),(w,y0,z0),(w,y1,z1),(0,y1,z1))
        (y0,z0),(y1,z1)=P(i/N),P((i+1)/N);k.quad('wood',(w,y0,z0),(0,y0,z0),(0,y1,z1),(w,y1,z1))
        for j in range(7):
            x=(w-.3)*j/6+.15;ed=j in(0,6);k.beam('trim' if ed else 'steel',(x,*P(i/N,.05 if ed else -.18)),(x,*P((i+1)/N,.05 if ed else -.18)),.36 if ed else .26,.5 if ed else .36)
    for y in(0,d):k.box('stone',0,w,y-.35,y+.35,0,1.2);k.box('conc',-.05,w+.05,y-.42,y+.42,1.2,1.32)
    for t in(.2,.36,.64,.8):
        y,z=P(t,-.25);k.box('line',1,w-1,y-.03,y+.03,z-.06,z);[area((w*(i+.5)/4,y,z-.15),(w*(i+.5)/4,y,0),190,w/5,.5) for i in range(4)]
    inside(b['floors'][0],d,'ply',2.8,shell=True);panelstand(5,2.6) if 0 else None
    for x,y in((27,14),(27,22),(12,20),(35,8)):target(x,y,0,-R90)
def b_frame(b):
    w,d=b['w'],b['d'];slabpad(w,d);nx,ny=4,2
    for i in range(nx+1):
        for j in range(ny+1):x,y=.5+(w-1)*i/nx,.5+(d-1)*j/ny;k.box('conc',x-.28,x+.28,y-.28,y+.28,0,7.2)
    f=b['floors'];st=f[0]['stairs'][0];sx,sy=st[0]-.1,d-st[1]
    # upper floor leaves the stair opening clear
    x0,x1,y0,y1=sx,sx+2.6,sy-4.9,sy
    for q in((-.3,x0,-.3,d+.3),(x1,w+.3,-.3,d+.3),(x0,x1,-.3,y0),(x0,x1,y1,d+.3)):k.box('conc',*q,3.25,3.6)
    for i in range(20):k.box('conc',sx+.2,sx+1.5,sy-.3-(20-i)*.23,sy-.07-(20-i)*.23,max(0,i*.18-.12),(i+1)*.18)
    k.box('trim',-1.2,w+1.2,-1.2,d+1.2,7.25,7.8,bottom='wood',top='memb');k.box('wood',-1.1,w+1.1,-1.1,d+1.1,7.2,7.25)
    inside(f[0],d,'ply',3.2,0,ext=False);inside(f[1],d,'ply',2.9,3.6,ext=False)
    # concrete outside: waist-high wall with full-height piers, open above so you can be shot at from outside
    for z,h,gaps in((0,3.25,{'f':(13,16),'l':(d-7.5,d-4.5),'r':(d-7.5,d-4.5)}),(3.6,3.6,{})):
        for s_ in'fblr':
            Ln=w if s_ in'fb' else d;g=gaps.get(s_);P_=[(0,Ln,1.1)] if not g else[(0,g[0],1.1),(g[1],Ln,1.1)]
            n_=4 if s_ in'fb' else 2;P_+=[(max(0,.5+(Ln-1)*i/n_-.8),min(Ln,.5+(Ln-1)*i/n_+.8),h) for i in range(n_+1)]
            for a,b_,hh in P_:
                lo=1.1 if hh>1.2 else 0
                if s_=='f':cwall(a,b_,-.12,.1,z+lo,z+hh)
                elif s_=='b':cwall(a,b_,d-.1,d+.12,z+lo,z+hh)
                elif s_=='l':cwall(-.11,.1,a,b_,z+lo,z+hh-.004)
                else:cwall(w-.1,w+.11,a,b_,z+lo,z+hh-.004)
    roofline(1.5,w-1.5,(3,9,15,21),7.18,3,60);roofline(1.5,w-1.5,(3,9),3.24,3,55)
    for x,y,z in((5,4,0),(18,4,3.6),(30,5,3.6),(31,5,0),(6,5,3.6),(8,17,0)):target(x,y,z,random.uniform(-.5,.5))
    for x,y,z in((4,7,0),(29,8,0),(17,8,3.6)):k.box('ply',x,x+1.4,y,y+.12,z,z+1.5)
    panelstand(6,-3.2)
def b_consul(b):
    w,d=b['w'],b['d'];k.box('stone',0,w,0,d,.2,3.3);k.box('conc',-.09,w+.09,-.09,d+.09,0,.2);k.box('conc',-.12,w+.12,-.12,d+.12,3.3,3.5);k.box('plaster',.02,w-.02,.02,d-.02,3.5,7.0);k.box('memb',0,w,0,d,6.7,6.8);cap(0,w,0,d,7.3);dress(b,7.3,3.3,win_z=1.0,ww=1.5,wh=1.6,bay=5.6,sill2=4.5)
    x=17;k.box('trim',x-3.4,x+3.4,-3.6,0,3.0,3.4);k.box('wood',x-3.3,x+3.3,-3.5,0,2.96,3.0);[k.box('stone',u-.35,u+.35,-3.3,-2.6,0,2.95) for u in(x-2.8,x+2.8)];roofline(x-2.6,x+2.6,(-1.8,),2.96,1,60);text('CONSULATE',.42,(x,-3.63,3.03),(R90,0,0),ex=.02);unit(9,14,6.8);unit(22,16,6.8)
    # fenced yard
    X0,X1,Y0,Y1=w/2-26,w/2+26,d/2-27,d/2+27
    for a,b2,c,e in((X0,X1,Y1-.3,Y1),(X0,X0+.3,Y0,Y1),(X1-.3,X1,Y0,Y1),(X0,w/2-3,Y0,Y0+.3),(w/2+3,X1,Y0,Y0+.3)):
        k.box('stone',a,b2,c,e,0,.9);k.box('conc',a-.04,b2+.04,c-.04,e+.04,.9,1.0);lg=b2-a>1;L=(b2-a) if lg else(e-c)
        for z in(1.2,2.7):k.box('steel',a,b2,c+.12 if lg else c,e-.12 if lg else e,z,z+.05) if lg else k.box('steel',a+.12,b2-.12,c,e,z,z+.05)
        s=.16 if not FAR else 1
        for i in range(int(L/s)):
            u=(a if lg else c)+i*s;k.box('steel',*((u,u+.025,c+.13,c+.155) if lg else(a+.13,a+.155,u,u+.025)),1,2.85)
    for u in(-3.4,3.4):k.box('stone',w/2+u-.45,w/2+u+.45,Y0-.3,Y0+.6,0,3.1);k.box('conc',w/2+u-.52,w/2+u+.52,Y0-.37,Y0+.67,3.1,3.25)
    k.box('stone',w/2+5.4,w/2+8.4,Y0+2,Y0+5,0,1.1);k.box('glass',w/2+5.5,w/2+8.3,Y0+2.1,Y0+4.9,1.1,2.4);k.box('trim',w/2+5,w/2+8.8,Y0+1.6,Y0+5.4,2.4,2.7);k.quad('slab',(w/2-3,Y0,.03),(w/2+3,Y0,.03),(w/2+3,0,.03),(w/2-3,0,.03));bed(k,1,12.5,-1.8,-.4);bed(k,21.5,33,-1.8,-.4)
def b_station(b):
    global k
    w,d=b['w'],b['d'];body(0,w,0,12,4.9,.9);body(0,w,22,36,4.9,.9);k.box('metal',0,w,12,22,0,7.4);k.box('memb',0,w,12,22,7.1,7.2);cap(0,w,12,22,7.7)
    for i in range(12):x=2.8+i*5.3;win(x,12,5.7,3.9,1.1,n=3)
    dress(b,4.9,.9,skip=('f',),bay=9);k=Mesh();ds=[7,28,32]
    # shop fronts under one long covered walk
    k.box('trim',-.5,w+.5,-4.2,.1,3.5,3.95);k.box('wood',-.4,w+.4,-4.1,0,3.45,3.5);roofline(1,w-1,(-1.2,-3.0),3.45,6,60)
    for i in range(9):x=.6+(w-1.2)*i/8;k.box('conc',x-.3,x+.3,-3.95,-3.35,0,.5);k.box('steel',x-.12,x+.12,-3.77,-3.53,.5,3.45)
    for i in range(10):
        x=3.2+i*6.4
        if all(abs(x-u)>2.6 for u in ds):k.box('steel',x-2.3,x+2.3,-.14,.02,.55,3.05);k.box('glass',x-2.2,x+2.2,-.16,-.14,.65,2.95);[k.box('steel',u-.03,u+.03,-.19,-.14,.65,2.95) for u in(x-.75,x+.75)]
        else:k.box('stone',x-3,x+3,-.12,0,.2,3.4)
    for u in ds:door(k,u,-.14)
    text('CENTRAL STATION',.62,(30,-4.23,3.98),(R90,0,0),ex=.05);text('MARKET ROW',.45,(50,-4.23,3.56),(R90,0,0),ex=.01);text('CAFE',.45,(8,-4.23,3.56),(R90,0,0),ex=.01);unit(12,28,4.4);unit(46,30,4.4);k.quad('slab',(-1,-5.2,.03),(w+1,-5.2,.03),(w+1,0,.03),(-1,0,.03))
def b_row(b):
    w,d=b['w'],b['d'];f=b['floors'];mats=('stone','metal','block')
    for i,m in enumerate(mats):
        a,e=i*13,(i+1)*13;h=(6.5,6.0,6.9)[i]
        if m=='metal':k.box('stone',a,e,0,d,.2,1.2);k.box('metal',a+.02,e-.02,.02,d,1.2,h)
        else:k.box(m,a,e,0,d,.2,h)
        k.box('conc',a-.05,e+.05,-.08,d+.08,0,.2)
        if i==1:gable(a+.2,e-.2,0,d,h,2.7,.35)
        else:k.box('memb',a,e,0,d,h-.3,h-.2);cap(a,e,0,d,h+.25)
        x=(3,16,29)[i];door(k,x,-.02);k.box('trim',x-1.1,x+1.1,-1.3,0,2.6,2.78);k.box('wood',x-1.05,x+1.05,-1.25,0,2.57,2.6);k.box('conc',x-1.1,x+1.1,-1.3,0,0,.12);area((x,-.7,2.5),(x,-.7,0),30,1.2,.3);k.box('line',x-.6,x+.6,-.7,-.64,2.53,2.57)
        win(a+7.6,0,1.0,2.2,1.4);win(a+10.9,0,1.0,1.2,1.4,n=1)
        for u in(a+3,a+7.6,a+10.9):win(u,0,4.1,1.5,1.4)
        wlight(x+1.7,-.14,2.1);spout(e-.35,0,h)
    dress(b,6.0,1,sill2=4.1,ww=1.4,wh=1.3,bay=6.5,only=('b','l','r'))
    k.quad('slab',(-1,-3,.03),(w+1,-3,.03),(w+1,0,.03),(-1,0,.03))
def flatblock(b,h,base='earth',w2=None):
    w,d=b['w'],b['d'];k.box(base,0,w,0,d,0,h);k.box('stone',-.05,w+.05,-.05,d+.05,0,.55);k.box('memb',.3,w-.3,.3,d-.3,h-.02,h+.03);
    for a,c,e,f in((-.06,w+.06,-.06,.3),(-.06,w+.06,d-.3,d+.06),(-.06,.3,.3,d-.3),(w-.3,w+.06,.3,d-.3)):k.box(base,a,c,e,f,h,h+.55);k.box('conc',a-.03,c+.03,e-.03,f+.03,h+.55,h+.65)
    dress(b,h,.5,win_z=1.15,ww=1.1,wh=1.2,bay=4.6,sill2=w2)
def b_house(b):flatblock(b,6.4,'earth',4.2)
def b_shop(b):flatblock(b,3.9,'block')
def b_guest(b):flatblock(b,3.4)
def b_cells(b):flatblock(b,3.4,'block')
def b_gatehut(b):flatblock(b,3.2)
def b_fuel(b):
    w,d=b['w'],b['d'];z=lambda q:d-q;y0,y1=z(26),z(12);k.quad('slab',(0,-.5,.03),(w,-.5,.03),(w,d+.5,.03),(0,d+.5,.03))
    k.box('trim',1,25,y0,y1,5.1,5.85,bottom='wood',top='memb');k.box('wood',1.1,24.9,y0+.1,y1-.1,5.05,5.1)
    for x in(4,13,22):
        for y in(y0+2.6,y1-2.6):k.box('stone',x-.42,x+.42,y-.42,y+.42,0,1.3);k.box('conc',x-.48,x+.48,y-.48,y+.48,1.3,1.4);k.box('steel',x-.16,x+.16,y-.16,y+.16,1.4,5.05)
    roofline(2,24,(y0+2,y0+7,y1-2),5.05,3,95)
    for x in(8.5,17.5):
        k.box('conc',x-.7,x+.7,y0+3.6,y1-3.6,.03,.2)
        for y in(y0+5,y1-5):k.box('trim',x-.4,x+.4,y-.28,y+.28,.2,1.9);k.box('white',x-.36,x+.36,y-.3,y-.28,1.1,1.7);k.box('steel',x-.42,x+.42,y-.3,y+.3,1.9,2.0)
    text('FUEL',.5,(13,y0-.03,5.27),(R90,0,0),ex=.02);body(4,23,z(8),z(0),4.0,.9);yy=z(8)
    k.box('steel',10.4,17.4,yy-.14,yy,.4,3.0);k.box('glass',10.5,17.3,yy-.16,yy-.14,.5,2.9);[k.box('steel',u-.03,u+.03,yy-.19,yy-.14,.5,2.9) for u in(12.2,13.9,15.6)];door(k,9,yy-.02);door(k,21,yy-.02);k.box('trim',4,23,yy-1.4,yy,3.15,3.4);k.box('wood',4.1,22.9,yy-1.35,yy,3.12,3.15);roofline(5,22,(yy-.7,),3.12,3,45);win(6.2,yy,1.2,2.4,1.5);win(19,yy,1.6,1.4,1.1)
# ---- put them on the plot
FN={i:globals()['b_'+i] for i in B};order=list(B)
for i in order:
    random.seed(len(i)*7+B[i]['w']);begin(at(B[i]),not near(i));k=Mesh();FN[i](B[i]);k.end(i)
if WIDE:M['gravel']=plain('gravel2','#4d4d50',.95,0,.22,.12)
begin(Matrix.Identity(4),True);k=Mesh();random.seed(5)
P=lambda x,z:(x,-z)
def strip(a,b,w,m,z,ext=0):
    a,b=V((a[0],-a[1],0)),V((b[0],-b[1],0));d=(b-a).normalized();s=V((-d.y,d.x,0))*w/2;a-=d*ext;b+=d*ext;q=[a-s,b-s,b+s,a+s];strip.n+=1;z+=strip.n*.0012
    k.quad(m,*[(p.x,p.y,z) for p in q]);return[(p.x,p.y) for p in q]
strip.n=0;pw,pd=SITE['plot'];polys=[]
for r in SITE['roads']:
    for u,v in zip(r['p'],r['p'][1:]):polys.append(strip(u,v,r['w'],'gravel',.012,r['w']/2 if u[0]!=-30 else 0))
for q in SITE['drives']:polys.append(strip(q['p'][0],q['p'][1],4.4,'slab' if q['n'] not in('raid','fuel') else 'gravel',.02))
L=SITE['lot'];k.quad('gravel',(L['x0'],-L['z1'],.0),(L['x1'],-L['z1'],.0),(L['x1'],-L['z0'],.0),(L['x0'],-L['z0'],.0));k.quad('soil',(-600,-1000,-.05),(900,-1000,-.05),(900,500,-.05),(-600,500,-.05))
def wall(x0,z0,x1,z1,h=3.4):
    n=max(1,round(math.hypot(x1-x0,z1-z0)/6));X=lambda i:(x0+(x1-x0)*i/n,-(z0+(z1-z0)*i/n))
    hz=abs(x1-x0)>abs(z1-z0)
    (a,b),(c,d)=X(0),X(n);k.box('block',min(a,c)-.12,max(a,c)+.12,min(b,d)-.12,max(b,d)+.12,0,h);k.box('trim',min(a,c)-.2,max(a,c)+.2,min(b,d)-.2,max(b,d)+.2,h,h+.14)
    for i in range(n+1):a,b=X(i);k.box('conc',a-.25,a+.25,b-.25,b+.25,0,h+.05)
wall(0,0,pw,0);wall(0,pd,pw,pd);wall(pw,0,pw,pd);wall(0,0,0,254);wall(0,266,0,pd)
g=L['gate'];wall(L['x0'],L['z0'],L['x1'],L['z0']);wall(L['x0'],L['z0'],L['x0'],L['z1']);wall(L['x1'],L['z0'],L['x1'],L['z1']);wall(L['x0'],L['z1'],g[0],L['z1']);wall(g[1],L['z1'],L['x1'],L['z1'])
def gate(x,y,hz):   # stone posts and a flat wood-lined roof over the road
    for s in(-1,1):
        u,v=(x+s*6,y) if hz else(x,y+s*6);k.box('stone',u-.8,u+.8,v-.8,v+.8,0,5.2)
    e=(8,2) if hz else(2,8);k.box('trim',x-e[0],x+e[0],y-e[1],y+e[1],5.2,5.75);k.box('wood',x-e[0]+.1,x+e[0]-.1,y-e[1]+.1,y+e[1]-.1,5.15,5.2)
    k.box('line',x-5,x+5,y-.04,y+.04,5.1,5.15) if hz else k.box('line',x-.04,x+.04,y-5,y+5,5.1,5.15);area((x,y,5),(x,y,0),160,4,4)
gate(0,-260,False);gate(130,-160,True);text('CQB LOT',.5,(130,-162.05,5.25),(R90,0,0),ex=.02);text('DVW BLACK SITE',.42,(-2.05,-260,5.28),(R90,0,-R90),ex=.02)
r=SITE['raid'];rx,rz=r['at'];x0,x1,z0,z1=rx-r['w']/2,rx+r['w']/2,rz-r['d']/2,rz+r['d']/2
def yard(x0,z0,x1,z1):
    if x0==x1:
        lo,hi=min(z0,z1)+.17,max(z0,z1)-.17;k.box('earth',x0-.17,x0+.17,-hi,-lo,0,2.99);k.box('conc',x0-.23,x0+.23,-hi,-lo,2.99,3.09);return
    k.box('earth',min(x0,x1)-.18,max(x0,x1)+.18,-max(z0,z1)-.18,-min(z0,z1)+.18,0,3);k.box('conc',min(x0,x1)-.24,max(x0,x1)+.24,-max(z0,z1)-.24,-min(z0,z1)+.24,3,3.1)
gx=200.5;yard(x0,z1,gx-2.6,z1);yard(gx+2.6,z1,x1,z1);yard(x0,z0,x1,z0);yard(x1,z0,x1,z1);yard(x0,z0,x0,rz-8);yard(x0,rz-4,x0,z1)
k.box('steel',gx-2.6,gx-.05,-z1-.05,-z1+.05,.1,2.8);k.box('steel',gx+.05,gx+2.6,-z1-.05,-z1+.05,.1,2.8)
for i,x,z in SITE['signs']:
    n=B[i]['num'];nm=(B[i]['job'] or B[i]['name']).upper().split();k.box('trim',x-.65,x+.65,-z-.65,-z+.65,.14,4.1);k.box('conc',x-.95,x+.95,-z-.95,-z+.95,0,.14)
    # face the camera side roads: south, north, west
    for rot,dx,dy in((0,0,-1),(math.pi,0,1),(-R90,-1,0),(R90,1,0)):
        o=(x+dx*.66,-z+dy*.66)
        text(str(n),1.5,(*o,2.75),(R90,0,rot),ex=.008);[text(t,min(.34,1.9/len(t)),(*o,1.95-.36*j),(R90,0,rot),ex=.006) for j,t in enumerate(nm)]
        u=V((math.cos(rot),math.sin(rot),0))*.45;c=V((*o,2.5))+V((dx,dy,0))*.01;k.quad('orange',c-u,c+u,c+u+V((0,0,.05)),c-u+V((0,0,.05)))
for q in SITE['drives']:
    (a,b),(c,e)=q['p'];n=int(abs(b-e)+abs(a-c))//7
    for i in range(1,n+1):
        t=i/(n+1);x,z=a+(c-a)*t,b+(e-b)*t;s=2.8
        [post(k,x+(0 if a!=c else u*s),-(z+(0 if a==c else u*s))) for u in(-1,1)]
k.end('site')
# ---- trees and grass keep clear of everything built
RECT=[]
for i,b in B.items():
    if b['in']:continue
    w,d=(b['w'],b['d']);RECT.append((b['at'][0]-w/2-9,b['at'][0]+w/2+9,b['at'][1]-d/2-11,b['at'][1]+d/2+11))
RECT.append((L['x0']-4,L['x1']+4,L['z0']-4,L['z1']+5))
def segd(x,z,p,q):
    dx,dz=q[0]-p[0],q[1]-p[1];t=max(0,min(1,((x-p[0])*dx+(z-p[1])*dz)/(dx*dx+dz*dz)));return math.hypot(x-p[0]-t*dx,z-p[1]-t*dz)
SEG=[(u,v) for r_ in SITE['roads'] for u,v in zip(r_['p'],r_['p'][1:])]+[tuple(q['p']) for q in SITE['drives']]+[((-200,260),(0,260))]
vx,vz=c1[0]-c0[0],c1[1]-c0[1];vl=math.hypot(vx,vz)
def free(x,z,m):
    if any(a<x<b and c<z<d for a,b,c,d in RECT):return False
    if any(segd(x,z,p,q)<m for p,q in SEG):return False
    if min(abs(x),abs(x-pw))<3 and -3<z<pd+3 or min(abs(z),abs(z-pd))<3 and -3<x<pw+3:return False
    t=((x-c0[0])*vx+(z-c0[1])*vz)/vl;s=abs((x-c0[0])*vz-(z-c0[1])*vx)/vl;return not(-8<t<vl and s<5+t*.8) or(WIDE and t>60)
n=0
while n<(9000 if WIDE else 2200):
    x,z=(random.uniform(-450,750),random.uniform(-800,600)) if WIDE else(random.uniform(-190,460),random.uniform(-200,600));ins=-2<x<pw+2 and -2<z<pd+2
    n+=1
    if (not ins or random.random()<.35) and free(x,z,8):inst(random.choice(PINES),x,-z,random.uniform(.7,1.05)*(.75 if ins else 1))
if not WIDE:
    c=V(cam[0]);t=V(cam[1])-c;t.z=0;t.normalize();s=V((-t.y,t.x,0))
    def onroad(x,z):return any(segd(x,z,p,q)<(3.6 if i<6 else 2.4) for i,(p,q) in enumerate(SEG))
    inlot=lambda x,z:L['x0']<x<L['x1'] and L['z0']<z<L['z1']
    for i in range(24000):
        d=1.4+38*random.random()**1.6;p=c+t*d+s*random.uniform(-.9,.9)*(d+1);x,z=p.x,-p.y
        if onroad(x,z) or inlot(x,z) or any(a+6.5<x<b-6.5 and c_+(8.5 if b-a<=91 and d_-c_<70 and (b-a,d_-c_)!=(110,77) else 1)<z<d_-(8.5 if b-a<=91 else 1) for a,b,c_,d_ in RECT[:-1]):continue
        inst(random.choice(TURF),p.x,p.y,random.uniform(.8,1.5)*(1+d*.02),-.05)
    pebbles(cam,0,0,ok=lambda x,y:(inlot(x,-y) or any(segd(x,-y,p,q)<3.4 for p,q in SEG[:5])) and not any(a+8<x<b-8 and c_+5<-y<d_-5 for a,b,c_,d_ in RECT[:-1]))
world();fill();print('built',round(time.time()-t0));render(cam,OUT,LENS,W,int(W*9/16),SAM,exp=1.95 if WIDE else 1.5);print('done',VIEW,round(time.time()-t0))
