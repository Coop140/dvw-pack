// Draws the Black Site from spec.js. No data of its own: move something in spec.js and it moves here.
{
const {B,LAYOUTS,SITE,solve}=BS,T=THREE,$=i=>document.getElementById(i),rad=d=>d*Math.PI/180;
let sd=11;const R=()=>(sd=sd*16807%2147483647)/2147483647,rr=(a,b)=>a+R()*(b-a),pick=a=>a[Math.floor(R()*a.length)];
const cv=$("cv"),rd=new T.WebGLRenderer({canvas:cv,antialias:true,preserveDrawingBuffer:true});
rd.setPixelRatio(Math.min(devicePixelRatio,2));rd.shadowMap.enabled=true;rd.shadowMap.type=T.PCFSoftShadowMap;rd.outputEncoding=T.sRGBEncoding;rd.toneMapping=T.ACESFilmicToneMapping;
const sc=new T.Scene(),cam=new T.PerspectiveCamera(42,1,.4,3000);sc.fog=new T.Fog("#c3cbd0",420,1500);
const hemi=new T.HemisphereLight("#dfe8f0","#5a5648",.75),sun=new T.DirectionalLight("#ffe9c9",2.6);
sun.position.set(-190,215,130);sun.target.position.set(135,0,205);sun.castShadow=true;sun.shadow.mapSize.set(4096,4096);Object.assign(sun.shadow.camera,{left:-260,right:260,top:260,bottom:-260,near:20,far:900});sun.shadow.bias=-.0004;sun.shadow.normalBias=.12;sc.add(hemi,sun,sun.target);

// ---- surfaces: drawn once each, in metres
function tex(px,m,base,draw,bump){const c=document.createElement("canvas");c.width=c.height=px;const g=c.getContext("2d");g.fillStyle=base;g.fillRect(0,0,px,px);draw(g,px,px/m);
 const t=new T.CanvasTexture(c);t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.set(1/m,1/m);t.encoding=T.sRGBEncoding;t.anisotropy=8;let b=null;if(bump){b=new T.CanvasTexture(c);b.wrapS=b.wrapT=T.RepeatWrapping;b.repeat.set(1/m,1/m);b.anisotropy=8}return{map:t,bumpMap:b,bumpScale:bump||0}}
const grain=(a,k=1)=>(g,p)=>{const im=g.getImageData(0,0,p,p),d=im.data;for(let i=0;i<d.length;i+=4){const n=(R()-.5)*a*(R()<.04?3:1);d[i]+=n;d[i+1]+=n;d[i+2]+=n*k}g.putImageData(im,0,0)};
const blot=(n,r0,r1,al,cols=["0,0,0","255,255,255"])=>(g,p)=>{for(let i=0;i<n;i++){const x=R()*p,y=R()*p,r=rr(r0,r1),c=pick(cols);for(const dx of[-p,0,p])for(const dy of[-p,0,p]){if(x+dx+r<0||x+dx-r>p||y+dy+r<0||y+dy-r>p)continue;const q=g.createRadialGradient(x+dx,y+dy,0,x+dx,y+dy,r);q.addColorStop(0,`rgba(${c},${al})`);q.addColorStop(1,`rgba(${c},0)`);g.fillStyle=q;g.beginPath();g.arc(x+dx,y+dy,r,0,7);g.fill()}}};
const all=(...f)=>(g,p,m)=>f.forEach(x=>x(g,p,m));
const block=(g,p,m)=>{const h=.2*m,w=.4*m;for(let y=0,k=0;y<p-1;y+=h,k++)for(let x=(k%2)*-w/2;x<p;x+=w){g.fillStyle=`rgba(${R()<.5?"0,0,0":"255,255,255"},${R()*.07})`;g.fillRect(x,y,w,h);g.fillStyle="rgba(40,36,30,.32)";g.fillRect(x,y,w,2);g.fillRect(x,y,2,h)}};
const panel=(sx,sy,a=.35)=>(g,p,m)=>{g.fillStyle=`rgba(20,20,20,${a})`;for(let x=0;x<p;x+=sx*m)g.fillRect(x,0,2,p);if(sy)for(let y=0;y<p;y+=sy*m)g.fillRect(0,y,p,2)};
const ribs=s=>(g,p,m)=>{for(let x=0;x<p-1;x+=s*m){g.fillStyle="rgba(0,0,0,.35)";g.fillRect(x,0,3,p);g.fillStyle="rgba(255,255,255,.22)";g.fillRect(x+3,0,2,p)}};
const wood=(g,p)=>{for(let i=0;i<220;i++){g.strokeStyle=`rgba(90,55,20,${R()*.14})`;g.lineWidth=rr(1,3);const y=R()*p;g.beginPath();g.moveTo(0,y);g.bezierCurveTo(p*.3,y+rr(-9,9),p*.7,y+rr(-9,9),p,y);g.stroke()}};
const S={
 grass:tex(1024,14,"#2a3020",all(blot(260,20,130,.05,["150,140,70","40,60,25","90,100,50"]),(g,p)=>{for(let i=0;i<9000;i++){g.strokeStyle=pick(["#363d28","#262e1c","#42472f","#222a17"]);g.globalAlpha=.5;g.beginPath();const x=R()*p,y=R()*p;g.moveTo(x,y);g.lineTo(x+rr(-3,3),y+rr(-6,6));g.stroke()}g.globalAlpha=1},grain(18)),.05),
 gravel:tex(1024,7,"#45443f",all(blot(120,30,150,.03),(g,p)=>{for(let i=0;i<14000;i++){const v=rr(42,100);g.fillStyle=`rgba(${v},${v-5},${v-14},.6)`;g.beginPath();g.ellipse(R()*p,R()*p,rr(1,3.6),rr(1,2.6),R()*3,0,7);g.fill()}},grain(34)),.05),
 road:tex(1024,7,"#33322f",all(blot(90,40,170,.03),(g,p)=>{for(let i=0;i<9000;i++){const v=rr(36,80);g.fillStyle=`rgba(${v},${v-5},${v-14},.5)`;g.fillRect(R()*p,R()*p,rr(1,4),rr(1,3))}},grain(28)),.03),
 block:tex(1024,3.2,"#4a4a49",all(blot(14,60,240,.03),block,grain(20)),.012),
 blockd:tex(1024,3.2,"#333436",all(blot(14,60,240,.03),block,grain(16)),.012),
 stucco:tex(1024,4,"#55534f",all(blot(30,40,260,.03,["90,70,40","255,250,235"]),grain(16)),.008),
 plaster:tex(1024,4,"#5d5f60",all(blot(30,40,260,.025),grain(13)),.006),
 mud:tex(1024,4,"#5e564b",all(blot(50,30,200,.045,["50,45,38","170,160,145"]),grain(26)),.02),
 inner:tex(512,3.2,"#aba9a3",all(blot(8,40,160,.02),grain(10)),.004),
 conc:tex(1024,6,"#4c4d4f",all(blot(40,50,240,.03),panel(3,3,.3),grain(14)),.006),
 slab:tex(1024,6,"#6d6d6b",all(blot(40,40,220,.03),panel(3,3,.22),grain(14)),.005),
 twall:tex(512,4,"#4d4f51",all(blot(12,30,140,.03),grain(15)),.01),
 metal:tex(512,2.4,"#2a2b2d",all(ribs(.4),blot(5,60,150,.02),grain(6)),.03),
 clad:tex(512,2.4,"#33373b",all(ribs(.3),blot(5,60,150,.02),grain(6)),.03),
 ply:tex(1024,2.44,"#c39d68",all(wood,blot(20,50,200,.08,["90,55,20"]),panel(1.22,2.44,.45),grain(14)),.005),
 char:tex(1024,3,"#3b3e42",all(ribs(.25),blot(6,80,260,.03),grain(7)),.03),
 flat:tex(512,5,"#2f3032",all(blot(20,30,150,.03),grain(16)),.004),
 tile:tex(512,2.4,"#a9aaa5",all(panel(.6,.6,.25),grain(8)),.003)};
const mats=[];const mk=(o,x={})=>{const m=new T.MeshStandardMaterial({roughness:.92,...o,...x});mats.push(m);return m};
const M={};for(const k in S)M[k]=mk(S[k],k==="metal"||k==="clad"?{roughness:.5,metalness:.35}:k==="char"?{roughness:.55,metalness:.12}:{});
// break the tiling on big surfaces: a second, turned sample plus slow light and dark patches
const nat=(m,k,amt)=>{m.onBeforeCompile=q=>{q.fragmentShader=q.fragmentShader.replace("#include <common>",`#include <common>
float h2(vec2 p){return fract(sin(dot(p,vec2(12.98,78.23)))*43758.54);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}`).replace("#include <map_fragment>",`vec2 wu=vUv*${k.toFixed(1)};vec4 a1=texture2D(map,vUv),a2=texture2D(map,mat2(.8,-.6,.6,.8)*vUv*.43+.37);float pn=vn(wu*.16);vec4 mx=mix(a1,a2,smoothstep(.25,.75,pn));float mc=vn(wu*.035)*.55+vn(wu*.11)*.3+vn(wu*.6)*.15;diffuseColor*=mx;diffuseColor.rgb*=1.+(mc-.5)*${amt.toFixed(2)};`)}};
nat(M.grass,14,.75);nat(M.gravel,7,.35);nat(M.road,7,.35);nat(M.flat,5,.3);nat(M.slab,6,.2);
const col=(c,x)=>M["#"+c]||(M["#"+c]=mk({color:c},x));
const C={dark:col("#24252a"),steel:col("#3a3b3d",{roughness:.5,metalness:.5}),black:col("#0d0d0e"),wood:col("#7b5735"),white:col("#dcdad2"),red:col("#a8231f"),green:col("#3d7a45"),blue:col("#2e5d8c"),tan:col("#a08a63"),orange:col("#e2641c"),door:col("#4b4438"),olive:col("#4a4d36"),fab:col("#6d6350"),skin:col("#b98f6d"),screen:mk({color:"#101820",emissive:"#4d8fb5",emissiveIntensity:.6})};
const lamp=mk({color:"#fff3dc",emissive:"#ffe2b0",emissiveIntensity:.6}),redlamp=mk({color:"#601010",emissive:"#ff2a1c",emissiveIntensity:1});

// ---- everything solid is merged by material inside a group
class Kit{constructor(g){this.g=g;this.b={}}
 m(m){let k=m.uuid;return this.b[k]||(this.b[k]={m,p:[],n:[],u:[]})}
 quad(m,a,b,c,d,n,uv){const q=this.m(m);for(const i of[0,1,2,0,2,3]){const v=[a,b,c,d][i];q.p.push(...v);q.n.push(...n);q.u.push(...uv[i])}}
 box(m,x0,x1,y0,y1,z0,z1){if(x1<x0)[x0,x1]=[x1,x0];if(z1<z0)[z0,z1]=[z1,z0];if(x1-x0<1e-4||y1-y0<1e-4||z1-z0<1e-4)return;
  this.quad(m,[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1],[0,0,1],[[x0,y0],[x1,y0],[x1,y1],[x0,y1]]);this.quad(m,[x1,y0,z0],[x0,y0,z0],[x0,y1,z0],[x1,y1,z0],[0,0,-1],[[x1,y0],[x0,y0],[x0,y1],[x1,y1]]);
  this.quad(m,[x1,y0,z1],[x1,y0,z0],[x1,y1,z0],[x1,y1,z1],[1,0,0],[[z1,y0],[z0,y0],[z0,y1],[z1,y1]]);this.quad(m,[x0,y0,z0],[x0,y0,z1],[x0,y1,z1],[x0,y1,z0],[-1,0,0],[[z0,y0],[z1,y0],[z1,y1],[z0,y1]]);
  this.quad(m,[x0,y1,z1],[x1,y1,z1],[x1,y1,z0],[x0,y1,z0],[0,1,0],[[x0,z1],[x1,z1],[x1,z0],[x0,z0]]);if(y0>.3)this.quad(m,[x0,y0,z0],[x1,y0,z0],[x1,y0,z1],[x0,y0,z1],[0,-1,0],[[x0,z0],[x1,z0],[x1,z1],[x0,z1]])}
 at(m,x,z,w,d,h,y=0){this.box(m,x-w/2,x+w/2,y,y+h,z-d/2,z+d/2)}
 rot(m,cx,cz,a,l,w,y0,y1){const c=Math.cos(a),s=Math.sin(a),P=(u,v)=>[cx+u*c-v*s,cz+u*s+v*c];const q=[P(-l/2,-w/2),P(l/2,-w/2),P(l/2,w/2),P(-l/2,w/2)];
  for(let i=0;i<4;i++){const[a0,a1]=[q[(i+1)%4],q[i]],L=Math.hypot(a1[0]-a0[0],a1[1]-a0[1]),n=[(a0[1]-a1[1])/L*-1*-1,0,(a1[0]-a0[0])/L];const nn=[-(a1[1]-a0[1])/L,0,(a1[0]-a0[0])/L];this.quad(m,[a0[0],y0,a0[1]],[a1[0],y0,a1[1]],[a1[0],y1,a1[1]],[a0[0],y1,a0[1]],nn,[[0,y0],[L,y0],[L,y1],[0,y1]])}
  this.quad(m,...[3,2,1,0].map(i=>[q[i][0],y1,q[i][1]]),[0,1,0],[[0,0],[l,0],[l,w],[0,w]])}
 cyl(m,x,z,r,y0,y1,n=12){for(let i=0;i<n;i++){const a=i/n*2*Math.PI,b=(i+1)/n*2*Math.PI,p=[x+r*Math.sin(a),z+r*Math.cos(a)],q=[x+r*Math.sin(b),z+r*Math.cos(b)],c=(a+b)/2;this.quad(m,[p[0],y0,p[1]],[q[0],y0,q[1]],[q[0],y1,q[1]],[p[0],y1,p[1]],[Math.sin(c),0,Math.cos(c)],[[a*r,y0],[b*r,y0],[b*r,y1],[a*r,y1]]);this.quad(m,[p[0],y1,p[1]],[q[0],y1,q[1]],[x,y1,z],[x,y1,z],[0,1,0],[[0,0],[1,0],[1,1],[0,1]])}}
 end(cast=true){for(const k in this.b){const q=this.b[k],g=new T.BufferGeometry();g.setAttribute("position",new T.Float32BufferAttribute(q.p,3));g.setAttribute("normal",new T.Float32BufferAttribute(q.n,3));g.setAttribute("uv",new T.Float32BufferAttribute(q.u,2));const o=new T.Mesh(g,q.m);o.castShadow=cast;o.receiveShadow=true;this.g.add(o)}this.b={};return this.g}}
function words(t,w,h,bg,fg,parent,x,y,z,ry=0,glow){const c=document.createElement("canvas");c.width=1024;c.height=Math.round(1024*h/w);const g=c.getContext("2d");if(bg){g.fillStyle=bg;g.fillRect(0,0,c.width,c.height)}g.fillStyle=fg;let f=c.height*.7;do{g.font=`700 ${f}px "Saira Condensed","Arial Narrow",sans-serif`;f*=.94}while(g.measureText(t).width>940);g.textAlign="center";g.textBaseline="middle";g.fillText(t,512,c.height*.54);
 const tx=new T.CanvasTexture(c);tx.encoding=T.sRGBEncoding;tx.anisotropy=8;const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshStandardMaterial({map:tx,transparent:!bg,roughness:.8,...(glow?{emissive:"#fff",emissiveMap:tx,emissiveIntensity:.25}:{})}));m.position.set(x,y,z);m.rotation.y=ry;parent.add(m);return m}

