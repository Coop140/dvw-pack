const S=require("./spec.js");let bad=0,n={rooms:0,doors:0,plans:0};const err=(b,m)=>{bad++;console.log("FAIL",b,m)};
function chk(id,fl,up,b){n.plans++;n.rooms+=fl.rooms.length;n.doors+=fl.doors.length;const E=1e-6,R=fl.rooms;
 R.forEach((a,i)=>R.slice(i+1).forEach(c=>{if(a[1]<c[1]+c[3]-E&&c[1]<a[1]+a[3]-E&&a[2]<c[2]+c[4]-E&&c[2]<a[2]+a[4]-E)err(id,"overlap "+a[0]+"/"+c[0])}));
 R.forEach(r=>{if(b&&(r[1]<-E||r[2]<-E||r[1]+r[3]>b.w+E||r[2]+r[4]>b.d+E))err(id,"outside "+r[0]);if(r[5]==="hall"&&Math.min(r[3],r[4])<2.4)err(id,"thin hall "+r[0])});
 const q=S.solve(fl);q.D.forEach(o=>{if(!o.wall)return err(id,"door not on wall "+[o.x,o.z]);const t=o.ax==="x"?o.z:o.x;
  o.wall.j.concat([o.wall.a,o.wall.b]).forEach(j=>{/* a junction inside the opening */if(j>t-o.w/2+E&&j<t+o.w/2-E)err(id,"door on junction "+[o.x,o.z])});
  [o.wall.a,o.wall.b].forEach(j=>{if(!(o.k[0]==="o")&&Math.abs(j-t)<o.w/2+.14)err(id,"door too near corner "+[o.x,o.z])});
  // perpendicular walls touching this wall near the door
  q.W.forEach(w=>{if(w.ax!==o.ax&&(Math.abs(w.a-(o.ax==="x"?o.x:o.z))<E||Math.abs(w.b-(o.ax==="x"?o.x:o.z))<E)&&Math.abs(w.c-t)<o.w/2+(o.k[0]==="o"?0:.12)-E)err(id,"wall meets door "+[o.x,o.z])});
  if(o.s){const r=o.into;if(r&&(r[5]==="stair"||r[5]==="down")&&o.other&&o.other[5]!=="hall"&&o.other[5]!=="stair")err(id,"swings into stairs "+[o.x,o.z]+" "+r[0]+" <- "+o.other[0]);
   if(r&&(o.sweep[0]<r[1]-E||o.sweep[1]<r[2]-E||o.sweep[2]>r[1]+r[3]+E||o.sweep[3]>r[2]+r[4]+E))err(id,"leaf leaves room "+[o.x,o.z]);
   (fl.stairs||[]).forEach(s=>{const k=[s[0],s[1],s[0]+2.6,s[1]+4.8];if(o.sweep[0]<k[2]&&k[0]<o.sweep[2]&&o.sweep[1]<k[3]&&k[1]<o.sweep[3])err(id,"leaf hits stairs "+[o.x,o.z])});
   if(r&&r[5]==="hall")console.log("note",id,"into hall",r[0],[o.x,o.z],"clear",(Math.min(r[3],r[4])-1).toFixed(1))}
  q.D.forEach(p=>{if(p!==o&&p.sweep&&o.sweep&&o.x*1e3+o.z>p.x*1e3+p.z&&o.sweep[0]<p.sweep[2]-E&&p.sweep[0]<o.sweep[2]-E&&o.sweep[1]<p.sweep[3]-E&&p.sweep[1]<o.sweep[3]-E)err(id,"leaves clash "+[o.x,o.z]+" "+[p.x,p.z])})});
 (fl.stairs||[]).forEach(s=>{const r=R.find(r=>s[0]>=r[1]+.1&&s[1]>=r[2]+.1&&s[0]+2.6<=r[1]+r[3]-.1&&s[1]+4.8<=r[2]+r[4]-.1);if(!r)err(id,"stairs do not fit "+s)});
 const seen=new Set();if(up)R.forEach(r=>{if(r[5]==="stair"&&up.stairs.some(s=>s[0]+1.3>r[1]&&s[0]+1.3<r[1]+r[3]&&s[1]+2>r[2]&&s[1]+2<r[2]+r[4]))seen.add(r)});
 let g=1;while(g){g=0;q.D.forEach(o=>{if(!o.wall)return;const a=!o.A||seen.has(o.A),c=!o.B||seen.has(o.B);if(!up&&(!o.A||!o.B)||a&&o.A||c&&o.B)[o.A,o.B].forEach(r=>{if(r&&!seen.has(r)){seen.add(r);g=1}})})}
 R.forEach(r=>{if(!seen.has(r))err(id,"cannot reach "+r[0])});if(up)q.D.forEach(o=>{if(o.wall&&(!o.A||!o.B))err(id,"upper door to nowhere "+[o.x,o.z])})}
