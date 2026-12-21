// DVW Black Site, concept v1. One source for the 3D model, the floor plans and the checks.
// Metres. Building coordinates: x to the right, z down the page, 0,0 = back left corner, the front is the z = d side.
// room: [name, x, z, w, d, tag]   door: [x, z, kind]  kind: none = 1.00 m game door, "o3" = 3 m open, "r4" = 4 m roll-up, "h" = hidden door (1.00 m)
// site: x east, z south from the plot's north-west corner; turn is in degrees, 0 = the front faces south
(function(root){
const bays=(()=>{ // eight quick-run layouts in 14 x 16 m, y = distance from the start hall
 const L=[
 ["Corners",[["Corner 1",0,0,7,8],["Big corner",0,8,14,8],["Corner 2",7,0,7,8]],[[2,0],[4,8],[11,8],[12,0]]],
 ["Long hall",[["Hall",0,0,3,16,"hall"],["End room",3,10,11,6],["Middle room",3,5,11,5],["Last room",3,0,11,5]],[[1.5,0],[3,13],[3,7.5],[9,10],[6,5],[11,0]]],
 ["T hall",[["Stem",5.5,0,3,8,"hall"],["T hall",0,8,14,3,"hall"],["Left",0,0,5.5,8],["Right",8.5,0,5.5,8],["Back left",0,11,7,5],["Back right",7,11,7,5]],[[7,0],[7,8],[2.5,8],[11,8],[3.5,11],[10.5,11],[11.5,0]]],
 ["Apartment",[["Living room",0,0,8,6,"living"],["Kitchen",8,0,6,6,"kitchen"],["Hall",0,6,14,2.5,"hall"],["Bedroom 1",0,8.5,6,7.5,"bed"],["Bath",6,8.5,3,7.5,"bath"],["Bedroom 2",9,8.5,5,7.5,"bed"]],[[3,0],[4,6],[11,6],[3,8.5],[7.5,8.5],[11.5,8.5],[12.5,0]]],
 ["Closets",[["Front room",0,0,6,6],["Closet",0,6,3,3],["Pass room",3,6,3,3],["Back room",0,9,14,7],["Side pass",6,6,8,3],["Side room",6,0,8,6]],[[3,0],[1.5,6],[4.5,6],[4.5,9],[10,9],[12,6],[10,0]]],
 ["Big room",[["Way in",0,0,5,4],["Office",5,0,4,4,"office"],["Way out",9,0,5,4],["Big room",0,4,14,12,"cover"]],[[2.5,0],[2.5,4],[7,4],[11.5,4],[11.5,0]]],
 ["Switchback",[["Hall in",0,0,3,13,"hall"],["Back hall",0,13,14,3,"hall"],["Hall out",11,0,3,13,"hall"],["Inner 1",3,0,8,6.5],["Inner 2",3,6.5,8,6.5]],[[1.5,0],[1.5,13],[12.5,13],[3,10],[11,3],[7,6.5],[12.5,0]]],
 ["Hostage",[["Front left",0,0,7,5],["Way out",7,0,7,5],["Side hall",0,5,5,11],["Hostage room",5,5,9,6,"hostage"],["Far room",5,11,9,5]],[[3.5,0],[2.5,5],[5,13],[9,11],[10,5],[10.5,0]]]];
 const rooms=[],doors=[],runs=[];
 L.forEach(([n,R,D],i)=>{const ox=(i%4)*14,s=i<4;const fz=(y,h)=>s?34-y-h:39+y;
  R.forEach(([a,x,y,w,d,t])=>rooms.push([a,ox+x,fz(y,d),w,d,t||"room",i+1]));D.forEach(([x,y])=>doors.push([ox+x,s?34-y:39+y]));
  runs.push({n:i+1,name:n,x:ox,z:s?18:39,w:14,d:16})});
 return{rooms,doors,runs}})();

const B={
test:{name:"Tier One Test House",short:"TEST HOUSE",w:64,d:44,at:[64,338],turn:180,style:"t1",fh:3.2,
 sub:"64 x 44 m, 2 floors",one:"One way in, one way out. Six graded phases back to back, no walk-throughs first.",
 floors:[{rooms:[
  ["Kit up",0,36,14,8,"kit"],["Briefing",14,36,12,8,"brief"],["Check-in",26,36,14,8,"desk"],["Results",40,36,16,8,"brief"],["Exit stairs",56,36,8,8,"stair"],
  ["1 Shooting standard",0,0,12,36,"range"],["2 Hallway",12,33,28,3,"hall"],["2A",12,24,9,9,"room"],["2B",21,24,9,9,"room"],["2C",30,24,10,9,"room"],["2 Long hall",40,12,3,24,"hall"],
  ["3A",28,12,12,12,"cover"],["3B",12,18,16,6,"room"],["3C",12,12,16,6,"room"],
  ["Blackout",12,0,5,12,"dark"],["4 Dark hall",17,7,26,2.5,"hall"],["4A",17,0,8,7,"dark"],["4B",25,0,9,7,"dark"],["4C",34,0,9,7,"dark"],["4D",17,9.5,13,2.5,"dark"],["4E",30,9.5,13,2.5,"dark"],
  ["5 Stairwell",43,0,9,12,"stair"],["Role players",52,0,12,12,"bench"],["Target store",43,12,21,12,"store"],["Test control",43,24,21,12,"control"]],
  doors:[[33,44],[26,40],[14,40],[6,36],[40,40],[12,34.5],[16,33],[25.5,33],[35,33],[30,28],[40,34.5,"o2.6"],[40,18],[28,21],[18,18],[14,12],[17,8.25],[21,7],[29.5,7],[38.5,7],[23,9.5],[36,9.5],[43,8.25],[52,9],[58,12],[53,24],[43,30],[48,36],[56,41],[48,44],[64,41],[64,6]],
  stairs:[[49.1,2.2,"N"],[57.2,37.2,"N"]]},
 {rooms:[["Landing",43,0,9,12,"stair"],["6 Upper hall",52,0,3,36,"hall"],["6A",43,12,9,12,"living"],["6B",43,24,9,12,"bed"],["6C",55,0,9,12,"office"],["6D",55,12,9,10,"room"],["6 Hostage room",55,22,9,14,"hostage"],["Watch room",43,36,13,8,"control"],["Exit stairs",56,36,8,8,"stair"]],
  doors:[[52,9],[52,16],[52,30],[55,6],[55,17],[55,27],[53.5,36],[56,43],[59,36],[59,22]],stairs:[]}],
 roofs:[[0,0,43,44,5.2,3.2,"x"],[43,0,21,44,8.2,2.4,"z"]],canopy:[33,44],
 route:[[[33,46],[33,40],[20,40],[7,41],[6,33],[13,34.5],[38,34.5],[41.5,33],[41.5,18],[34,18],[28,21],[20,21],[18,18],[14.5,14],[14.5,8.25],[43,8.25],[47,8.25],[49.6,7.6]],[[49.6,8.3],[52,9],[53.5,12],[53.5,27],[59,28],[59,36],[58.2,41]]],
 phases:["Shooting standard at 27 m","Hallways and corners","Linked rooms","Dark floor, night vision only","Stairwell, fight upward","Hostage floor, one chance"]},

train:{name:"Night House",short:"NIGHT HOUSE",w:84,d:55,at:[190,330],turn:180,style:"t1",fh:3.2,
 sub:"84 x 55 m, 1 floor",one:"Eight quick runs off one start hall, plus a 50 m night range. Every light can be cut, one run at a time or the whole building.",
 floors:[{rooms:[["Night range",0,0,66,18,"range"],["Range ready room",66,0,18,18,"bench"],["Night vision issue",56,18,14,16,"kit"],["Ready room",70,18,14,16,"brief"],["Light lock",56,34,6,5,"dark"],["Main hall",62,34,22,5,"hall"],["Light control",56,39,12,8,"control"],["Review room",56,47,12,8,"brief"],["Front hall",68,39,16,16,"desk"],["Start hall",0,34,56,5,"hall"],...bays.rooms],
  doors:[[76,55],[76,39],[62,36.5],[56,36.5],[77,34],[66,34],[70,26],[75,18],[66,8.5],[65,39],[68,51],[62,47],[84,36.5],[84,9],[0,36.5],...bays.doors],stairs:[]}],
 roofs:[[0,0,84,18,5.4,2,"x"],[0,18,56,37,6,3.4,"x"],[56,18,28,37,8.4,2.6,"z"]],canopy:[76,55],runs:bays.runs},

mod:{name:"Shift Hall",short:"SHIFT HALL",w:72,d:44,at:[68,186],turn:0,style:"shed",fh:3.2,
 sub:"72 x 44 m, 9 m clear inside",one:"A steel hall with plywood walls that change. New floor plan, new traps, nobody sees it before the run.",
 floors:[{rooms:[["Set floor",0,0,72,34,"set"],["Panel store",0,34,16,10,"store"],["Layout control",16,34,12,10,"control"],["Briefing",28,34,14,10,"brief"],["Review room",42,34,14,10,"brief"],["Prop store",56,34,16,10,"store"]],
  doors:[[8,44,"r4"],[8,34,"r4"],[64,44,"r4"],[64,34,"r4"],[35,44],[35,34],[28,39],[42,39],[49,34],[0,17],[72,17]],stairs:[]}],
 roofs:[[0,0,72,44,9,3.4,"x"]],canopy:[35,44]},

consul:{name:"Consulate",short:"CONSULATE",w:34,d:24,at:[70,92],turn:84,style:"site",fh:3.2,job:"Hostage rescue",
 sub:"34 x 24 m, 2 floors",one:"Hostages move between six rooms, so the last run tells you nothing about this one.",
 floors:[{rooms:[["Visa room",0,14,11,10,"desk"],["Public hall",11,14,12,10,"wait"],["Guard room",23,14,11,5,"office"],["Waiting room",23,19,11,5,"wait"],["Hall",0,11,26,3,"hall"],["Records",0,0,9,11,"store"],["Kitchen",9,0,8,11,"kitchen"],["Meeting room",17,0,9,11,"brief"],["Stairs",26,5,8,9,"stair"],["Back store",26,0,8,5,"store"]],
  doors:[[17,24],[11,19],[23,16.5],[23,21.5],[17,14],[4,11],[13,11],[21,11],[26,12.5],[26,2.5],[0,5],[13,0]],stairs:[[31.2,5.4,"N"]]},
 {rooms:[["Ambassador",0,14,11,10,"office"],["Hostage room",11,14,12,10,"hostage"],["Secure room",23,14,11,10,"store"],["Upper hall",0,11,26,3,"hall"],["Office",0,0,9,11,"office"],["Comms room",9,0,8,11,"server"],["Bunk room",17,0,9,11,"bed"],["Landing",26,5,8,9,"stair"],["Roof store",26,0,8,5,"store"]],
  doors:[[5,14],[17,14],[23,19],[4,11],[13,11],[21,11],[26,12.5],[26,2.5]],stairs:[]}],roofs:[[0,0,34,24,6.5,0,"flat"]],yard:[52,54]},

station:{name:"Station and Shops",short:"STATION",w:64,d:36,at:[202,196],turn:-90,style:"site",fh:4.2,job:"Active shooter",
 sub:"64 x 36 m, 1 floor, 8 ways in",one:"Crowds, noise, eight ways in and one shooter who keeps moving. Stop them, then treat and clear.",
 floors:[{rooms:[["Concourse",0,14,64,10,"wait"],["Cafe",0,24,14,12,"cafe"],["Shop",14,24,10,12,"shop"],["Main entry",24,24,12,12,"open"],["Pharmacy",36,24,10,12,"shop"],["Restaurant",46,24,10,12,"cafe"],["Kitchen",56,24,8,12,"kitchen"],["Office",0,0,10,14,"office"],["Staff hall",10,0,3,14,"hall"],["Stock 1",13,0,9,7,"store"],["Stock 2",13,7,9,7,"store"],["Loading",22,0,10,6,"store"],["Toilets",22,6,10,8,"bath"],["Waiting hall",32,0,18,14,"wait"],["Plant room",50,0,14,7,"store"],["Security",50,7,14,7,"control"]],
  doors:[[28,36],[32,36],[30,24,"o6"],[7,24,"o4"],[19,24,"o3"],[41,24,"o3"],[51,24,"o4"],[56,30],[64,30],[7,36],[0,19],[64,19],[5,14],[11.5,14],[11.5,0],[13,3],[13,10],[10,7],[27,14],[27,0,"r4"],[22,3],[41,14,"o6"],[57,14],[57,7],[64,3]],stairs:[]}],roofs:[[0,0,64,14,4.8,0,"flat"],[0,14,64,10,6.6,0,"flat"],[0,24,64,12,4.8,0,"flat"]]},

row:{name:"Three Doors Row",short:"THREE DOORS",w:39,d:14,at:[130,30],turn:4,style:"site",fh:3,job:"Intel recovery",
 sub:"39 x 14 m, 3 joined houses, 2 floors",one:"Three front doors and one real target house. Hidden doors join them and a tunnel leaves the last one.",
 floors:[{rooms:[["Print shop",0,6,8,8,"shop"],["Stairs A",8,6,5,8,"stair"],["Paper store",0,0,8,6,"store"],["Back A",8,0,5,6,"room"],["Living room",13,6,8,8,"living"],["Stairs B",21,6,5,8,"stair"],["Kitchen",13,0,8,6,"kitchen"],["Back B",21,0,5,6,"room"],["Front room",26,6,8,8,"room"],["Stairs C",34,6,5,8,"stair"],["Server room",26,0,8,6,"server"],["Tunnel stairs",34,0,5,6,"down"]],
  doors:[[3,14],[8,7],[3,6],[8,3],[4,0],[16,14],[21,7],[17,6],[21,3],[17,0],[29,14],[34,7],[30,6],[34,3],[13,3,"h"]],stairs:[[10.1,8.8,"N"],[23.1,8.8,"N"],[36.1,8.8,"N"]]},
 {rooms:[["Bedroom A",0,6,8,8,"bed"],["Landing A",8,6,5,8,"stair"],["Dark room",0,0,8,6,"store"],["Bath A",8,0,5,6,"bath"],["Bedroom B",13,6,8,8,"bed"],["Landing B",21,6,5,8,"stair"],["Study",13,0,8,6,"office"],["Bath B",21,0,5,6,"bath"],["Bunk room",26,6,8,8,"bed"],["Landing C",34,6,5,8,"stair"],["Phone room",26,0,8,6,"office"],["Bath C",34,0,5,6,"bath"]],
  doors:[[8,7],[4,6],[9.5,6],[21,7],[17,6],[22.5,6],[34,7],[30,6],[35.5,6],[26,3,"h"]],stairs:[]}],roofs:[[0,0,13,14,6.2,0,"flat"],[13,0,13,14,6.2,2.6,"x"],[26,0,13,14,6.8,0,"flat"]]},

house:{name:"Compound main house",short:"COMPOUND",w:22,d:18,at:[-6,-12],in:"raid",turn:0,style:"mud",fh:3,job:"Raid and capture",
 sub:"62 x 56 m walled yard, 5 buildings",one:"Two gates, five buildings and a target who runs for the tunnel. Hit it from outside, inside or below.",
 floors:[{rooms:[["Entry",9,10,4,8,"hall"],["Guest room",0,9,9,9,"living"],["Dining",13,9,9,9,"cafe"],["Kitchen",0,0,9,9,"kitchen"],["Stairs",9,0,4,10,"stair"],["Store",13,0,9,9,"store"]],doors:[[11,18],[9,15],[13,15],[4.5,9],[10,10],[13,1.2],[18,9],[4,0]],stairs:[[10.2,1.4,"N"]]},
 {rooms:[["Upper hall",9,0,4,18,"stair"],["Family room",0,9,9,9,"bed"],["Target's room",13,9,9,9,"bed"],["Bedroom",0,0,9,9,"bed"],["Office",13,0,9,9,"office"]],doors:[[9,14],[13,14],[9,7.6],[13,7.6]],stairs:[]}],roofs:[[0,0,22,18,6.5,0,"flat"]]},
shop:{name:"Workshop",w:16,d:10,at:[20,-20],in:"raid",turn:0,style:"mud",fh:3.4,floors:[{rooms:[["Workshop",0,0,11,10,"bench"],["Tunnel stairs",11,0,5,10,"down"]],doors:[[5,10,"r4"],[11,7]],stairs:[]}],roofs:[[0,0,16,10,4,0,"flat"]]},
guest:{name:"Guest house",w:14,d:9,at:[-21,14],in:"raid",turn:90,style:"mud",fh:3,floors:[{rooms:[["Bunk room",0,0,7,9,"bed"],["Weapons room",7,0,7,9,"store"]],doors:[[3,9],[7,4],[14,4.5]],stairs:[]}],roofs:[[0,0,14,9,3.4,0,"flat"]]},
cells:{name:"Cells",w:12,d:8,at:[22,2],in:"raid",turn:-90,style:"mud",fh:3,floors:[{rooms:[["Guard",0,0,4,8,"office"],["Cell 1",4,0,4,5,"bath"],["Cell 2",8,0,4,5,"hostage"],["Cell hall",4,5,8,3,"hall"]],doors:[[2,8],[4,6.5],[6,5],[10,5]],stairs:[]}],roofs:[[0,0,12,8,3.4,0,"flat"]]},
gatehut:{name:"Gate hut",w:6,d:5,at:[11,23],in:"raid",turn:0,style:"mud",fh:3,floors:[{rooms:[["Gate hut",0,0,6,5,"office"]],doors:[[0,2.5]],stairs:[]}],roofs:[[0,0,6,5,3.4,0,"flat"]]}
};
const LAYOUTS=[ // plywood layouts for the Shift Hall's set floor; off = where they sit in the hall
{name:"House",off:[18,6],rooms:[["Hall",14,0,3,22,"hall"],["Living room",0,15,14,7,"living"],["Kitchen",0,8,14,7,"kitchen"],["Bedroom",0,0,14,8,"bed"],["Front room",17,11,11,11,"room"],["Family room",17,0,11,11,"living"],["Back store",28,0,8,14,"store"],["Last room",28,14,8,8,"hostage"]],doors:[[15.5,22],[14,18],[14,11],[14,4],[17,16],[17,5],[28,5],[28,18],[32,14],[15.5,0]],traps:[[15.5,13,"wire"],[22,5,"plate"],[32,14,"door"]]},
{name:"Office",off:[14,5],rooms:[["Reception",16,18,12,6,"desk"],["South hall",0,15,44,3,"hall"],["West hall",0,9,3,6,"hall"],["East hall",41,9,3,6,"hall"],["North hall",0,6,44,3,"hall"],["Records",3,9,12,6,"store"],["Server room",15,9,14,6,"server"],["Break room",29,9,12,6,"cafe"],["Office 1",0,18,8,6,"office"],["Office 2",8,18,8,6,"office"],["Office 3",28,18,8,6,"office"],["Office 4",36,18,8,6,"office"],["Office 5",0,0,11,6,"office"],["Office 6",11,0,11,6,"office"],["Office 7",22,0,11,6,"office"],["Boardroom",33,0,11,6,"brief"]],doors:[[22,24],[22,18],[4,18],[12,18],[32,18],[40,18],[1.5,15,"o2.6"],[1.5,9,"o2.6"],[42.5,15,"o2.6"],[42.5,9,"o2.6"],[9,15],[22,9],[35,15],[5,6],[16,6],[27,6],[38,6]],traps:[[14,16.5,"beam"],[38,6,"door"],[28,7.5,"lights"]]},
{name:"Aircraft and train",off:[14,5],plane:true,rooms:[["Cockpit",0,1,3,4,"room"],["Galley",3,1,3,4,"room"],["Cabin",6,1,24,4,"seats"],["Rear galley",30,1,4,4,"room"],["Train car 1",0,17,14,3,"seats2"],["Train car 2",14,17,14,3,"seats2"],["Train car 3",28,17,14,3,"seats2"]],doors:[[3,3],[6,3],[30,3],[4.5,5],[32,5],[14,18.5],[28,18.5],[3,20],[11,20],[17,20],[25,20],[31,20],[39,20]],traps:[[18,3,"wire"],[28,18.5,"door"]]},
{name:"Trap maze",off:[18,5],rooms:[0,1,2].flatMap(r=>[0,1,2,3].map(c=>["Cell "+(r*4+c+1),c*9,r*8,9,8,(r+c)%3?"room":"cover"])),doors:[[4.5,24],[9,20],[13.5,16],[18,12],[22.5,16],[27,20],[31.5,16],[22.5,8],[18,4],[9,4],[4.5,8],[4.5,16,"h"],[31.5,8],[36,4]],traps:[[9,20,"wire"],[15,11,"plate"],[22.5,16,"door"],[22.5,12,"lights"],[13,4,"beam"],[5,12,"plate"],[31.5,16,"wire"]]}];

const SITE={plot:[271,430],raid:{at:[200,104],turn:-92,w:62,d:56},
 roads:[{n:"Gate road",w:7,p:[[-30,260],[6,260],[60,259],[130,260],[146,261],[156,271]]},{n:"Main road",w:7,p:[[130,260],[130,200],[130,140],[130,64]]},{n:"Turnaround",w:5.5,p:[[130,66],[124.84,59.37],[121.91,55.95],[121.01,51.53],[122.37,47.23],[125.64,44.13],[130.0,43.0],[134.36,44.13],[137.63,47.23],[138.99,51.53],[138.09,55.95],[135.16,59.37],[130,66]]}],
 drives:[["test",[63,258],[63,312]],["train",[156,268],[156,298]],["mod",[67,259],[67,212]],["modexit",[104,186],[130,186]],["consul",[130,96.6],[92,94.4]],["station",[130,194],[182,194]],["raid",[130,109],[174,109.6]]].map(d=>({n:d[0],p:d.slice(1)})),
 tunnel:[[149,24],[160,40],[172,58],[180,76],[181,84.5]]};
const API={B,LAYOUTS,SITE};if(typeof module!=="undefined")module.exports=API;root.BS=API;

// ---- shared plan maths: walls from rooms, openings from doors
API.solve=function(fl){
 const E=1e-6,R=fl.rooms,W=[];
 for(const ax of["x","z"]){const lines=new Set();R.forEach(r=>{const a=ax==="x"?1:2;lines.add(+r[a].toFixed(3));lines.add(+(r[a]+r[a+2]).toFixed(3))});
  for(const c of lines){const lo=ax==="x"?1:2,hi=ax==="x"?2:1;const L=R.filter(r=>Math.abs(r[lo]+r[lo+2]-c)<E),H=R.filter(r=>Math.abs(r[lo]-c)<E);
   const cut=[...new Set([...L,...H].flatMap(r=>[r[hi],r[hi]+r[hi+2]]).map(v=>+v.toFixed(3)))].sort((a,b)=>a-b);let cur=null;
   for(let i=1;i<cut.length;i++){const m=(cut[i-1]+cut[i])/2,on=r=>m>r[hi]&&m<r[hi]+r[hi+2];const l=L.find(on),h=H.find(on);if(!l&&!h){cur=null;continue}
    const ext=!(l&&h);if(cur&&cur.ext===ext&&cur.side===(ext?(l?1:-1):0)&&Math.abs(cur.b-cut[i-1])<E){cur.b=cut[i];cur.j.push(cut[i-1])}else W.push(cur={ax,c,a:cut[i-1],b:cut[i],ext,side:ext?(l?1:-1):0,j:[],o:[]})}}}
 const D=[];const at=(x,z)=>R.find(r=>x>r[1]+E&&x<r[1]+r[3]-E&&z>r[2]+E&&z<r[2]+r[4]-E);
 for(const[d,z,k="d"]of fl.doors){const w=k==="d"||k==="h"?1:+k.slice(1);let hit=null;
  for(const q of W){const t=q.ax==="x"?z:d,c=q.ax==="x"?d:z;if(Math.abs(q.c-c)<E&&t-w/2>=q.a-E&&t+w/2<=q.b+E){hit=q;break}}
  const o={x:d,z,k,w,wall:hit};if(hit){const t=hit.ax==="x"?z:d;hit.o.push({t,w,k,d:o});const e=.3;o.A=hit.ax==="x"?at(d-e,z):at(d,z-e);o.B=hit.ax==="x"?at(d+e,z):at(d,z+e);o.ax=hit.ax;
   if(k==="d"||k==="h"){ // swing: never into stairs, never into a hall if the other side is a room, outside doors of public buildings swing out
    const score=r=>!r?2:r[5]==="stair"||r[5]==="down"?-5:r[5]==="hall"?(Math.min(r[3],r[4])>=2.2?0:-4):Math.min(5,Math.min(r[3],r[4]));
    let sa=score(o.A),sb=score(o.B);const mn=r=>Math.min(r[3],r[4]);if(o.A&&o.B&&o.A[5]==="hall"&&o.B[5]==="hall"){if(mn(o.A)<mn(o.B))sa++;else sb++}o.s=!o.A?-1:!o.B?1:sa>=sb?-1:1;o.into=o.s<0?o.A:o.B;
    o.hinge=1;o.other=o.s<0?o.B:o.A}}
  D.push(o)}
 const leaf=o=>{const h=o.w/2,s=o.s;return o.ax==="x"?[s<0?o.x-1:o.x,o.z-h,s<0?o.x:o.x+1,o.z+h]:[o.x-h,s<0?o.z-1:o.z,o.x+h,s<0?o.z:o.z+1]};
 D.forEach(o=>{if(o.s)o.sweep=leaf(o)});return{W,D,at}};
})(typeof globalThis!=="undefined"?globalThis:this);