// ---- people and targets
function man(k,x,z,a,kind,y=0){const c=Math.cos(a),s=Math.sin(a),P=(f,r)=>[x+f*s+r*c,z+f*c-r*s];const kn=kind==="hostage";const u=kind==="team"?C.olive:kind==="bad"?C.dark:C.blue,h=y-(kn?.42:0);
 for(const q of[-.1,.1])kn?k.rot(C.fab,...P(-.2,q),-a+Math.PI/2,.5,.15,y,y+.16):k.cyl(kind==="bad"?C.fab:u,...P(0,q),.085,y,y+.86,8);
 k.rot(u,...P(0,0),-a,.42,.24,h+.84,h+1.42);if(kind==="team")k.rot(C.tan,...P(0,0),-a,.36,.34,h+.95,h+1.36);k.cyl(C.skin,...P(0,0),.1,h+1.44,h+1.7,10);if(kind==="team")k.cyl(C.olive,...P(0,0),.135,h+1.6,h+1.77,10);
 if(!kn){for(const q of[-.24,.24])k.rot(u,...P(.16,q*.8),-a+Math.PI/2,.42,.1,h+1.2,h+1.31);k.rot(C.black,...P(.48,.04),-a+Math.PI/2,.72,.05,h+1.24,h+1.34)}}
function target(k,x,z,a,no,y=0){const s=Math.sin(a),c=Math.cos(a);k.rot(C.black,x-s*.04,z-c*.04,-a,.5,.05,y,y+.08);k.rot(C.black,x-s*.05,z-c*.05,-a,.05,.04,y,y+.9);k.rot(C.orange,x-s*.022,z-c*.022,-a,.1,.02,y+.5,y+.6);
 k.rot(C.white,x,z,-a,.46,.02,y+.82,y+1.42);k.rot(C.white,x,z,-a,.22,.02,y+1.42,y+1.62);k.rot(no?C.blue:C.red,x+s*.013,z+c*.013,-a,.24,.01,y+1.0,y+1.3)}

// ---- rooms get the furniture their name promises
function furnish(k,r,y,sol,lab){const[n,x,z,w,d,t]=r,X=x+w/2,Z=z+d/2,b=(m,px,pz,a,c,h,h0=0)=>k.at(m,px,pz,a,c,h,y+h0);
 const ds=sol.D.filter(o=>o.A===r||o.B===r),clear=(px,pz,m=1.25)=>ds.every(o=>Math.hypot(o.x-px,o.z-pz)>m+(o.w-1)/2)&&px>x+.3&&px<x+w-.3&&pz>z+.3&&pz<z+d-.3;
 const put=(px,pz,f,m)=>{if(clear(px,pz,m))f(px,pz)};
 const table=(px,pz,a=1.8,c=.9)=>put(px,pz,()=>{b(C.wood,px,pz,a,c,.05,.72);for(const u of[-1,1])for(const v of[-1,1])b(C.steel,px+u*(a/2-.08),pz+v*(c/2-.08),.05,.05,.72)});
 const chair=(px,pz,s=1)=>put(px,pz,()=>{b(C.dark,px,pz,.46,.46,.08,.42);b(C.dark,px,pz+s*.22,.46,.06,.5,.5);b(C.steel,px,pz,.08,.08,.42)},.9);
 const desk=(px,pz)=>{table(px,pz,1.6,.8);put(px,pz,()=>{b(C.screen,px,pz-.15,.6,.04,.36,.92);b(C.black,px,pz-.12,.2,.12,.15,.77)});chair(px,pz+.75)};
 const rack=(px,pz,a,c,h=2)=>put(px,pz,()=>{for(let i=0;i<4;i++)b(C.steel,px,pz,a,c,.04,.15+i*(h-.2)/3);for(const u of[-1,1])for(const v of[-1,1])b(C.steel,px+u*a/2,pz+v*c/2,.05,.05,h);for(let i=0;i<3;i++)for(let j=0;j<3;j++)if(R()<.75)b(pick([C.tan,C.wood,C.olive]),px+(j-1)*a*.3,pz+(R()-.5)*.1,a*.24,c*.7,.34,.19+i*(h-.2)/3)},1.1+Math.max(a,c)/3);
 if(t==="desk"){put(X,z+d*.45,()=>{b(C.dark,X,z+d*.45,Math.min(4,w*.45),.7,1.05);b(C.wood,X,z+d*.45,Math.min(4.2,w*.48),.85,.05,1.05)});for(let i=0;i<3;i++)chair(x+w*.2+i*.8,z+d-.9)}
 else if(t==="brief"){for(let i=0;i<3;i++)for(let j=0;j<Math.floor((w-3)/1.1);j++)chair(x+2+j*1.1,z+d*.42+i*1.15);put(X,z+.4,()=>b(C.screen,X,z+.25,Math.min(3.4,w*.4),.06,1.5,1),0);table(x+w-1.6,z+1.4,1.4,.8)}
 else if(t==="kit"){for(let i=0;i<Math.floor((w-1)/.95);i++)for(const v of[z+.42,z+d-.42])put(x+.9+i*.95,v,(a,c)=>{b(C.steel,a,c,.85,.5,2);b(C.olive,a,c,.6,.55,.5,1.1)},1);table(X,Z,w*.45,.9);put(X,Z,()=>{for(let i=-2;i<3;i++)b(C.black,X+i*.9,Z,.7,.12,.09,.78)})}
 else if(t==="control"){for(let i=0;i<Math.max(2,Math.floor(w/3));i++)desk(x+1.8+i*2.4,Z+.4);put(X,z+.3,()=>{for(let i=-2;i<3;i++)for(const h of[1.2,2])if(Math.abs(i*1.25)<w/2-.8)b(C.screen,X+i*1.25,z+.2,1.15,.05,.7,h)},.8)}
 else if(t==="office"){desk(x+w*.36,z+d*.4);if(w*d>50)desk(x+w*.72,z+d*.4);rack(x+w-.5,z+d-1.6,.45,1.4)}
 else if(t==="bed"){for(const[u,v]of[[x+1.1,z+1.4],[x+w-1.1,z+1.4]])put(u,v,()=>{b(C.wood,u,v,1.3,2,.35);b(C.white,u,v,1.2,1.9,.2,.35);b(C.blue,u,v+.4,1.24,1.1,.06,.52);b(C.white,u,v-.7,.7,.35,.12,.55)},1.3);rack(x+w-.5,z+d-1.3,.5,1.3)}
 else if(t==="living"){put(X,Z+1,()=>{b(C.fab,X,Z+1,2.2,.9,.42);b(C.fab,X,Z+1.4,2.2,.22,.85)},1.3);table(X,Z-.3,1.2,.6);put(X,z+.4,()=>{b(C.wood,X,z+.4,1.6,.4,.5);b(C.black,X,z+.4,1.3,.05,.75,.55)})}
 else if(t==="kitchen"){for(let i=0;i<Math.floor((w-1)/.75);i++)put(x+.7+i*.75,z+.4,(a,c)=>{b(C.white,a,c,.73,.62,.88);b(C.dark,a,c,.75,.66,.04,.88)},1);table(X,Z+.8,1.6,.9)}
 else if(t==="bath"){put(x+.7,z+.6,(a,c)=>b(C.white,a,c,.42,.62,.42));put(x+w-.8,z+.5,(a,c)=>b(C.white,a,c,.6,.45,.85))}
 else if(t==="server"){for(let i=0;i<Math.floor((w-1.6)/1.4);i++)for(const v of[z+d*.3,z+d*.68])put(x+1.3+i*1.4,v,(a,c)=>{b(C.black,a,c,.7,1,2.05);b(C.screen,a,c+.51,.5,.02,.1,1.4)},1.2)}
 else if(t==="store"){for(let i=0;i<Math.floor((w-1)/2.3);i++)for(const v of[z+.6,z+d-.6])rack(x+1.5+i*2.3,v,1.9,.6);if(d>8)for(let i=0;i<Math.floor((w-3)/3);i++)rack(x+2.6+i*3,Z,2.2,.8)}
 else if(t==="cafe"){for(let i=0;i<Math.max(1,Math.floor((w-1)/2.7));i++)for(let j=0;j<Math.max(1,Math.floor((d-2)/2.8));j++){const u=x+1.7+i*2.7,v=z+1.9+j*2.8;table(u,v,1,1);chair(u,v+.85);chair(u,v-.85,-1)}}
 else if(t==="shop"){for(let i=0;i<Math.max(2,Math.floor((w-2)/2.2));i++)put(x+1.6+i*2.2,Z,(a,c)=>{b(C.white,a,c,.6,Math.min(4,d*.45),1.4);for(let q=0;q<3;q++)b(pick([C.red,C.blue,C.tan,C.green]),a,c,.7,Math.min(3.8,d*.42),.16,.35+q*.42)},1.6);put(x+w-1.2,z+1.3,(a,c)=>b(C.wood,a,c,1.6,.6,1))}
 else if(t==="wait"){const long=w>=d;for(let i=0;i<Math.floor((long?w:d)/7);i++)for(const v of[.33,.67]){const u=long?x+4+i*7:x+w*v,q=long?z+d*v:z+3+i*7;put(u,q,()=>{b(C.steel,u,q,long?2.6:.6,long?.6:2.6,.44);b(C.steel,u,q,long?2.6:.08,long?.08:2.6,.9)},2)}}
 else if(t==="bench"){for(let i=0;i<Math.floor((w-1)/2.6);i++)table(x+1.8+i*2.6,z+d-1.1,2,.8);rack(x+1.4,z+.6,1.8,.6);for(let i=0;i<2;i++)chair(X+i*1.2,Z)}
 else if(t==="cover"){for(const[u,v]of[[.3,.35],[.68,.6],[.4,.78]])put(x+w*u,z+d*v,(a,c)=>{b(M.ply,a,c,1.4,.12,1.5);b(C.wood,a,c+.3,1.2,.5,.08)},1.6)}
 else if(t==="seats"||t==="seats2"){const st=t==="seats"?1:1.6;for(let i=0;i<Math.floor((w-1.6)/st);i++)for(const v of t==="seats"?[z+.55,z+1.05,z+d-1.05,z+d-.55]:[z+.5])put(x+1.2+i*st,v,(a,c)=>{b(C.blue,a,c,.46,.44,.44);b(C.blue,a-.2,c,.1,.44,1.05)},.75)}
 else if(t==="hostage"){put(X,z+d*.3,()=>{man(k,X,z+d*.3,0,"hostage",y);man(k,X+.1,z+d*.3-.5,0,"bad",y)},1.6);table(x+1.4,z+d-1.2,1.4,.7)}
}
function floorOf(t){return t==="bath"||t==="kitchen"||t==="shop"||t==="cafe"?M.tile:M.slab}

