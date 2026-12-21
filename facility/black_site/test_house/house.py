import sys,time;t0=time.time();exec(open('/home/user/sh/kit.py').read())
a=sys.argv[sys.argv.index('--')+1:];S,W,SAM,OUT=a[0],int(a[1]),int(a[2]),a[3];k=Mesh()
# Test House, same footprint and entrance as the floor plan: 104 x 68 m, low wing 62 m, two-floor block 42 m
X0,XM,X1,D=-52,10,52,68;HL,HT=5.4,8.4
def cap(x0,x1,y0,y1,z):   # plain metal roof edge on all four sides
    for a,b,c,d in((x0-.12,x1+.12,y0-.12,y0+.35),(x0-.12,x1+.12,y1-.35,y1+.12),(x0-.12,x0+.35,y0,y1),(x1-.35,x1+.12,y0,y1)):k.box('trim',a,b,c,d,z-.32,z+.05)
def body(x0,x1,y0,y1,h,base):
    k.box('stone',x0,x1,y0,y1,.2,base);k.box('conc',x0-.09,x1+.09,y0-.09,y1+.09,0,.2);k.box('conc',x0-.13,x1+.13,y0-.13,y1+.13,base,base+.12);k.box('metal',x0+.03,x1-.03,y0+.03,y1-.03,base+.12,h-.3);k.box('memb',x0,x1,y0,y1,h-.7,h-.6);cap(x0,x1,y0,y1,h)
def win(x,y,z0,w,h,s=-1,n=2):
    k.box('steel',x-w/2-.08,x+w/2+.08,y-.1,y+.05,z0-.08,z0+h+.08);k.box('glass',x-w/2,x+w/2,y-.115,y-.1,z0,z0+h)
    for i in range(1,n):u=x-w/2+w*i/n;k.box('steel',u-.03,u+.03,y-.14,y-.1,z0,z0+h)
    k.box('trim',x-w/2-.16,x+w/2+.16,y-.2,y,z0-.14,z0-.08)
def spout(x,y,h):
    k.box('trim',x-.16,x+.16,y-.24,y,h-.75,h-.4);k.box('trim',x-.055,x+.055,y-.16,y-.05,.2,h-.7)
    for z in(1.6,3.4):k.box('trim',x-.09,x+.09,y-.17,y,z,z+.05)
def unit(x,y,z,w=3.4,d=2.2,h=1.5):
    k.box('steel',x-w/2,x+w/2,y-d/2,y+d/2,z,z+.25);k.box('unit',x-w/2,x+w/2,y-d/2,y+d/2,z+.25,z+h)
    for i in range(6):k.box('steel',x-w/2+.2,x-.1,y-d/2-.03,y-d/2,z+.45+i*.15,z+.52+i*.15)
def wlight(x,y,z,nx=0,ny=-1,e=130):updown(k,x,y,z,nx,ny,e)
body(X0,XM,0,D,HL,1.25);body(XM,X1,-1.6,D,HT,3.55)
# low wing: stone piers every bay, high windows, gutters
for i in range(6):
    x=-37.4+i*8.9
    if x<XM-1:k.box('stone',x-.75,x+.75,-.42,0,.2,HL-.34);k.box('conc',x-.84,x+.84,-.5,0,0,.2);k.box('trim',x-.82,x+.82,-.5,.1,HL-.36,HL+.08);wlight(x,-.56,2.5)
    c=x+4.45
    if c<XM-2:win(c,0,3.35,4.8,.95,n=4)
for x in(-28.5+1.1,-10.7+1.1,7.1+1.6):spout(x,0,HL)
# two-floor block: windows upstairs, one exit door with a small roof
for x in(15.6,22.6,29.6,36.6):win(x,-1.6,5.0,3.2,1.5,n=2)
for x in(XM+1.1,26.1,X1-1.1):spout(x,-1.6,HT)
for x in(19.1,33.1,48.6):wlight(x,-1.78,2.3)
door(k,41,-1.62);k.box('trim',39.8,42.2,-3.2,-1.6,2.75,2.95);k.box('wood',39.85,42.15,-3.15,-1.6,2.72,2.75);k.box('line',40.2,41.8,-2.45,-2.38,2.68,2.72);area((41,-2.4,2.6),(41,-2.4,0),35,1.6,.3)
sign(46.4,-1.6,4.0,1.08)
for y in(10,24,38,52):
    yy=y;k.box('steel',X0-.1,X0+.05,yy-1.7,yy+1.7,3.27,4.33);k.box('glass',X0-.115,X0-.1,yy-1.62,yy+1.62,3.35,4.25);wlight(X0-.14,yy+6,2.5,-1,0)