for(const k in S.B){const b=S.B[k];b.floors.forEach((f,i)=>chk(k+"/"+i,f,i?b.floors[i-1]:null,b))}
S.LAYOUTS.forEach(l=>{chk("mod:"+l.name,l,null,null);l.rooms.forEach(r=>{if(r[1]+l.off[0]<1.2||r[2]+l.off[1]<1.2||r[1]+r[3]+l.off[0]>70.8||r[2]+r[4]+l.off[1]>42.8)err(l.name,"no walk space "+r[0])})});
// roof columns (same grid as scene.js) must not stand in a doorway or on stairs
for(const k in S.B){const b=S.B[k];b.roofs.filter(r=>r[7]&&r[6]!=="hangar").forEach(([x,z,w,d,,,ax])=>{const nx=Math.max(1,Math.round(w/9)),nz=ax==="slab"?Math.max(1,Math.round(d/12)):1;for(let i=0;i<=nx;i++)for(let j=0;j<=nz;j++){const u=x+.5+(w-1)*i/nx,v=z+.5+(d-1)*j/nz;b.floors.forEach(f=>{S.solve(f).D.forEach(o=>{const r=(o.w||1)/2+.4;if(o.ax==="x"?Math.abs(v-o.z)<r&&Math.abs(u-o.x)<1.3:Math.abs(u-o.x)<r&&Math.abs(v-o.z)<1.3)err(k,"column in doorway "+[o.x,o.z])});(f.stairs||[]).forEach(q=>{if(u>q[0]-.4&&u<q[0]+3&&v>q[1]-.4&&v<q[1]+5.2)err(k,"column on stairs")})})}})}
// site: rotated footprints stay in the plot and do not touch each other or the roads
const foot=[];for(const k in S.B){const b=S.B[k];if(b.in)continue;foot.push([k,b.at,b.turn,(b.yard||[b.w,b.d])[0],(b.yard||[b.w,b.d])[1]])}foot.push(["raid",S.SITE.raid.at,S.SITE.raid.turn,62,56]);
const cor=([k,[x,z],t,w,d],m=0)=>{t*=Math.PI/180;return[[-1,-1],[1,-1],[1,1],[-1,1]].map(([a,b])=>{const u=a*(w/2+m),v=b*(d/2+m);return[x+u*Math.cos(t)+v*Math.sin(t),z-u*Math.sin(t)+v*Math.cos(t)]})};
const inside=(p,q)=>{let s=0;for(let i=0;i<4;i++){const a=q[i],b=q[(i+1)%4],c=(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]);if(s&&c*s<0)return false;s=c||s}return true};
foot.forEach((f,i)=>{cor(f).forEach(p=>{if(p[0]<8||p[0]>263||p[1]<8||p[1]>422)err(f[0],"too near the wall "+p.map(v=>v.toFixed(0)))});foot.forEach((g,j)=>{if(i!==j){const c=cor(g,6);const a=cor(f);for(let t=0;t<4;t++)for(let u=0;u<=20;u++){const p=[a[t][0]+(a[(t+1)%4][0]-a[t][0])*u/20,a[t][1]+(a[(t+1)%4][1]-a[t][1])*u/20];if(inside(p,c)){err(f[0],"within 6 m of "+g[0]);return}}}});
 S.SITE.roads.forEach(r=>{for(let i=1;i<r.p.length;i++)for(let u=0;u<=40;u++){const p=[0,1].map(q=>r.p[i-1][q]+(r.p[i][q]-r.p[i-1][q])*u/40);if(inside(p,cor(f,r.w/2+1.5))){err(f[0],"on "+r.n);return}}})});
const hw={wire:"must sit in a doorway or hall"};// every Shift Hall layout and its door swings must fit inside the concrete ring with 1.2 m to walk around
{const[x,z,w,d]=S.B.mod.ring;S.LAYOUTS.forEach(l=>{const a=Math.min(...l.rooms.map(r=>r[1]))+l.off[0],b=Math.max(...l.rooms.map(r=>r[1]+r[3]))+l.off[0],c=Math.min(...l.rooms.map(r=>r[2]))+l.off[1],e=Math.max(...l.rooms.map(r=>r[2]+r[4]))+l.off[1];if(a-x<1.2||x+w-b<1.2||c-z<1.2||z+d-e<1.2)err("mod","layout too close to the ring: "+l.name+" "+[a-x,x+w-b,c-z,z+d-e])})}
console.log(n,bad?bad+" FAILS":"ALL PASS");process.exit(bad?1:0)