// ---- one floor: slab, walls with real openings, door leaves, stairs, furniture
const LITE=[];
function floor(k,f,sol,y,fh,o){const H=o.h||fh-.2,out=o.ext,inn=o.int||M.inner,cut=(o.holes||[]);
 f.rooms.forEach(r=>{let R0=[[r[1],r[2],r[3],r[4]]];cut.forEach(([hx,hz,hw,hd])=>{R0=R0.flatMap(([x,z,w,d])=>{const a=Math.max(x,hx),b=Math.min(x+w,hx+hw),c=Math.max(z,hz),e=Math.min(z+d,hz+hd);if(a>=b||c>=e)return[[x,z,w,d]];return[[x,z,w,c-z],[x,e,w,z+d-e],[x,c,a-x,e-c],[b,c,x+w-b,e-c]].filter(q=>q[2]>.01&&q[3]>.01)})});
  if(r[5]==="set")return;R0.forEach(([x,z,w,d])=>k.box(floorOf(r[5]),x,x+w,y-.18,y+.06,z,z+d))});
 for(const w of sol.W){if(f.rail&&w.ext){if(y>1){const e=(m,h0,h1,a,b,t)=>w.ax==="x"?k.box(m,w.c-t,w.c+t,y+h0,y+h1,a,b):k.box(m,a,b,y+h0,y+h1,w.c-t,w.c+t);e(M.conc,-.36,.06,w.a,w.b,.2);e(C.steel,1.06,1.12,w.a,w.b,.03);e(C.steel,.55,.59,w.a,w.b,.02);for(let p=w.a;p<=w.b;p+=2)e(C.steel,.06,1.1,p-.03,p+.03,.03)}continue}const t=w.ext?.15:.09,ops=w.o.slice().sort((a,b)=>a.t-b.t).map(q=>{const big=q.k[0]==="r"||q.k[0]==="o";return{a:q.t-q.w/2,b:q.t+q.w/2,y0:0,y1:q.k[0]==="r"?Math.min(H,3):big?Math.min(H,2.7):2.15,q}});
  if(w.ext&&o.win){const L=w.b-w.a,n=Math.floor(L/(o.win.step||3.4));for(let i=0;i<n;i++){const c=w.a+(i+.5)*L/n;if(L/n<1.9)break;if(ops.every(p=>c+.85<p.a||c-.85>p.b)&&w.j.every(j=>Math.abs(j-c)>.8))ops.push({a:c-o.win.w/2,b:c+o.win.w/2,y0:o.win.y0,y1:o.win.y1,win:1})}ops.sort((a,b)=>a.a-b.a)}
  const seg=(m,a,b,y0,y1,t0,t1)=>w.ax==="x"?k.box(m,w.c+t0,w.c+t1,y+y0,y+y1,a,b):k.box(m,a,b,y+y0,y+y1,w.c+t0,w.c+t1);
  const wall=(a,b,y0,y1)=>{if(b-a<.005)return;if(y>1&&w.ext&&y0<.1)y0=-.26;if(!w.ext)return seg(o.part||inn,a,b,y0,y1,-t,t);const s=w.side;seg(out,a,b,y0,y1,s>0?0:-t,s>0?t:0);seg(inn,a,b,y0,y1,s>0?-t:0,s>0?0:t)};
  let c=w.a-(w.ext?.15:0);const end=w.b+(w.ext?.15:0),TP=ops.length?Math.max(...ops.map(p=>p.y1)):H;if(TP<H-.01)wall(c,end,TP,H);for(const p of ops){wall(c,p.a,.06,TP);if(p.y0>.1)wall(p.a,p.b,.06,p.y0);if(p.y1<TP-.01)wall(p.a,p.b,p.y1,TP);c=p.b;const m=C.steel,j=t+.03;if(!(p.q&&p.q.k==="h")){seg(m,p.a,p.a+.05,p.y0,p.y1,-j,j);seg(m,p.b-.05,p.b,p.y0,p.y1,-j,j);seg(m,p.a,p.b,p.y1-.05,p.y1,-j,j);if(p.win){seg(m,p.a,p.b,p.y0,p.y0+.05,-j,j)}}}wall(c,end,.06,TP)}
 for(const q of sol.D){if(q.k==="d"||q.k==="h"){const s=q.s,m=q.k==="h"?(o.part||inn):C.door,h=q.w/2,an=rad(q.k==="h"?25:72);// leaf hinged on the low side, standing open
   if(q.ax==="x"){const hx=q.x+s*.05,hz=q.z-h+.05;k.rot(m,hx+s*Math.sin(an)*.46,hz+Math.cos(an)*.46,Math.atan2(Math.cos(an),s*Math.sin(an)),.92,.05,y+.07,y+2.08)}
   else{const hx=q.x-h+.05,hz=q.z+s*.05;k.rot(m,hx+Math.cos(an)*.46,hz+s*Math.sin(an)*.46,Math.atan2(s*Math.sin(an),Math.cos(an)),.92,.05,y+.07,y+2.08)}}
  else if(q.k[0]==="r"){const a=q.w/2;q.ax==="x"?k.box(C.steel,q.x-.2,q.x+.2,y+3,y+Math.min(H,3.4),q.z-a,q.z+a):k.box(C.steel,q.x-a,q.x+a,y+3,y+Math.min(H,3.4),q.z-.2,q.z+.2)}}
 (f.stairs||[]).forEach(([x,z])=>{const n=9,rise=fh/2/n,tr=.28,L=n*tr;for(let i=0;i<n;i++){k.box(M.conc,x,x+1.25,y+i*rise*.0,y+(i+1)*rise+.06,z+4.8-1.1-(i+1)*tr,z+4.8-1.1-i*tr);k.box(M.conc,x+1.35,x+2.6,y+fh/2+i*rise-.05,y+fh/2+(i+1)*rise+.05,z+4.8-1.1-L+i*tr,z+4.8-1.1-L+(i+1)*tr)}
  k.box(M.conc,x,x+2.6,y+fh/2-.15,y+fh/2+.05,z,z+4.8-1.1-L);for(let i=0;i<n;i+=2){k.box(C.steel,x+1.27,x+1.31,y+(i+1)*rise,y+(i+1)*rise+1,z+3.7-(i+.5)*tr-.02,z+3.7-(i+.5)*tr+.02)}});
 f.rooms.forEach(r=>{if(r[5]==="range"||r[5]==="set"||r[5]==="down")return;furnish(k,r,y+.06,sol)})
}
const lights=(k,f,y,m)=>f.rooms.forEach(([,x,z,w,d,t])=>{if(t==="set"||t==="down")return;const n=Math.max(1,Math.round(Math.max(w,d)/6));for(let i=0;i<n;i++){const u=w>=d?x+(i+.5)*w/n:x+w/2,v=w>=d?z+d/2:z+(i+.5)*d/n;k.at(m,u,v,w>=d?1.3:.22,w>=d?.22:1.3,.07,y)}});

// ---- roofs
// roofs by profile: a cross-section line swept along the building
function sweep(k,[x,z,w,d,e,ri,ax,op],wall){const X=ax!=="saw",L=X?w:d,S=X?d:w,P=(l,s,y)=>X?[x+l,y,z+s]:[x+s,y,z+l],o=op?1.2:.5,th=op?.4:.25;let q=[];
 if(ax==="mono")q=[[-o,e-ri*o/S],[S+o,e+ri+ri*o/S]];if(ax==="butter")q=[[-o,e+.1],[S*.62,e+ri],[S+o,e+.9]];if(ax==="slab")q=[[-1.4,e],[S+1.4,e]];
 if(ax==="arch"||ax==="hangar")for(let i=0;i<=20;i++){const a=Math.PI*(1-i/20);q.push([S/2+Math.cos(a)*(S/2+(op?0:.25)),e+Math.sin(a)*ri])}
 if(ax==="saw"){const n=Math.round(S/12);for(let i=0;i<n;i++)q.push([S*i/n,e+ri],[S*(i+1)/n,e+.05])}
 const face=(m,a,b,c,f,want)=>{const u=b.map((v,i)=>v-a[i]),v=c.map((t,i)=>t-a[i]);let N=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];const l=Math.hypot(...N);if(l<1e-6)return;N=N.map(t=>t/l);const A=Math.hypot(...u),B2=Math.hypot(...f.map((t,i)=>t-a[i]));if(N[0]*want[0]+N[1]*want[1]+N[2]*want[2]<0)k.quad(m,a,f,c,b,N.map(t=>-t),[[0,0],[0,B2],[A,B2],[A,0]]);else k.quad(m,a,b,c,f,N,[[0,0],[A,0],[A,B2],[0,B2]])};
 const l0=ax==="slab"?-1.4:-o,l1=L-l0;for(let i=1;i<q.length;i++){const[a,ya]=q[i-1],[b,yb]=q[i],steep=ax==="saw"&&i%2===0;face(steep?C.dark:M.flat,P(l0,a,ya),P(l1,a,ya),P(l1,b,yb),P(l0,b,yb),steep?P(0,-1,0).map((v,j)=>v-P(0,0,0)[j]):[0,1,0]);if(steep)continue;face(op?M.char:M.flat,P(l0,a,ya-th),P(l1,a,ya-th),P(l1,b,yb-th),P(l0,b,yb-th),[0,-1,0]);
  for(const[t,g]of[[l0,-1],[l1,1]])face(C.dark,P(t,a,ya-th),P(t,b,yb-th),P(t,b,yb),P(t,a,ya),X?[g,0,0]:[0,0,g]);
  if(!op)for(const[t,g]of[[-.02,-1],[L+.02,1]]){const c=(s,y)=>P(t,Math.min(S,Math.max(0,s)),Math.max(e,y));face(wall,P(t,Math.max(0,a),e-.01),P(t,Math.min(S,b),e-.01),c(b,yb),c(a,ya),X?[g,0,0]:[0,0,g])}}
 for(const[u,g]of[[q[0],-1],[q[q.length-1],1]]){face(C.dark,P(l0,u[0],u[1]-th),P(l1,u[0],u[1]-th),P(l1,u[0],u[1]),P(l0,u[0],u[1]),X?[0,0,g]:[g,0,0]);if(!op&&u[1]>e+.3){const s=g<0?0:S;face(wall,P(0,s,e-.01),P(L,s,e-.01),P(L,s,u[1]),P(0,s,u[1]),X?[0,0,g]:[g,0,0])}}
 if(ax==="slab"){k.box(op?redlamp:lamp,x-1.43,x+w+1.43,e-.24,e-.18,z+d+1.4,z+d+1.44)}
 return s=>{for(let i=1;i<q.length;i++)if(s<=q[i][0])return q[i-1][1]+(q[i][1]-q[i-1][1])*(s-q[i-1][0])/(q[i][0]-q[i-1][0])-th;return e}}