# entrance: stone front room, flat roof on steel posts, wood ceiling, glass beside the doors
ex0,ex1=-50.5,-39.5
k.box('stone',ex0,ex1,-2.6,4,.2,6.85);k.box('conc',ex0-.09,ex1+.09,-2.69,4,0,.2);k.box('memb',ex0,ex1,-2.6,4,6.4,6.5);cap(ex0,ex1,-2.6,4,7.2);k.box('trim',ex0-.05,ex1+.05,-2.65,4,6.83,6.9)
cz=3.35;k.box('trim',ex0-1.2,ex1+1.2,-7.4,-2.6,cz,cz+.42);k.box('wood',ex0-1.1,ex1+1.1,-7.3,-2.6,cz-.05,cz)
for x in(ex0-.6,-47.1,-42.9,ex1+.6):
    k.box('conc',x-.32,x+.32,-7.12,-6.48,0,.55);k.box('steel',x-.13,x+.13,-6.93,-6.67,.55,cz-.05);k.box('steel',x-.1,x+.1,-7.2,-2.6,cz-.27,cz-.05)
for y in(-6.0,-4.0):
    for u,v in((ex0-.3,-47.4),(-46.8,-43.2),(-42.6,ex1+.3)):k.box('line',u,v,y-.03,y+.03,cz-.09,cz-.05)
    for x in(-49,-45,-41):area((x,y,cz-.15),(x,y,0),42,3,.5)
gx0,gx1=-48.2,-41.8;k.box('steel',gx0,gx1,-2.78,-2.55,.03,2.95);k.box('glass',gx0+.12,-46.25,-2.8,-2.78,.25,2.8);k.box('glass',-43.75,gx1-.12,-2.8,-2.78,.25,2.8);k.box('glass',-46.1,-43.9,-2.8,-2.78,2.42,2.8)
for x in(-47.2,-42.8):k.box('steel',x-.03,x+.03,-2.83,-2.78,.25,2.8)
[door(k,x,-2.74) for x in(-45.62,-44.38)]
dvw(-45,-2.7,5.32,1.15)
for x in(ex0+.7,ex1-.7):wlight(x,-2.75,2.0)
# roof units, pushed back like a real building
for x,y,z in((-34,16,HL-.6),(-20,22,HL-.6),(-4,15,HL-.6),(20,14,HT-.6),(36,18,HT-.6)):unit(x,y,z)
# ground: walk, curb, beds, low site sign
k.box('conc',-53,53,-9.1,-8.9,-.05,.11)
bed(k,-38.4,9,-2.9,-.75);bed(k,11.5,38,-4.2,-2.4);bed(k,42.5,51,-4.2,-2.4);bed(k,-55.4,-53,4,60)
for x in range(-34,50,9):post(k,x,-8.2)
for x,y,s in((-37,-2.2,.5),(-22,-2.3,.4),(6.6,-2.2,.55),(12.6,-3.6,.5),(44,-3.5,.4)):
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=s)
    for v in bm.verts:v.co*=random.uniform(.85,1.1);v.co.z*=.6
    me=bpy.data.meshes.new('b');bm.to_mesh(me);me.materials.append(M['conc']);o=bpy.data.objects.new('b',me);o.location=(x,y,.1);COL.objects.link(o)
walk=[(-53,-9),(53,-9),(53,-1),(-53,0),(-53,-1)];ROAD=[(-140,-23),(140,-23),(140,-14),(-140,-14)]
CAM={'front':(((-58.5,-17.5,1.7),(-40,0,3.0)),22),'side':(((59,-24,1.8),(22,0,4.2)),22),'long':(((-72,-34,5.5),(-14,0,2.8)),26),'high':(((-84,-62,34),(-4,18,0)),28)}
cam,lens=CAM[S];out=lambda x,y:not(-66<x<66 and y<84)
k.end();ground(cam,walk,ROAD);pebbles(cam,ROAD,walk);forest(out);world();fill();print('built',round(time.time()-t0));render(cam,OUT,lens,W,int(W*9/16),SAM,exp=1.5);print('done',round(time.time()-t0))