// a sloped beam between two points of a cross-section, h deep
function beam(k,x0,x1,[az,ay],[bz,by],h){const L=Math.hypot(bz-az,by-ay),nz=-(by-ay)/L*h,ny=(bz-az)/L*h,A=[az,ay],B2=[bz,by],C2=[bz-nz,by-ny],D=[az-nz,ay-ny],v=(x,p)=>[x,p[1],p[0]],uv=[[0,0],[L,0],[L,h],[0,h]];
 k.quad(C.steel,v(x1,A),v(x1,B2),v(x1,C2),v(x1,D),[1,0,0],uv);k.quad(C.steel,v(x0,D),v(x0,C2),v(x0,B2),v(x0,A),[-1,0,0],uv);k.quad(C.steel,v(x0,D),v(x1,D),v(x1,C2),v(x0,C2),[0,-ny/h,-nz/h],uv);k.quad(C.steel,v(x0,C2),v(x1,C2),v(x1,D),v(x0,D),[0,-ny/h,-nz/h],uv)}
function openRoof(k,kg,r){const f=sweep(k,r,M.char),[x,z,w,d,e,ri,ax]=r;const nx=Math.max(1,Math.round(w/9)),nz=ax==="slab"?Math.max(1,Math.round(d/12)):1;
 if(ax==="hangar"){for(let i=0;i<=nx*2;i++){const u=x+w*i/(nx*2);for(let j=0;j<20;j++){const a=Math.PI*(1-j/20),b=Math.PI*(1-(j+1)/20),A=[z+d/2+Math.cos(a)*(d/2-.4),e+Math.sin(a)*(ri-.42)],B2=[z+d/2+Math.cos(b)*(d/2-.4),e+Math.sin(b)*(ri-.42)];beam(k,u-.12,u+.12,A,B2,.35)}}for(const v of[z-.1,z+d+.1])kg.box(M.conc,x-1.2,x+w+1.2,0,.9,v-.35,v+.35);for(let i=0;i<5;i++)k.at(lamp,x+w*(i+.5)/5,z+d/2,2.4,.18,.08,e+ri-1.1);return}
 for(let i=0;i<=nx;i++)for(let j=0;j<=nz;j++){const u=x+.5+(w-1)*i/nx,s=.5+(d-1)*j/nz,h=f(s);if(ax==="slab"){kg.at(M.conc,u,z+s,.55,.55,h);continue}kg.at(M.conc,u,z+s,.8,.8,.7);kg.at(C.steel,u,z+s,.34,.34,h-.7,.7);}
 if(ax!=="slab")for(let i=0;i<=nx;i++){const u=x+.5+(w-1)*i/nx;const br=ax==="butter"?[.5,d*.62,d-.5]:[.5,d-.5];for(let j=1;j<br.length;j++)beam(k,u-.13,u+.13,[z+br[j-1],f(br[j-1])],[z+br[j],f(br[j])],.45)}
 for(let i=0;i<nx;i++)for(const v of[.3,.7])k.at(lamp,x+w*(i+.5)/nx,z+d*v,ax==="slab"?1.6:2.4,.16,.05,f(d*v)-.06)}
function gable(k,[x,z,w,d,e,ri,ax,op],wall,roofM){if(["mono","butter","slab","arch","hangar","saw"].includes(ax)){sweep(k,[x,z,w,d,e,ri,ax,op],wall);return}const o=.7,th=.22;if(ax==="flat"){k.box(M.flat,x+.1,x+w-.1,e-.35,e-.15,z+.1,z+d-.1);for(const[a,b,c,f]of[[x-.16,x+w+.16,z-.16,z+.2],[x-.16,x+w+.16,z+d-.2,z+d+.16],[x-.16,x+.2,z+.2,z+d-.2],[x+w-.2,x+w+.16,z+.2,z+d-.2]]){k.box(wall,a,b,e-.35,e+.5,c,f);k.box(C.steel,a-.03,b+.03,e+.5,e+.56,c-.03,f+.03)}return}
 const X=ax==="x",L=X?w:d,S2=X?d:w,P=(l,s,y)=>X?[x+l,y,z+s]:[x+s,y,z+l];const sl=Math.hypot(S2/2+o,ri*(S2/2+o)/(S2/2)),drop=ri*o/(S2/2);
 for(const s of[0,1]){const a=s?S2+o:-o,y0=e-drop,ny=(S2/2)/Math.hypot(S2/2,ri),ns=(s?1:-1)*ri/Math.hypot(S2/2,ri),n=X?[0,ny,ns]:[ns,ny,0];let q=[P(-o,a,y0),P(L+o,a,y0),P(L+o,S2/2,e+ri),P(-o,S2/2,e+ri)],uv=[[0,0],[L,0],[L,sl],[0,sl]];if((s===0)===X){q=[q[1],q[0],q[3],q[2]];uv=[uv[1],uv[0],uv[3],uv[2]]}k.quad(roofM,...q,n,uv);k.quad(roofM,...q.map(v=>[v[0],v[1]-th,v[2]]).reverse(),n.map(v=>-v),uv);
  const g=s?S2+o:-o;X?k.box(C.steel,x-o,x+w+o,y0-.3,y0+.03,z+g-.1,z+g+.1):k.box(C.steel,x+g-.1,x+g+.1,y0-.3,y0+.03,z-o,z+d+o);for(let l=4;l<L;l+=12)X?k.at(C.steel,x+l,z+(s?S2+.22:-.22),.12,.12,e-.3,.1):k.at(C.steel,x+(s?S2+.22:-.22),z+l,.12,.12,e-.3,.1)}
 for(const l of[0,1]){const c=l?L+.02:-.02,A=P(c,0,e),D=P(c,S2,e),E2=P(c,S2/2,e+ri),n=X?[l?1:-1,0,0]:[0,0,l?1:-1];const f=(X?l===1:l===0);k.quad(wall,...(f?[D,A,E2,E2]:[A,D,E2,E2]),n,f?[[S2,e],[0,e],[S2/2,e+ri],[S2/2,e+ri]]:[[0,e],[S2,e],[S2/2,e+ri],[S2/2,e+ri]])}
 X?k.box(C.steel,x-o,x+w+o,e+ri-.05,e+ri+.12,z+d/2-.25,z+d/2+.25):k.box(C.steel,x+w/2-.25,x+w/2+.25,e+ri-.05,e+ri+.12,z-o,z+d+o);
 for(let l=8;l<L-4;l+=14){const p=P(l,S2*.27,e+ri*.54);k.at(C.white,p[0],p[2],1.8,1.4,1,p[1]-.1);k.at(C.steel,p[0],p[2],1.9,1.5,.08,p[1]+.9);const q=P(l+5,S2*.72,e+ri*.56);k.cyl(C.steel,q[0],q[2],.3,q[1]-.2,q[1]+.7,10)}}

// ---- a whole building: ground, upper, roof are separate groups so they can lift off
M.flat.side=M.char.side=M.clad.side=T.DoubleSide;const ST={open:{ext:M.block,win:null,roof:M.flat},t1:{ext:M.char,win:null,roof:M.flat},shed:{ext:M.clad,win:null,roof:M.clad},site:{ext:M.plaster,win:{w:1.3,y0:.95,y1:2.15,step:3.6},roof:M.flat},mud:{ext:M.mud,win:{w:.9,y0:1.1,y1:2.05,step:4},roof:M.flat}};
const BL={};const raid=new T.Group();raid.position.set(SITE.raid.at[0],0,SITE.raid.at[1]);raid.rotation.y=rad(SITE.raid.turn);sc.add(raid);
function build(id){const b=B[id],s=ST[b.style],root=new T.Group();root.position.set(b.at[0],0,b.at[1]);root.rotation.y=rad(b.turn);(b.in?raid:sc).add(root);const ctr=new T.Group();ctr.position.set(-b.w/2,.12,-b.d/2);root.add(ctr);
 const g=["ground","upper","roof","glow"].map(n=>{const q=new T.Group();q.name=n;ctr.add(q);return q});const sols=b.floors.map(solve);const o={ext:id==="row"?M.stucco:id==="station"?M.char:s.ext,win:s.win,int:b.style==="shed"?M.clad:b.style==="mud"?M.mud:b.style==="open"?M.block:M.inner};
 const holes=b.floors.map((f,i)=>i?(b.floors[i-1].stairs||[]).map(([x,z])=>[x-.05,z-.05,2.7,3.8]):f.rooms.filter(r=>r[5]==="down").map(r=>[r[1]+r[3]-2.9,r[2]+.4,2.4,4.6]));
 b.floors.forEach((f,i)=>{const k=new Kit(g[i]);floor(k,f,sols[i],i*b.fh,b.fh,{...o,h:b.style==="open"&&!b.floors[1]?2.7:b.fh-(i||b.floors[1]?.2:0),holes:holes[i]});if(b.style!=="open"||b.floors[1])lights(k,f,i*b.fh+b.fh-.32,lamp);extras(id,i,k,b,sols[i]);k.end()});
 // outside skin above the rooms, piers, base band, roof
 const kgo=new Kit(g[0]);if(b.open)kgo.box(M.slab,b.style==="open"?-1:0,b.w+(b.style==="open"?1:0),-.1,.03,b.style==="open"?-1:0,b.d+(b.style==="open"?1:0));const k=new Kit(g[2]);const eave=(x,z)=>{let e=0;b.roofs.forEach(r=>{if(r[7])return;if(x>=r[0]-.01&&x<=r[0]+r[2]+.01&&z>=r[1]-.01&&z<=r[1]+r[3]+.01)e=Math.max(e,r[4])});return e};
 b.roofs.forEach(r=>{if(r[7])return openRoof(k,kgo,r);gable(k,r,o.ext,b.style==="shed"?M.metal:s.roof);const[x,z,w,d,e]=r,top=(q)=>{const up=b.floors[1]&&b.floors[1].rooms.some(m=>q[0]>=m[1]-.2&&q[0]<=m[1]+m[3]+.2&&q[1]>=m[2]-.2&&q[1]<=m[2]+m[4]+.2);return up?2*b.fh-.2:b.fh-(b.floors[1]?.2:0)};
  const side=(ax,c,a0,a1,n)=>{let run=null;const fl=()=>{if(!run)return;const[p,q,y0]=run;ax==="x"?k.box(o.ext,c-.15,c+.15,y0,e,p,q):k.box(o.ext,p,q,y0,e,c-.15,c+.15);run=null};for(let a=a0;a<a1-.01;a+=1){const m=a+.5,p=ax==="x"?[c,m]:[m,c],q=ax==="x"?[c+n*.4,m]:[m,c+n*.4],inn=ax==="x"?[c-n*.4,m]:[m,c-n*.4];if(eave(q[0],q[1])>=e){fl();continue}const nb=eave(q[0],q[1]),y0=Math.max(top(inn),nb-.4);if(y0>=e){fl();continue}if(run&&run[2]===y0)run[1]=Math.min(a1,a+1);else{fl();run=[a,Math.min(a1,a+1),y0]}}fl()};
  side("x",x,z,z+d,-1);side("x",x+w,z,z+d,1);side("z",z,x,x+w,-1);side("z",z+d,x,x+w,1)});
 const kg=new Kit(g[0]);if(b.style!=="mud"&&b.style!=="open")for(const w of sols[0].W)if(w.ext){const n=w.side*.17,big=b.style==="t1"||b.style==="shed";const opn=w.o.map(q=>[q.t-q.w/2-.1,q.t+q.w/2+.1]);let c=w.a-.17;for(const[p,q]of[...opn,[w.b+.17,0]]){if(p>c)w.ax==="x"?kg.box(M.blockd,w.c+Math.min(n,n*1.3),w.c+Math.max(n,n*1.3),0,.9,c,p):kg.box(M.blockd,c,p,0,.9,w.c+Math.min(n,n*1.3),w.c+Math.max(n,n*1.3));c=q}
   if(big){const N=Math.max(1,Math.round((w.b-w.a)/6));for(let i=0;i<=N;i++){const t=w.a+(w.b-w.a)*i/N;if(opn.some(([p,q])=>t>p-.5&&t<q+.5))continue;const p=w.ax==="x"?[w.c+w.side*.36,t]:[t,w.c+w.side*.36],e=eave(w.ax==="x"?w.c-w.side*.3:t,w.ax==="x"?t:w.c-w.side*.3)-.35,a=w.ax==="x"?.5:.7,d=w.ax==="x"?.7:.5,m=C.black;kg.at(m,p[0],p[1],a,d,b.fh-.2);k.at(m,p[0],p[1],a,d,e-b.fh+.2,b.fh-.2);
     if(b.style==="t1"&&i<N){const tt=t+(w.b-w.a)/N/2,s1=[tt-1.1,tt+1.1],h=e-1.15;w.ax==="x"?k.box(lamp,w.c+w.side*.1,w.c+w.side*.19,h+.3,h+.42,...s1):k.box(lamp,...s1,h+.3,h+.42,w.c+w.side*.1,w.c+w.side*.19)}}}}
 sols[0].D.forEach(q=>{if(q.wall&&q.wall.ext){const s=q.wall.side,x=q.x+(q.ax==="x"?s*.9:0),z=q.z+(q.ax==="z"?s*.9:0),W=q.w+1.6;kg.at(M.conc,x,z,q.ax==="x"?1.8:W,q.ax==="x"?W:1.8,.16,-.12);kg.at(lamp,q.x+(q.ax==="x"?s*.3:0),q.z+(q.ax==="z"?s*.3:0),.3,.3,.12,2.45);glowSpot(g[3],q.x+(q.ax==="x"?s*2:0),q.z+(q.ax==="z"?s*2:0),4.5,.1)}});
 if(b.canopy){const[x,z]=b.canopy,hh=b.ph,W=b.pw,D=5.4;kg.box(M.conc,x-W,x+W,-.12,.05,z+.3,z+D+2.4);
  for(const u of[-1,1])k.box(M.char,x+u*W-(u>0?.7:0),x+u*W+(u>0?0:.7),0,hh,z+.15,z+D);k.box(M.char,x-W,x+W,hh,hh+1.7,z+.15,z+D);
  k.box(M.conc,x-W+.7,x-.95,.05,hh,z+.4,z+.62);k.box(M.conc,x+.95,x+W-.7,.05,hh,z+.4,z+.62);k.box(M.conc,x-.95,x+.95,2.5,hh,z+.4,z+.62);
  for(const u of[-1.3,1.18])k.box(lamp,x+u,x+u+.12,.1,hh,z+.64,z+.74);k.box(lamp,x-W+.7,x+W-.7,hh-.06,hh,z+D-.5,z+D-.36);k.box(redlamp,x-W,x+W,hh+.02,hh+.1,z+D,z+D+.04);
  for(const u of[-1,1])for(let i=0;i<3;i++)k.at(M.conc,x+u*(1.9+i*1.7),z+D+4,.9,.5,.8);
  words(b.short,Math.min(W*1.7,b.short.length*.85),1.15,null,"#e9e6dd",g[2],x,hh+.92,z+D+.06);glowSpot(g[3],x,z+4,9,.1);
  if(b.style==="t1"){const t=id==="test"?"T1":"N12",X=id==="test"?76:68;words(t,id==="test"?11:7,id==="test"?6:3.6,null,"#a9acad",g[2],X,id==="test"?5.2:3,z+.78)}}
 if(id==="station"){const z=b.d+.15;k.box(C.steel,1,b.w-1,3.05,3.3,z,z+2.6);k.box(C.red,1,b.w-1,3.3,3.36,z+2.5,z+2.62);for(let x=2;x<b.w-1;x+=6)if(!sols[0].D.some(q=>q.wall&&q.wall.ext&&Math.abs(q.z-b.d)<.3&&Math.abs(q.x-x)<1.2))kg.at(C.steel,x,z+2.35,.16,.16,3.05);k.box(C.dark,8,28,3.36,4.5,z+2.3,z+2.45);words("CENTRAL STATION",15,.95,null,"#e6e1d2",g[2],18,3.95,z+2.48);k.box(C.dark,38,56,3.36,4.5,z+2.3,z+2.45);words("MARKET ROW",11,.95,null,"#e6e1d2",g[2],47,3.95,z+2.48)}
 if(id==="consul"){const q=sols[0].D.find(q=>q.wall&&q.wall.ext&&Math.abs(q.z-b.d)<.3);if(q){const x=q.x,z=b.d+.15;k.box(M.conc,x-3,x+3,2.9,3.3,z,z+3);for(const u of[-2.7,2.7])kg.at(M.conc,x+u,z+2.6,.45,.45,2.9);kg.box(M.conc,x-3,x+3,-.1,.08,z,z+3.2);words("CONSULATE",4.6,.36,null,"#e9e6dd",g[2],x,3.1,z+3.02)}}
 kgo.end();kg.end();k.end();BL[id]={b,root,ctr,g,sols}}
const spotT=(()=>{const c=document.createElement("canvas");c.width=c.height=128;const g=c.getContext("2d"),q=g.createRadialGradient(64,64,2,64,64,64);q.addColorStop(0,"rgba(255,220,165,.75)");q.addColorStop(.4,"rgba(255,205,140,.28)");q.addColorStop(1,"rgba(255,190,120,0)");g.fillStyle=q;g.fillRect(0,0,128,128);return new T.CanvasTexture(c)})();
const spotM=new T.MeshBasicMaterial({map:spotT,transparent:true,depthWrite:false,blending:T.AdditiveBlending,opacity:0,fog:false}),spotG=new T.PlaneGeometry(2,2);
function glowSpot(g,x,z,r,y=.2){const m=new T.Mesh(spotG,spotM);m.rotation.x=-Math.PI/2;m.scale.set(r,r,1);m.position.set(x,y,z);m.renderOrder=3;g.add(m)}

// ---- things only one building has
const IR=[];const irM=new T.MeshBasicMaterial({color:"#ffffff",transparent:true,opacity:.9});
function ir(g,a,b){const l=new T.Vector3(...b).sub(new T.Vector3(...a)),m=new T.Mesh(new T.CylinderGeometry(.018,.018,l.length(),5),irM);m.position.set(...a).addScaledVector(l,.5);m.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),l.normalize());m.visible=false;g.add(m);IR.push(m)}
const YLW=col("#c9a227");
function extras(id,fl,k,b,sol){const g=k.g,y=fl*b.fh+.06;const auto=(names,per=2)=>b.floors[fl].rooms.forEach((r,i)=>{if(!names(r))return;const[,x,z,w,d]=r,ds=sol.D.filter(o=>o.A===r||o.B===r),e=ds[0];for(let q=0,n=0;q<30&&n<(w*d>70?per+1:per);q++){const px=rr(x+1.15,x+w-1.15),pz=rr(z+1.15,z+d-1.15);if(ds.some(o=>Math.hypot(o.x-px,o.z-pz)<2))continue;target(k,px,pz,Math.atan2(e.x-px,e.z-pz),n===1&&i%2,y);n++}});
 if(id==="test"&&!fl){for(const zz of[30,54.6])k.box(C.orange,.3,13.7,y,y+.012,zz,zz+.12);for(let i=0;i<5;i++){const x=1.5+i*2.75;target(k,x,[3.6,12,3.6,20,3.6][i],0,0,y);for(const s of[-1.375,1.375])k.box(M.ply,x+s-.04,x+s+.04,y,y+1.9,53.4,55);k.box(YLW,x+1.36,x+1.4,y,y+.012,4,53)}for(let i=0;i<9;i++)k.box(C.steel,.2+i*1.5,1.65+i*1.5,y,y+2.8,.4,1.6);auto(r=>/^[23456]/.test(r[0])&&r[5]!=="hall"&&r[5]!=="stair");for(let i=0;i<4;i++)man(k,5.5+i*1.1,64,Math.PI,"team",y);
  for(const z of[28,36,44,52,60])for(const x of[68,76])k.at(M.conc,x,z,.8,.8,b.fh);for(const[x,z]of[[66,34],[73,40],[78,50],[70,56],[72,31]]){k.at(M.ply,x,z,2.4,1.2,1.3,y)}}
 if(id==="test"&&fl)auto(r=>/^6[A-F]/.test(r[0]),2);
 if(id==="train"){for(let i=0;i<8;i++){const z=1.9+i*2.05;k.box(YLW,3,79,y,y+.012,z+1.0,z+1.05);k.box(M.ply,78.4,80.4,y,y+1.9,z+1.0,z+1.06);const tx=[4,30,55,16,64,42,4,68][i];target(k,tx,z,Math.PI/2,0,y);if(i%2===0){man(k,81,z,-Math.PI/2,"team",y);ir(g,[80.4,y+1.3,z],[tx+.05,y+1.15,z])}}k.box(C.orange,79.2,79.32,y,y+.012,.3,17.7);for(let i=0;i<12;i++)k.box(C.steel,.5,1.7,y,y+2.8,.4+i*1.45,1.75+i*1.45);
  auto(r=>r[6]&&r[5]!=="hall"&&r[5]!=="bath"&&r[5]!=="hostage",1);b.runs.forEach(r=>{const n=r.z<34;k.at(redlamp,r.x+7,n?33.6:39.4,.5,.12,.14,2.5);words("RUN "+r.n,2.4,.7,"#1b1b1b","#f1ede2",g,r.x+7,1.9,n?34.1:38.9,n?0:Math.PI)});
  for(let i=0;i<4;i++){man(k,3.2+i*1.1,36.5,Math.PI,"team",y)}man(k,17,28,Math.PI*.8,"team",y);man(k,16,30.4,Math.PI*.9,"team",y)}
 if(id==="consul"&&!fl){man(k,17,20,Math.PI,"bad",y);man(k,8,12.4,Math.PI/2,"bad",y)}
 if(id==="consul"&&fl){man(k,28,18,-Math.PI/2,"bad",y);man(k,22,12.5,Math.PI/2,"bad",y)}
 if(id==="station"){for(let i=0;i<26;i++)man(k,rr(3,61),rr(15,23),rr(0,6),"civ",y);man(k,44,19,-Math.PI/2,"bad",y);for(let i=0;i<4;i++)man(k,27+i*1.2,33.5-i*.5,Math.PI*1.1,"team",y);for(let i=0;i<4;i++)man(k,rr(33,49),rr(2,12),rr(0,6),"civ",y);[8,24,40,56].forEach(x=>{k.at(M.conc,x,16.2,.7,.7,b.fh);k.at(M.conc,x,21.8,.7,.7,b.fh)})}
 if(id==="row"&&!fl){[[4.5,10],[16.5,3.4],[30.5,2.6]].forEach(([x,z])=>{k.at(C.black,x,z,.5,.35,.04,y);k.at(C.orange,x,z,.3,.2,.06,y+.04)});man(k,29,10.6,0,"bad",y)}
 if((b.style==="open")&&id!=="mod")auto(r=>r[5]!=="hall"&&r[5]!=="stair"&&r[5]!=="hostage",2);if(id==="fuel"){for(const x of[7,13,19]){k.at(M.conc,x,19,1.4,4,.2);k.at(C.white,x,19,.7,1.1,1.7,.2);k.at(C.red,x,19,.72,1.12,.22,1.5);for(const v of[17.3,20.7])k.at(C.steel,x,v,.16,.16,1.1)}k.box(C.dark,9.6,16.4,4.2,5.05,26.9,27.05);words("FUEL",5,.75,null,"#e9e6dd",g,13,4.62,27.08)}if(id==="house"&&fl)man(k,17,11,0,"bad",y);
 b.floors[fl].rooms.filter(r=>r[5]==="down").forEach(r=>{const x=r[1]+r[3]-2.9,z=r[2]+.4;for(let i=0;i<14;i++)k.box(M.conc,x,x+2.4,-3.2,-.12-i*.2,z+i*.32,z+(i+1)*.32);for(const[a,c]of[[x-.05,x],[x+2.4,x+2.45]])k.box(C.steel,a,c,y,y+1,z,z+4.5);k.box(C.steel,x,x+2.4,y,y+1,z+4.5,z+4.55)});
}
Object.keys(B).forEach(build);

// ---- Shift Hall: four plywood layouts, one shown at a time
const LAY=LAYOUTS.map((l,i)=>{const g=new T.Group();g.position.set(l.off[0],0,l.off[1]);BL.mod.g[0].add(g);const k=new Kit(g),sol=solve(l);floor(k,l,sol,.02,3,{ext:M.ply,int:M.ply,part:M.ply,h:2.6});
 sol.W.forEach(w=>{for(let t=w.a+1.2;t<w.b;t+=2.4)if(w.ext&&w.o.every(o=>Math.abs(o.t-t)>o.w/2+.2)){const s=w.side;w.ax==="x"?k.box(C.wood,w.c+s*.15,w.c+s*.24,.06,2.6,t-.045,t+.045):k.box(C.wood,t-.045,t+.045,.06,2.6,w.c+s*.15,w.c+s*.24)}});
 l.rooms.forEach((r,j)=>{const ds=sol.D.filter(o=>o.A===r||o.B===r);if(r[5]==="hall"||r[5]==="hostage"||r[5]==="seats2")return;const px=r[1]+r[3]*.7,pz=r[2]+r[4]*.35;if(ds.every(o=>Math.hypot(o.x-px,o.z-pz)>1.5))target(k,px,pz,Math.atan2(ds[0].x-px,ds[0].z-pz),j%3===2,.08)});
 l.traps.forEach(([x,z,t])=>{const d=sol.D.find(o=>Math.abs(o.x-x)+Math.abs(o.z-z)<.1);if(t==="wire")d&&d.ax==="x"?k.box(YLW,x-.02,x+.02,.3,.33,z-.5,z+.5):k.box(YLW,x-(d?.5:1.4),x+(d?.5:1.4),.3,.33,z-.02,z+.02);if(t==="plate")k.cyl(YLW,x,z,.3,.08,.12,16);if(t==="beam"){k.box(C.red,x-.02,x+.02,.5,.52,z-1.4,z+1.4);k.box(C.red,x-.02,x+.02,1.1,1.12,z-1.4,z+1.4)}if(t==="door")k.at(YLW,x+(d&&d.ax==="x"?0:.6),z+(d&&d.ax==="x"?.6:0),.25,.25,.3,1);if(t==="lights")k.at(redlamp,x,z,.4,.4,.2,2.4)});
 if(l.plane){for(let x=2;x<33;x+=2.4)for(const s of[1,-1])k.box(C.wood,x-.05,x+.05,.06,2.95,3+s*2.15,3+s*2.28);k.box(M.ply,12,18,.75,.9,5.4,15.5);k.box(M.ply,12,18,.75,.9,-9.5+5.2,.6);k.box(M.ply,33.9,37,.9,1.05,-.6,6.6);k.box(M.ply,33.9,37.2,1.05,4.6,2.93,3.07);for(let i=1;i<5;i++)k.box(M.ply,-i*.7,-i*.7+.7,.5+i*.12,2.6-i*.34,1+i*.36,5-i*.36)}
 k.end();g.visible=i===0;return g});
{const k=new Kit(BL.mod.g[0]);for(let i=0;i<10;i++)k.box(M.ply,2+i*.16,2.1+i*.16,.03,2.5,1.4,5);for(let i=0;i<4;i++)man(k,34.4+i*.9,39.6,Math.PI,"team",.05);k.end()}

// ---- raid compound yard
{const k=new Kit(raid),{w,d}=SITE.raid,H=3.4,x=w/2,z=d/2;const g=(a,b,c,e)=>{k.box(M.mud,a,b,0,H,c,e);k.box(M.mud,a-.06,b+.06,H,H+.14,c-.06,e+.06)};g(-x,x,-z,-z+.45);g(-x,-x+.45,-z+.45,-12);g(-x,-x+.45,-8,z);g(x-.45,x,-z+.45,z);g(-x+.45,3,z-.45,z);g(8,x-.45,z-.45,z);
 k.box(C.steel,3,3.2,0,3,z-3,z-.5);k.box(C.steel,8,8.2,0,3,z-3,z-.5);k.rot(C.steel,-x+1.2,-8.2,.9,2.2,.12,0,2.8);
 k.box(M.mud,-14,-13.6,0,2.4,6,z-.45);k.box(M.mud,10,10.4,0,2.4,-12,4);k.box(C.wood,-4,2,2.5,2.62,3,7);for(const a of[-3.9,1.9])for(const b of[3.1,6.9])k.at(C.wood,a,b,.12,.12,2.5);k.at(M.mud,-2,13,2,2,.8);k.cyl(C.dark,-2,13,.7,.8,.82,14);
 for(const[a,b]of[[14,14],[15.2,14.6],[-24,-22],[-22.8,-22.4],[26,-9]])k.cyl(pick([C.blue,C.red,C.olive]),a,b,.3,0,.9,12);for(const[a,b]of[[-25,-2],[-24.6,0],[4,-20]])k.at(C.wood,a,b,1.2,1,.8);man(k,5.5,20,0,"bad");man(k,-20,-4,1,"bad");k.end();
 const y=new Kit(raid);y.box(M.gravel,-x,x,.02,.06,-z,z);y.end(false)}
// ---- consulate wall
{const g=new T.Group(),b=B.consul;g.position.set(b.at[0],0,b.at[1]);g.rotation.y=rad(b.turn);sc.add(g);const k=new Kit(g),w=26,d=27;const p=(a,b2,c,e)=>{k.box(M.plaster,a,b2,0,1,c,e);for(let i=a;i<b2;i+=.18)if(e-c<.5)k.box(C.steel,i,i+.03,1,2.8,(c+e)/2-.015,(c+e)/2+.015);if(e-c>.5)for(let i=c;i<e;i+=.18)k.box(C.steel,(a+b2)/2-.015,(a+b2)/2+.015,1,2.8,i,i+.03)};
 p(-w,w,-d,-d+.35);p(-w,-w+.35,-d+.35,d);p(w-.35,w,-d+.35,d);p(-w+.35,-3,d-.35,d);p(3,w-.35,d-.35,d);for(const x of[-3,3])k.at(M.blockd,x,d-.2,.8,.8,3.3);k.at(M.plaster,9,d-4,3,3,2.8);k.at(C.steel,9,d-4,3.4,3.4,.2,2.8);k.at(C.steel,-9,16,.12,.12,9);k.box(M.gravel,-w+.4,w-.4,.02,.05,-d+.4,d-.4);k.end()}

// ---- ground, roads, wall, trees
const GR=new T.Group();sc.add(GR);const grass=new T.Mesh(new T.PlaneGeometry(1800,1800,1,1),M.grass);{grass.geometry.attributes.uv.array.forEach((v,i,a)=>a[i]=v*1800);grass.rotation.x=-Math.PI/2;grass.position.set(135,-.03,215);grass.receiveShadow=true;GR.add(grass)}
function ribbon(p,w,y,m,curve=1){let pts;if(curve&&p.length>2)pts=new T.CatmullRomCurve3(p.map(q=>new T.Vector3(q[0],0,q[1])),false,"catmullrom",.35).getSpacedPoints(90);else{pts=[];for(let i=1;i<p.length;i++)for(let u=0;u<=20;u++)pts.push(new T.Vector3(p[i-1][0]+(p[i][0]-p[i-1][0])*u/20,0,p[i-1][1]+(p[i][1]-p[i-1][1])*u/20))}
 const P=[],U=[],I=[];let L=0;pts.forEach((q,i)=>{const a=pts[Math.max(0,i-1)],b=pts[Math.min(pts.length-1,i+1)],tx=b.x-a.x,tz=b.z-a.z,l=Math.hypot(tx,tz)||1,j=Math.sin(L*.31+w)*.09+Math.sin(L*.12)*.1;if(i)L+=q.distanceTo(pts[i-1]);const nx=-tz/l*(w/2+j),nz=tx/l*(w/2+j);P.push(q.x+nx,y,q.z+nz,q.x-nx,y,q.z-nz);U.push(q.x+nx,q.z+nz,q.x-nx,q.z-nz);if(i){const k=i*2;I.push(k-2,k-1,k,k-1,k+1,k)}});
 const g=new T.BufferGeometry();g.setAttribute("position",new T.Float32BufferAttribute(P,3));g.setAttribute("uv",new T.Float32BufferAttribute(U,2));g.setIndex(I);g.computeVertexNormals();const o=new T.Mesh(g,m);o.receiveShadow=true;m.side=T.DoubleSide;GR.add(o);return pts}
{const L=SITE.lot,w=L.x1-L.x0,d=L.z1-L.z0,g=new T.PlaneGeometry(w,d),u=g.attributes.uv;for(let i=0;i<u.count;i++)u.setXY(i,u.getX(i)*w,u.getY(i)*d);const m=new T.Mesh(g,M.gravel);m.rotation.x=-Math.PI/2;m.position.set((L.x0+L.x1)/2,.006,(L.z0+L.z1)/2);m.receiveShadow=true;GR.add(m)}
const RP=[];SITE.roads.forEach((r,i)=>{ribbon(r.p,r.w+2.2,.012+i*.004,M.gravel);RP.push(...ribbon(r.p,r.w,.035+i*.006,M.road))});SITE.drives.forEach((d,i)=>{RP.push(...ribbon(d.p,5,.06+i*.003,M.road))});
const PADS=[["test",11],["train",9],["mod",9],["station",9],["row",8],["canopy",5],["arch",4],["frame",6]];const foot=[];
function pad(x,z,w,d,t,y){const N=64,g=new T.Shape();for(let i=0;i<N;i++){const a=i/N*2*Math.PI,c=Math.cos(a),s=Math.sin(a),q=1/Math.pow(Math.pow(Math.abs(c),7)+Math.pow(Math.abs(s),7),1/7),j=1+rr(-.012,.012);g.lineTo?i?g.lineTo(c*q*w/2*j,s*q*d/2*j):g.moveTo(c*q*w/2*j,s*q*d/2*j):0}const m=new T.Mesh(new T.ShapeGeometry(g),M.gravel);m.rotation.set(-Math.PI/2,0,rad(t));m.position.set(x,y,z);m.receiveShadow=true;GR.add(m);foot.push([x,z,w,d,rad(t)])}
PADS.forEach(([k,m],i)=>{const b=B[k];pad(b.at[0],b.at[1],b.w+2*m,b.d+2*m,b.turn,.02+i*.0015)});foot.push([66,48,56,58,0],[195,48,66,60,0]);pad(24,260,26,30,0,.03);
const near=(x,z,m)=>foot.some(([a,b,w,d,t])=>{const c=Math.cos(t),s=Math.sin(t),u=(x-a)*c-(z-b)*s,v=(x-a)*s+(z-b)*c;return Math.abs(u)<w/2+m&&Math.abs(v)<d/2+m})||RP.some(p=>Math.hypot(p.x-x,p.z-z)<4.5+m);
{const n=[];const line=(x0,z0,x1,z1)=>{const L=Math.hypot(x1-x0,z1-z0),c=Math.floor(L/1.56);for(let i=0;i<c;i++){const t=(i+.5)/c;n.push([x0+(x1-x0)*t,z0+(z1-z0)*t,x0===x1])}};line(2,2,269,2);line(269,2,269,428);line(2,428,269,428);line(2,2,2,252);line(2,268,2,428);
 const s=new T.Shape([[-.6,0],[.6,0],[.6,.35],[.14,.8],[.1,4],[-.1,4],[-.14,.8],[-.6,.35]].map(p=>new T.Vector2(...p))),g=new T.ExtrudeGeometry(s,{depth:1.5,bevelEnabled:false});g.translate(0,0,-.75);const m=new T.InstancedMesh(g,M.twall,n.length),q=new T.Object3D();n.forEach(([x,z,v],i)=>{q.position.set(x+rr(-.02,.02),0,z);q.rotation.y=v?0:Math.PI/2;q.updateMatrix();m.setMatrixAt(i,q.matrix)});m.castShadow=m.receiveShadow=true;sc.add(m)}
{const k=new Kit(sc);// gate: two barriers with a holding box between them, guard hut
 for(const x of[2,24])for(const z of[254.5,265.5]){k.at(M.blockd,x,z,.9,.9,4.2)}k.box(C.steel,1.8,2.2,4.2,4.6,254.2,265.8);k.box(C.steel,1.95,2.05,.2,3.6,254.9,256.2);for(let i=0;i<7;i++)k.box(i%2?C.white:C.red,23.9,24.1,1,1.14,255+i*1.45,256.45+i*1.45);k.box(M.block,10,16,0,2.9,267.6,271.6);k.box(C.steel,9.6,16.4,2.9,3.1,267,272);k.box(C.screen,10.6,15.4,1.1,2.1,267.55,267.6);for(let i=0;i<6;i++)for(const z of[253,267])if(z<260||i>4)k.at(C.tan,5+i*3.2,z-1,1.2,1.2,1.4);k.end();words("RESTRICTED AREA",5.4,1,"#1b1b1b","#f1ede2",sc,-1.2,2.9,250,-Math.PI/2)}
// the CQB Lot: dark steel wall on a concrete foot, one sliding gate
{const k=new Kit(sc),{x0,z0,x1,z1,gate:[a,b]}=SITE.lot;const run=(X0,Z0,X1,Z1)=>{const v=X0===X1,L=v?Z1-Z0:X1-X0,n=Math.round(L/4);v?k.box(M.conc,X0-.3,X0+.3,0,.6,Z0,Z1):k.box(M.conc,X0,X1,0,.6,Z0-.3,Z0+.3);v?k.box(M.char,X0-.06,X0+.06,.6,3.6,Z0,Z1):k.box(M.char,X0,X1,.6,3.6,Z0-.06,Z0+.06);for(let i=0;i<=n;i++)k.at(C.dark,v?X0:X0+L*i/n,v?Z0+L*i/n:Z0,.24,.24,3.75)};
 run(x0,z0,x1,z0);run(x0,z0,x0,z1);run(x1,z0,x1,z1);run(x0,z1,a,z1);run(b,z1,x1,z1);for(const x of[a-.8,b+.8]){k.at(M.char,x,z1,1.6,2.2,6.4);k.box(lamp,x-.06,x+.06,.8,6,z1+1.1,z1+1.16)}k.box(M.char,a-1.6,b+1.6,5.2,6.6,z1-1.1,z1+1.1);k.box(redlamp,a-1.6,b+1.6,5.2,5.28,z1+1.1,z1+1.14);k.box(C.steel,a-9,a-.4,.1,3.4,z1-.5,z1-.4);for(const[x,z,v]of[[108,66,0],[108,72,0],[148,70,0],[118,104,0],[118,112,0],[140,106,0],[140,114,0],[112,30,1],[120,46,1],[146,30,1],[240,70,0],[240,60,0],[30,150,1],[60,152,1],[100,150,1],[150,150,1],[190,150,1],[250,146,0]])for(let i=-1;i<2;i++)k.at(M.conc,x+(v?i*2.1:0),z+(v?0:i*2.1),v?2:.6,v?.6:2,1.1);for(const[x,z]of[[156,140],[159,140],[156,133],[106,20],[109,20],[246,30]]){k.at(M.clad,x,z,2.44,6.06,2.6)}
 words("CQB LOT",6.4,1.05,null,"#e9e6dd",sc,(a+b)/2,5.95,z1+1.13);
 k.end()}
// signs where a drive leaves the street
[["HOSTAGE",74,82,0],["RAID",209,82,0],["ACTIVE SHOOTER",74,96,Math.PI],["INTEL",200,96,Math.PI]].forEach(([t,x,z,a])=>{const k=new Kit(sc);k.at(M.conc,x,z,3.4,.4,1.5);k.end();for(const f of[0,Math.PI])words(t,3,.7,null,"#e9e6dd",sc,x,.85,z+(f?-.21:.21),f)});
const LMP=[];{const k=new Kit(sc);const L=[[40,265,0,-1],[84,255,0,1],[120,265,0,-1],[150,255,0,1],[190,265,0,-1],[135.4,232,-1,0],[124.6,200,1,0],[135.4,176,-1,0],[124.6,148,1,0],[135.4,118,-1,0],[36,94.4,0,-1],[96,83.6,0,1],[160,94.4,0,-1],[236,83.6,0,1]];L.forEach(([x,z,a,b])=>{k.at(C.dark,x,z,.2,.2,7.5);k.box(C.dark,Math.min(x,x+a*2)-.09,Math.max(x,x+a*2)+.09,7.36,7.5,Math.min(z,z+b*2)-.09,Math.max(z,z+b*2)+.09);k.at(lamp,x+a*1.5,z+b*1.5,a?.9:.14,b?.9:.14,.04,7.32);glowSpot(sc,x+a*1.8,z+b*1.8,13,.14)});k.end()}
const front=(x,z)=>Object.keys(B).some(id=>{const b=B[id];if(b.in||b.turn===0&&b.style==="site"&&0)return false;const t=rad(b.turn),c=Math.cos(t),n=Math.sin(t),u=(x-b.at[0])*c-(z-b.at[1])*n,v=(x-b.at[0])*n+(z-b.at[1])*c;return v>0&&v<b.d/2+b.w*.55+20&&Math.abs(u)<b.w/2+8})||x>150&&x<240&&z>78&&z<104||x>186&&x<262&&z>272&&z<424;
{// pines: a drawn tree on three crossed cards, so the edges read as needles
 const c=document.createElement("canvas");c.width=512;c.height=1024;const g=c.getContext("2d");g.fillStyle="#3b2c1f";g.fillRect(250,60,12,960);
 for(let y=1000;y>14;y-=5){const f=(1000-y)/986,w=y>930?0:(1-f)**.85*225*(.72+.28*Math.abs(Math.sin(y*.047)));for(const s of[-1,1]){const L=w*rr(.72,1.06);if(L<4)continue;const dr=L*rr(.16,.34);for(let q=0;q<L;q+=2.6){const t=q/L,x=256+s*q,yy=y+dr*t*t-6*t;const v=.5+t*.6+rr(-.18,.18);g.strokeStyle=`rgb(${38*v|0},${54*v|0},${26*v|0})`;g.lineWidth=2;g.beginPath();g.moveTo(x,yy);g.lineTo(x+s*rr(2,9),yy+rr(3,13)*(1.15-t*.6));g.stroke();if(R()<.5){g.beginPath();g.moveTo(x,yy);g.lineTo(x+s*rr(3,10),yy-rr(1,6));g.stroke()}}}}
 const tx=new T.CanvasTexture(c);tx.encoding=T.sRGBEncoding;tx.anisotropy=4;const P=[],U=[],N=[];for(let i=0;i<3;i++){const a=i*Math.PI/3+.2,x=Math.cos(a)*3.1,z=Math.sin(a)*3.1,q=[[-x,0,-z,0,0],[x,0,z,1,0],[x,13,z,1,1],[-x,13,-z,0,1]];for(const j of[0,1,2,0,2,3]){P.push(...q[j].slice(0,3));U.push(...q[j].slice(3));const l=Math.hypot(q[j][0],q[j][2])||1;N.push(q[j][0]/l*.45,.85,q[j][2]/l*.45)}}
 const ge=new T.BufferGeometry();ge.setAttribute("position",new T.Float32BufferAttribute(P,3));ge.setAttribute("uv",new T.Float32BufferAttribute(U,2));ge.setAttribute("normal",new T.Float32BufferAttribute(N,3));const spots=[];
 for(let i=0;i<40000&&spots.length<620;i++){const x=rr(7,264),z=rr(7,423);const lt=SITE.lot;if(x>lt.x0-3&&x<lt.x1+3&&z<lt.z1+4||near(x,z,3.6)||front(x,z)||Math.sin(x*.05)+Math.cos(z*.043)+R()*1.6<.3)continue;spots.push([x,z,rr(.55,1)])}
 for(let i=0;i<60000&&spots.length<10500;i++){const x=rr(-300,570),z=rr(-290,720);if(x>-7&&x<278&&z>-7&&z<437||x<0&&Math.abs(z-260)<12)continue;spots.push([x,z,rr(.75,1.45)])}
 const m=mk({map:tx,alphaTest:.42,side:T.DoubleSide,roughness:1}),im=(m.onBeforeCompile=h=>{h.fragmentShader=h.fragmentShader.replace("#include <normal_fragment_begin>","vec3 normal=normalize(vNormal);vec3 geometryNormal=normal;")},new T.InstancedMesh(ge,m,spots.length)),q=new T.Object3D(),cc=new T.Color();spots.forEach(([x,z,s],i)=>{q.position.set(x,-.1,z);q.rotation.set(rr(-.03,.03),R()*6,rr(-.03,.03));q.scale.set(s*rr(.9,1.1),s*rr(.9,1.25),s*rr(.9,1.1));q.updateMatrix();im.setMatrixAt(i,q.matrix);const v=rr(.75,1.25);cc.setRGB(v*rr(.92,1.12),v,v*rr(.85,1));im.setColorAt(i,cc)});im.castShadow=im.receiveShadow=true;im.customDepthMaterial=new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking,map:tx,alphaTest:.42});sc.add(im)}
// sky dome
const SKY=(()=>{const mkS=(a,b,c)=>{const q=document.createElement("canvas");q.width=4;q.height=256;const g=q.getContext("2d"),l=g.createLinearGradient(0,0,0,256);l.addColorStop(0,a);l.addColorStop(.42,b);l.addColorStop(.5,c);l.addColorStop(1,c);g.fillStyle=l;g.fillRect(0,0,4,256);const t=new T.CanvasTexture(q);t.encoding=T.sRGBEncoding;return t};const t={day:mkS("#5b6874","#8b969e","#a3a9ab"),dark:mkS("#04060b","#0a0e17","#0c1018"),nv:mkS("#1a1f22","#23292b","#262c2e")};const m=new T.Mesh(new T.SphereGeometry(1400,32,24),new T.MeshBasicMaterial({map:t.day,side:T.BackSide,fog:false,toneMapped:false}));m.position.set(135,0,215);sc.add(m);return{set:k=>{m.material.map=t[k]}}})();
// ---- tunnel from Three Doors Row to the compound workshop
const TUN=new T.Group();sc.add(TUN);{const k=new Kit(TUN),p=SITE.tunnel;for(let i=1;i<p.length;i++){const[a,b]=p[i-1],[c,d]=p[i],L=Math.hypot(c-a,d-b),an=Math.atan2(d-b,c-a);k.rot(M.slab,(a+c)/2,(b+d)/2,an,L+1,2.4,-3.5,-3.3);for(const s of[-1,1])k.rot(M.blockd,(a+c)/2-Math.sin(an)*s*1.3,(b+d)/2+Math.cos(an)*s*1.3,an,L+.8,.2,-3.5,-.9);for(let q=4;q<L;q+=6)k.at(redlamp,a+(c-a)*q/L,b+(d-b)*q/L,.25,.25,.1,-1.1)}man(k,163,45,2.6,"bad",-3.3);for(let i=0;i<3;i++)man(k,153+i*1.2,29+i*1.75,.6,"team",-3.3);k.end()}

// ---- graded route through the test house
const ROUTE=B.test.route.map((r,n)=>{const f=n%2;const g=new T.Group();g.position.y=f*3.2+.1;BL.test.g[f].add(g);const m=new T.MeshBasicMaterial({color:"#ff5a2a",side:T.DoubleSide,fog:false});for(let i=1;i<r.length;i++){const[a,b]=r[i-1],[c,d]=r[i],L=Math.hypot(c-a,d-b),n=Math.max(1,Math.round(L/1.5)),an=Math.atan2(d-b,c-a);for(let q=0;q<n;q++){const t=(q+.5)/n,s=new T.Mesh(new T.ShapeGeometry(new T.Shape([[-.35,-.28],[.45,0],[-.35,.28],[-.15,0]].map(v=>new T.Vector2(...v)))),m);s.rotation.set(-Math.PI/2,0,-an);s.position.set(a+(c-a)*t,.04,b+(d-b)*t);g.add(s)}}return g});

// ---- views and controls
const face=(id,dist,h,side=0)=>{const b=B[id],r=BL[id].root;r.updateWorldMatrix(true,false);const p=new T.Vector3(side*dist,h,dist).applyMatrix4(r.matrixWorld),t=new T.Vector3(0,0,0).applyMatrix4(r.matrixWorld);return[[t.x,2,t.z],[p.x,h,p.z]]};
const V={site:{n:"Whole site",c:[[134,0,205],[-60,230,455]]},test:{n:"Test House",c:face("test",60,66,.2),ids:["test"]},train:{n:"Night House",c:face("train",48,60,.2),ids:["train"]},range:{n:"Night range",at:"train",c:null,ids:["train"]},mod:{n:"Shift Hall",c:face("mod",42,42,.3),ids:["mod"]},lot:{n:"CQB Lot",c:[[134,0,92],[62,92,212]]},canopy:{n:"Canopy House",c:face("canopy",32,40,-.3),ids:["canopy"]},arch:{n:"Arch Hangar",c:face("arch",32,38,-.3),ids:["arch"]},frame:{n:"Concrete Frame",c:face("frame",26,32,-.3),ids:["frame"]},row:{n:"Intel recovery",c:face("row",25,27,.35),ids:["row"]},raid:{n:"Raid",c:[[195,0,48],[172,54,104]],ids:["house","shop","guest","cells","gatehut"]},consul:{n:"Hostage",c:face("consul",30,33,.3),ids:["consul"]},station:{n:"Active shooter",c:face("station",42,44,.25),ids:["station"]},fuel:{n:"Fuel Stop",c:face("fuel",22,24,.3),ids:["fuel"]}};
{const b=BL.train.root;b.updateWorldMatrix(true,true);const q=(x,y,z)=>new T.Vector3(x-46,y,z-27.5).applyMatrix4(b.matrixWorld).toArray();V.range.c=[q(44,.4,9),q(91,10,16.5)]}
for(const k in V)if(V[k].ids&&k!=="raid"){const b=B[V[k].at||k];V[k].o=face(V[k].at||k,b.d/2+b.w*.55+8,7,.42);V[k].o[0][1]=3.5}V.test.o=[[137,1,306],[131,13,236]];V.train.o=[[70,1.5,240],[63,11,296]];V.site.o=V.site.c;V.mod.o=[[204,2,218],[172,11,268]];V.canopy.o=[[227,2.5,300],[190,6,329]];V.arch.o=[[222,3,350],[186,9,377]];V.frame.o=[[227,3.5,394],[199,8,425]];V.fuel.o=[[238,2,120],[218,6,90]];V.station.o=[[70,2,107],[28,8,78]];V.lot.o=V.lot.c;V.raid.o=[[195,3,46],[158,15,104]];
const deep=new T.Mesh(new T.PlaneGeometry(1800,1800),new T.MeshBasicMaterial({color:"#1b1814"}));deep.rotation.x=-Math.PI/2;deep.position.set(135,-7,215);deep.visible=false;sc.add(deep);
const UI={view:"site",cut:"out",light:"day",lay:0};
const tgt=new T.Vector3(),sp={r:1,th:0,ph:1};let need=1,tw=null;
const setCam=([t,p])=>{tgt.set(...t);const d=new T.Vector3(...p).sub(tgt);sp.r=d.length();sp.th=Math.atan2(d.x,d.z);sp.ph=Math.acos(d.y/sp.r)};
function place(){sp.ph=Math.max(.02,Math.min(1.54,sp.ph));sp.r=Math.max(4,Math.min(620,sp.r));const w=Math.max(1,1.25/cam.aspect),r=sp.r*w;cam.position.set(tgt.x+r*Math.sin(sp.ph)*Math.sin(sp.th),Math.max(1.2,tgt.y+r*Math.cos(sp.ph)),tgt.z+r*Math.sin(sp.ph)*Math.cos(sp.th));cam.lookAt(tgt)}
const LB=[];const lab=(t,g,x,y,z,k)=>{const d=document.createElement("div");d.className="lb "+k.c;d.textContent=t;$("labs").append(d);LB.push({d,v:g.localToWorld(new T.Vector3(x,y,z)),...k})};
sc.updateMatrixWorld(true);
for(const[id,n]of[["test","Tier One Test House"],["train","Night House and range"],["mod","Shift Hall"],["row","Intel recovery"],["canopy","Canopy House"],["arch","Arch Hangar"],["frame","Concrete Frame"],["fuel","Fuel Stop"],["consul","Hostage rescue"],["station","Active shooter"]])lab(n,BL[id].root,0,B[id].roofs[0][4]+7,0,{c:"big",site:1});
lab("Raid and capture",raid,0,12,0,{c:"big",site:1});lab("CQB Lot",sc,130,10,160,{c:"big",site:1});lab("Gate",sc,12,7,260,{c:"big",site:1});
for(const id in BL){const b=BL[id].b,v=b.in?"raid":id;b.floors.forEach((f,i)=>f.rooms.forEach(r=>{if(r[5]==="set")return;if(r[6])return;lab(r[0],BL[id].ctr,r[1]+r[3]/2,i*b.fh+1.2,r[2]+r[4]/2,{c:"rm",view:v,fl:i,a:r[3]*r[4]})}));if(b.in&&id!=="house")lab(b.name,BL[id].ctr,b.w/2,5,b.d/2,{c:"rm",view:"raid",fl:-1,a:99});(b.runs||[]).forEach(r=>lab(r.n+" "+r.name,BL[id].ctr,r.x+7,2,r.z+8,{c:"rm",view:v,fl:0,a:200}))}
LAYOUTS.forEach((l,i)=>l.rooms.forEach(r=>lab(r[0],LAY[i],r[1]+r[3]/2,1.4,r[2]+r[4]/2,{c:"rm",view:"mod",fl:0,lay:i,a:r[3]*r[4]*(l.traps.length?1:1)})));
const W0={wire:"Tripwire",plate:"Pressure plate",door:"Rigged door",beam:"Alarm beam",lights:"Lights-out trigger"};LAYOUTS.forEach((l,i)=>l.traps.forEach(([x,z,t])=>lab(W0[t],LAY[i],x,.6,z,{c:"tr",view:"mod",fl:0,lay:i,a:500})));
const sky={day:["#9ba2a5",300,1150],dark:["#070a10",120,700],nv:["#0b0f12",150,900]};
function apply(){const v=V[UI.view],ids=v.ids||[],hasUp=ids.some(i=>B[i].floors[1]);if(UI.cut==="up"&&!hasUp)UI.cut="down";for(const id in BL){const g=BL[id].g,on=ids.includes(id),c=on?UI.cut:"out",one=!B[id].floors[1];g[0].visible=true;g[1].visible=c!=="down";g[2].visible=c==="out"}
 LAY.forEach((g,i)=>g.visible=i===UI.lay);const under=UI.view==="row"&&UI.cut==="down"||UI.view==="raid"&&UI.cut==="down";grass.material.transparent=under;grass.material.opacity=under?.35:1;grass.material.depthWrite=!under;grass.material.needsUpdate=true;TUN.visible=under;deep.visible=under;
 const L=UI.light,day=L==="day",nv=L==="nv";const[f,a,b]=sky[L];SKY.set(L);sc.fog.color.set(f);sc.fog.near=a;sc.fog.far=b;hemi.intensity=day?1.0:nv?.42:.1;hemi.color.set(day?"#dfe8f0":"#8fa6c8");sun.intensity=day?2.1:nv?.5:.16;sun.color.set(day?"#f4e6d2":"#9db4dc");lamp.emissiveIntensity=day?1.3:2.2;spotM.opacity=day?0:nv?.5:.75;C.screen.emissiveIntensity=day?.6:1.3;rd.toneMappingExposure=day?.92:nv?1.5:1.15;
 if(!day&&ids.length&&UI.cut!=="out"){lamp.emissiveIntensity=.03;C.screen.emissiveIntensity=.25}
 IR.forEach(m=>m.visible=nv);document.body.dataset.light=L;
 document.querySelectorAll("[data-cut]").forEach(b=>{b.classList.toggle("on",b.dataset.cut===UI.cut);b.disabled=!ids.length&&b.dataset.cut!=="out"||b.dataset.cut==="up"&&!hasUp});document.querySelectorAll("[data-light]").forEach(b=>b.tagName==="BUTTON"&&b.classList.toggle("on",b.dataset.light===L));document.querySelectorAll("[data-view]").forEach(b=>b.classList.toggle("on",b.dataset.view===UI.view));document.querySelectorAll("[data-lay]").forEach(b=>b.classList.toggle("on",+b.dataset.lay===UI.lay));$("lays").hidden=UI.view!=="mod";
 const id=ids[0];$("cap").textContent=UI.view==="site"?"271 x 430 m, walled. One gate on the west side.":UI.view==="lot"?"247 x 148 m inside its own wall. Five real situations on one street, one gate.":UI.view==="range"?"8 lanes, targets out to 75 m, pitch black. White lines are infrared lasers, seen only in night vision.":B[id].sub+". "+B[id].one;need=1}
function go(k,jump,cut){const v=V[k];UI.view=k;UI.cut=cut||(k==="site"||k==="lot"?"out":"down");const a={t:tgt.clone(),s:{...sp}};setCam(UI.cut==="out"&&v.o||v.c);if(!jump&&!matchMedia("(prefers-reduced-motion:reduce)").matches){const b={t:tgt.clone(),s:{...sp}};let d=b.s.th-a.s.th;d=((d+Math.PI)%(2*Math.PI)+2*Math.PI)%(2*Math.PI)-Math.PI;tw={a,b,d,t0:performance.now()}}apply()}
function labels(){const w=cv.clientWidth,h=cv.clientHeight,used=[],p=new T.Vector3();const v=UI.view==="range"?"":UI.view;LB.filter(l=>{const on=l.site?UI.view==="site"||UI.view==="lot":l.view===v&&UI.cut!=="out"&&(l.fl<0||l.fl===(UI.cut==="up"?1:0))&&(l.lay===undefined||l.lay===UI.lay);if(!on)l.d.style.display="none";return on}).sort((a,b)=>(b.a||0)-(a.a||0)).forEach(l=>{p.copy(l.v).project(cam);const x=(p.x+1)/2*w,y=(1-p.y)/2*h;l.d.style.display="block";const bw=(l.w||(l.w=l.d.offsetWidth))/2+2,bh=11;const hide=p.z>1||x<bw||x>w-bw||y<20||y>h-14||used.some(u=>Math.abs(u[0]-x)<u[2]+bw&&Math.abs(u[1]-y)<u[3]+bh);if(hide){l.d.style.display="none";return}used.push([x,y,bw,bh]);l.d.style.transform=`translate(${x-bw}px,${y-bh}px)`})}
function draw(){const w=cv.clientWidth,h=cv.clientHeight;const pr=rd.getPixelRatio();if(cv.width!==Math.floor(w*pr)||cv.height!==Math.floor(h*pr)){rd.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix()}place();rd.render(sc,cam);labels()}
function loop(n){if(tw){const t=Math.min(1,(n-tw.t0)/900),e=t*t*(3-2*t);tgt.lerpVectors(tw.a.t,tw.b.t,e);sp.r=tw.a.s.r+(tw.b.s.r-tw.a.s.r)*e;sp.ph=tw.a.s.ph+(tw.b.s.ph-tw.a.s.ph)*e;sp.th=tw.a.s.th+tw.d*e;if(t===1)tw=null;need=1}if(need){need=0;draw()}if(!window.HOLD)requestAnimationFrame(loop)}
const pt=new Map();let pin=0;cv.addEventListener("contextmenu",e=>e.preventDefault());
cv.addEventListener("pointerdown",e=>{cv.setPointerCapture(e.pointerId);pt.set(e.pointerId,[e.clientX,e.clientY,e.button===2||e.shiftKey]);tw=null;pin=0});
cv.addEventListener("pointermove",e=>{const o=pt.get(e.pointerId);if(!o)return;const dx=e.clientX-o[0],dy=e.clientY-o[1];o[0]=e.clientX;o[1]=e.clientY;const pan=(x,y)=>{const s=sp.r/cv.clientHeight,c=Math.cos(sp.th),n=Math.sin(sp.th);tgt.x-=(x*c+y*n)*s;tgt.z-=(-x*n+y*c)*s};
 if(pt.size===1){if(o[2])pan(dx,dy);else{sp.th-=dx*.006;sp.ph-=dy*.005}}else{const[a,b]=[...pt.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(pin)sp.r*=pin/d;pin=d;pan(dx/2,dy/2)}need=1});
for(const n of["pointerup","pointercancel"])cv.addEventListener(n,e=>{pt.delete(e.pointerId);pin=0});cv.addEventListener("wheel",e=>{e.preventDefault();tw=null;sp.r*=Math.exp(e.deltaY*.001);need=1},{passive:false});
$("views").innerHTML=Object.keys(V).map(k=>`<button data-view="${k}">${V[k].n}</button>`).join("");$("lays").innerHTML="<span>Layout</span>"+LAYOUTS.map((l,i)=>`<button data-lay="${i}">${l.name}</button>`).join("");
document.addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;const d=b.dataset;if(d.view)go(d.view);if(d.cut){const w=UI.cut==="out";UI.cut=d.cut;if(w!==(d.cut==="out")&&UI.view!=="site"&&UI.view!=="lot"){const c=UI.cut;go(UI.view,0,c)}else apply()}if(d.light&&b.id!=="x"){UI.light=d.light;apply()}if(d.lay){UI.lay=+d.lay;apply()}if(d.fly){UI.light=d.lt||UI.light;go(d.fly);$("wrap").scrollIntoView({behavior:"smooth",block:"start"})}});
const wro=new ResizeObserver(()=>{need=1});wro.observe(cv);
window.BSV={UI,V,go,apply,draw,setCam,sc,rd,cam,BL};
go("site",1);$("load").remove();draw();requestAnimationFrame(loop);if(document.fonts)document.fonts.ready.then(()=>{LB.forEach(l=>l.w=0);need=1});
}
