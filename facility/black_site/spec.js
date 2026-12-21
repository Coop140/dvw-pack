// DVW Black Site, concept v5. One source for the 3D model, the floor plans and the checks.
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
 ["Hostage",[["Front left",0,0,7,5],["Way out",7,0,7,5],["Side hall",0,5,5,11],["Hostage room",5,5,9,6,"hostage"],["Far room",5,11,9,5]],[[3.5,0],[2.5,5],[5,13],[9,11],[10,5],[10.5,0]]],
 ["Ring",[["Front hall",0,0,14,3,"hall"],["Left hall",0,3,3,10,"hall"],["Right hall",11,3,3,10,"hall"],["Back hall",0,13,14,3,"hall"],["Center room",3,3,8,10,"cover"]],[[3.5,0],[1.5,3],[1.5,13],[12.5,13],[12.5,3],[3,6],[11,10],[10.5,0]]],
 ["Hotel",[["Way in",0,0,4,6.5],["Front room",4,0,6,6.5,"bed"],["Way out",10,0,4,6.5],["Hall",0,6.5,14,3,"hall"],["Room 1",0,9.5,4.5,6.5,"bed"],["Room 2",4.5,9.5,5,6.5,"bed"],["Room 3",9.5,9.5,4.5,6.5,"bed"]],[[2,0],[2,6.5],[7,6.5],[12,6.5],[2,9.5],[7,9.5],[12,9.5],[12,0]]],
 ["Zigzag",[["In",0,0,7,5],["Out",7,0,7,5],["Left room",0,5,9,6],["Right room",9,5,5,6],["Far left",0,11,5,5],["Far right",5,11,9,5]],[[3,0],[3,5],[7,11],[5,14],[2.5,11],[11.5,11],[11.5,5],[10.5,0]]],
 ["Crossfire",[["Hall",5.5,0,3,16,"hall"],["Left 1",0,0,5.5,7],["Left 2",0,7,5.5,9],["Right 1",8.5,0,5.5,6],["Right 2",8.5,6,5.5,5],["Right 3",8.5,11,5.5,5]],[[7,0],[5.5,4],[5.5,12],[8.5,3],[8.5,8.5],[8.5,13.5],[11.5,0]]]];
 const rooms=[],doors=[],runs=[];
 L.forEach(([n,R,D],i)=>{const ox=(i%6)*14,s=i<6;const fz=(y,h)=>s?34-y-h:39+y;
  R.forEach(([a,x,y,w,d,t])=>rooms.push([a,ox+x,fz(y,d),w,d,t||"room",i+1]));D.forEach(([x,y])=>doors.push([ox+x,s?34-y:39+y]));
  runs.push({n:i+1,name:n,x:ox,z:s?18:39,w:14,d:16})});
 return{rooms,doors,runs}})();

const B={
test:{num:1,name:"Tier One Test House",short:"TEST HOUSE",w:104,d:68,at:[130,330],turn:180,style:"t1",fh:3.2,
 sub:"104 x 68 m, 2 floors",one:"Nothing in here but the test. One way in, six graded phases back to back, then bring the hostage out under fire.",
 floors:[{rooms:[
  ["Start",0,58,14,10,"open"],["1 Shooting standard",0,0,14,58,"range"],
  ["2 Hallway",14,54,44.5,3.5,"hall"],["2A",14,43.5,11,10.5,"room"],["2B",25,43.5,11,10.5,"room"],["2C",36,43.5,11,10.5,"room"],["2D",47,43.5,11.5,10.5,"room"],["2E",14,57.5,11,10.5,"room"],["2F",25,57.5,11,10.5,"room"],["2G",36,57.5,11,10.5,"room"],["2H",47,57.5,11.5,10.5,"room"],["2 Long hall",58.5,20,3.5,48,"hall"],
  ["3 Open hall",62,20,20,48,"cover"],["3A",44,20,14.5,23.5,"cover"],["3B",29,31.5,15,12,"room"],["3C",29,20,15,11.5,"room"],["3D",14,20,15,11.5,"room"],["3E",14,31.5,15,12,"room"],
  ["Blackout",14,0,6,20,"dark"],["4 Dark hall",20,8.5,42,3.5,"hall"],["4A",20,0,14,8.5,"dark"],["4B",34,0,14,8.5,"dark"],["4C",48,0,14,8.5,"dark"],["4D",20,12,14,8,"dark"],["4E",34,12,14,8,"dark"],["4F",48,12,14,8,"dark"],
  ["5 Stairwell",62,0,14,20,"stair"],["5 Boiler room",76,0,12,20,"cover"],["Down stairs",88,0,16,20,"stair"],["6 Way out 1",82,20,22,16,"cover"],["6 Way out 2",82,36,22,16,"room"],["Finish",82,52,22,16,"open"]],
  doors:[[7,68],[7,58],[14,55.75],[19.5,54],[30.5,54],[41.5,54],[52.5,54],[19.5,57.5],[30.5,57.5],[41.5,57.5],[52.5,57.5],[58.5,55.75,"o2.6"],[62,60],[62,26],[58.5,32],[44,38],[36,31.5],[29,26],[29,37],[21,31.5],[17,20],[20,10.25],[27,8.5],[41,8.5],[55,8.5],[24,12],[38,12],[52,12],[62,10.25],[76,14],[93,20],[93,36],[93,52],[93,68],[104,60]],
  stairs:[[72.9,2.6,"N"],[100.9,2.6,"N"]]},
 {rooms:[["Landing",62,0,14,20,"stair"],["6 Upper hall",62,20,3.5,48,"hall"],["6F",76,0,12,20,"cover"],["6A",65.5,20,22.5,12,"living"],["6B",65.5,32,22.5,12,"office"],["6C",65.5,44,22.5,12,"bed"],["6D",65.5,56,22.5,12,"room"],["6E",88,44,16,24,"cover"],["6 Hostage room",88,20,16,24,"hostage"],["Down stairs",88,0,16,20,"stair"]],
  doors:[[63.75,20],[76,14],[82,20],[65.5,26],[65.5,38],[65.5,50],[65.5,62],[88,50],[88,62],[96,44],[96,20]],stairs:[]}],
 roofs:[[0,0,62,68,5.4,0,"flat"],[62,0,42,68,8.4,0,"flat"]],canopy:[7.1,68],pw:5.5,ph:6.85,
 route:[[[7,71],[7,62],[7,55.6],[13,55.75],[57,55.75],[60.2,58],[62.5,60],[72,58],[72,27],[62.5,26],[60.2,28],[58,32],[50,36],[44,38],[36,36],[36,27],[29,26],[17.5,25],[17,20],[17,11],[20,10.25],[62,10.25],[68,10],[73.6,8]],[[73.6,8.5],[64,17],[63.75,21],[63.75,61],[66,62],[88,62],[96,56],[96,44],[96,20],[101.5,8]],[[101.5,8.5],[93,17],[93,70]]],
 phases:["Shooting standard, out to 50 m","Hallways and corners, 8 rooms","Open hall and linked rooms","Dark floor, night vision only","Stairwell, fight upward","Hostage floor, then get them out"]},

train:{num:2,name:"Night House",short:"NIGHT HOUSE",w:92,d:55,at:[62,214],turn:0,style:"t1",fh:3.2,
 sub:"92 x 55 m, 1 floor",one:"Twelve quick runs off one start hall, plus a night range with targets out to 75 m. Any run, or the whole building, can go black.",
 floors:[{rooms:[["Night range",0,0,92,18,"range"],["Entry",84,18,8,37,"open"],["Start hall",0,34,84,5,"hall"],...bays.rooms],
  doors:[[88,55],[84,36.5],[88,18],[92,9],[0,36.5],...bays.doors],stairs:[]}],
 roofs:[[0,0,92,55,5.2,5.2,"x"]],canopy:[88,55],pw:4.1,ph:6.85,runs:bays.runs},

mod:{num:3,name:"Shift Hall",short:"SHIFT HALL",w:72,d:44,at:[204,214],turn:0,style:"open",open:1,fh:3,
 sub:"72 x 44 m, open on all four sides",one:"A big flat roof on steel columns, no outside walls. Plywood walls move inside a concrete ring, so the floor plan and the traps change every time.",
 floors:[{rooms:[],doors:[],stairs:[]}],roofs:[[0,0,72,44,7.2,0,"mono",1]]},

canopy:{num:4,name:"Canopy House",short:"CANOPY HOUSE",w:50,d:36,at:[227,300],turn:0,style:"open",open:1,fh:3,
 sub:"50 x 36 m roof, 38 x 26 m house",one:"A plywood shoot house with concrete walls around it and no ceiling, under a roof only. Come in from any of four sides, and watch from outside.",
 floors:[{rooms:[["A",6,5,12,9,"room"],["B",6,14,12,8,"cover"],["C",6,22,12,9,"room"],["Hall",18,5,3,26,"hall"],["D",21,5,11,13,"cover"],["E",21,18,11,13,"room"],["F",32,5,12,8,"room"],["G",32,13,12,10,"hostage"],["H",32,23,12,8,"room"]],
  doors:[[19.5,31],[19.5,5],[18,9],[18,18],[18,26],[12,14],[12,22],[21,11],[21,25],[32,9],[32,27],[38,13],[38,23],[44,18],[6,26]],stairs:[]}],roofs:[[0,0,50,36,5.8,5,"peak",1]]},

arch:{num:5,name:"Arch Hangar",short:"ARCH HANGAR",w:54,d:30,at:[227,349],turn:0,style:"open",open:1,fh:3,
 sub:"54 x 30 m, open at both ends",one:"An arched steel hangar open at both ends, with two small plywood houses in concrete shells and an alley between them. Clear one house while the other can shoot back.",
 floors:[{rooms:[["House 1A",6,5,10,9,"room"],["House 1B",6,14,10,11,"living"],["House 1C",16,5,8,20,"cover"],["House 2A",30,5,9,12,"room"],["House 2B",30,17,9,8,"kitchen"],["House 2C",39,5,9,9,"bed"],["House 2D",39,14,9,11,"cover"]],
  doors:[[11,25],[11,14],[16,9],[16,20],[24,15],[20,5],[30,11],[34,17],[39,9],[39,21],[43,14],[48,19],[34,25]],stairs:[]}],roofs:[[0,0,54,30,0.3,10.2,"hangar",1]]},

frame:{num:6,name:"Concrete Frame",short:"FRAME",w:36,d:24,at:[227,394],turn:0,style:"open",open:1,fh:3.6,
 sub:"36 x 24 m, 2 floors, open sides",one:"Two floors of plywood rooms inside a concrete frame. The outside walls are waist high with wide openings, so you get shot at from outside while you clear it.",
 floors:[{rail:1,rooms:[["Bay 1",0,0,12,12,"cover"],["Bay 2",12,0,12,12,"room"],["Bay 3",24,0,12,12,"cover"],["Bay 4",0,12,12,12,"room"],["Stairs",12,12,12,12,"stair"],["Bay 5",24,12,12,12,"cover"]],
  doors:[[12,6],[24,6],[6,12],[15,12],[30,12],[12,18],[24,20],[14.5,24,"o3"],[0,6,"o3"],[36,6,"o3"]],stairs:[[20.9,12.8,"N"]]},
 {rail:1,rooms:[["Upper 1",0,0,12,12,"room"],["Upper 2",12,0,12,12,"cover"],["Upper 3",24,0,12,12,"room"],["Upper 4",0,12,12,12,"cover"],["Landing",12,12,12,12,"stair"],["Upper 5",24,12,12,12,"hostage"]],
  doors:[[12,4],[24,8],[6,12],[30,12],[12,20],[24,20]],stairs:[]}],roofs:[[0,0,36,24,7.3,0,"slab",1]]},

fuel:{num:11,name:"Fuel Stop",short:"FUEL STOP",w:26,d:27,at:[238,124],turn:180,style:"site",open:1,fh:3.2,job:"Street takedown",
 sub:"24 x 14 m roof, small store behind",one:"A roof over the pumps and a small store. Almost no cover, so it is all angles and speed.",
 floors:[{rooms:[["Store",4,0,10,8,"shop"],["Back room",14,0,5,8,"store"],["Toilet",19,0,4,8,"bath"]],doors:[[9,8],[14,4],[16.5,0],[21,8]],stairs:[]}],roofs:[[4,0,19,8,3.7,0,"flat"],[1,12,24,14,5.4,0,"slab",1]]},

consul:{num:7,name:"Consulate",short:"CONSULATE",w:34,d:24,at:[66,48],turn:0,style:"site",fh:3.2,job:"Hostage rescue",
 sub:"34 x 24 m, 2 floors",one:"Hostages move between six rooms, so the last run tells you nothing about this one.",
 floors:[{rooms:[["Visa room",0,14,11,10,"desk"],["Public hall",11,14,12,10,"wait"],["Guard room",23,14,11,5,"office"],["Waiting room",23,19,11,5,"wait"],["Hall",0,11,26,3,"hall"],["Records",0,0,9,11,"store"],["Kitchen",9,0,8,11,"kitchen"],["Meeting room",17,0,9,11,"brief"],["Stairs",26,5,8,9,"stair"],["Back store",26,0,8,5,"store"]],
  doors:[[17,24],[11,19],[23,16.5],[23,21.5],[17,14],[4,11],[13,11],[21,11],[26,12.5],[26,2.5],[0,5],[13,0]],stairs:[[31.2,5.4,"N"]]},
 {rooms:[["Ambassador",0,14,11,10,"office"],["Hostage room",11,14,12,10,"hostage"],["Secure room",23,14,11,10,"store"],["Upper hall",0,11,26,3,"hall"],["Office",0,0,9,11,"office"],["Comms room",9,0,8,11,"server"],["Bunk room",17,0,9,11,"bed"],["Landing",26,5,8,9,"stair"],["Roof store",26,0,8,5,"store"]],
  doors:[[5,14],[17,14],[23,19],[4,11],[13,11],[21,11],[26,12.5],[26,2.5]],stairs:[]}],roofs:[[0,0,34,24,6.8,0,"slab"]],yard:[52,54]},

station:{num:9,name:"Station and Shops",short:"STATION",w:64,d:36,at:[66,123],turn:180,style:"site",fh:4.2,job:"Active shooter",
 sub:"64 x 36 m, 1 floor, 8 ways in",one:"Crowds, noise, eight ways in and one shooter who keeps moving. Stop them, then treat and clear.",
 floors:[{rooms:[["Concourse",0,14,64,10,"wait"],["Cafe",0,24,14,12,"cafe"],["Shop",14,24,10,12,"shop"],["Main entry",24,24,12,12,"open"],["Pharmacy",36,24,10,12,"shop"],["Restaurant",46,24,10,12,"cafe"],["Kitchen",56,24,8,12,"kitchen"],["Office",0,0,10,14,"office"],["Staff hall",10,0,3,14,"hall"],["Stock 1",13,0,9,7,"store"],["Stock 2",13,7,9,7,"store"],["Loading",22,0,10,6,"store"],["Toilets",22,6,10,8,"bath"],["Waiting hall",32,0,18,14,"wait"],["Plant room",50,0,14,7,"store"],["Security",50,7,14,7,"control"]],
  doors:[[28,36],[32,36],[30,24,"o6"],[7,24,"o4"],[19,24,"o3"],[41,24,"o3"],[51,24,"o4"],[56,30],[64,30],[7,36],[0,19],[64,19],[5,14],[11.5,14],[11.5,0],[13,3],[13,10],[10,7],[27,14],[27,0,"r4"],[22,3],[41,14,"o6"],[57,14],[57,7],[64,3]],stairs:[]}],roofs:[[0,0,64,14,4.8,0,"flat"],[0,14,64,10,7.4,0,"flat"],[0,24,64,12,4.8,0,"flat"]]},

row:{num:10,name:"Three Doors Row",short:"THREE DOORS",w:39,d:14,at:[195,115],turn:180,style:"site",fh:3,job:"Intel recovery",
 sub:"39 x 14 m, 3 joined houses, 2 floors",one:"Three front doors and one real target house. Hidden doors join them and a tunnel leaves the last one.",
 floors:[{rooms:[["Print shop",0,6,8,8,"shop"],["Stairs A",8,6,5,8,"stair"],["Paper store",0,0,8,6,"store"],["Back A",8,0,5,6,"room"],["Living room",13,6,8,8,"living"],["Stairs B",21,6,5,8,"stair"],["Kitchen",13,0,8,6,"kitchen"],["Back B",21,0,5,6,"room"],["Front room",26,6,8,8,"room"],["Stairs C",34,6,5,8,"stair"],["Server room",26,0,8,6,"server"],["Tunnel stairs",34,0,5,6,"down"]],
  doors:[[3,14],[8,7],[3,6],[8,3],[4,0],[16,14],[21,7],[17,6],[21,3],[17,0],[29,14],[34,7],[30,6],[34,3],[13,3,"h"]],stairs:[[10.1,8.8,"N"],[23.1,8.8,"N"],[36.1,8.8,"N"]]},
 {rooms:[["Bedroom A",0,6,8,8,"bed"],["Landing A",8,6,5,8,"stair"],["Dark room",0,0,8,6,"store"],["Bath A",8,0,5,6,"bath"],["Bedroom B",13,6,8,8,"bed"],["Landing B",21,6,5,8,"stair"],["Study",13,0,8,6,"office"],["Bath B",21,0,5,6,"bath"],["Bunk room",26,6,8,8,"bed"],["Landing C",34,6,5,8,"stair"],["Phone room",26,0,8,6,"office"],["Bath C",34,0,5,6,"bath"]],
  doors:[[8,7],[4,6],[9.5,6],[21,7],[17,6],[22.5,6],[34,7],[30,6],[35.5,6],[26,3,"h"]],stairs:[]}],roofs:[[0,0,13,14,6.2,0,"flat"],[13,0,13,14,6.2,2.6,"x"],[26,0,13,14,6.8,0,"flat"]]},

house:{num:8,name:"Compound main house",short:"COMPOUND",w:22,d:18,at:[-6,-12],in:"raid",turn:0,style:"mud",fh:3,job:"Raid and capture",
 sub:"62 x 56 m walled yard, 5 buildings",one:"Two gates, five buildings and a target who runs for the tunnel. Hit it from outside, inside or below.",
 floors:[{rooms:[["Entry",9,10,4,8,"hall"],["Guest room",0,9,9,9,"living"],["Dining",13,9,9,9,"cafe"],["Kitchen",0,0,9,9,"kitchen"],["Stairs",9,0,4,10,"stair"],["Store",13,0,9,9,"store"]],doors:[[11,18],[9,15],[13,15],[4.5,9],[10,10],[13,1.2],[18,9],[4,0]],stairs:[[10.2,1.4,"N"]]},
 {rooms:[["Upper hall",9,0,4,18,"stair"],["Family room",0,9,9,9,"bed"],["Target's room",13,9,9,9,"bed"],["Bedroom",0,0,9,9,"bed"],["Office",13,0,9,9,"office"]],doors:[[9,14],[13,14],[9,7.6],[13,7.6]],stairs:[]}],roofs:[[0,0,22,18,6.5,0,"flat"]]},
shop:{name:"Workshop",w:16,d:10,at:[20,-20],in:"raid",turn:0,style:"mud",fh:3.4,floors:[{rooms:[["Workshop",0,0,11,10,"bench"],["Tunnel stairs",11,0,5,10,"down"]],doors:[[5,10,"r4"],[11,7]],stairs:[]}],roofs:[[0,0,16,10,4,0,"flat"]]},
guest:{name:"Guest house",w:14,d:9,at:[-21,14],in:"raid",turn:90,style:"mud",fh:3,floors:[{rooms:[["Bunk room",0,0,7,9,"bed"],["Weapons room",7,0,7,9,"store"]],doors:[[3,9],[7,4],[14,4.5]],stairs:[]}],roofs:[[0,0,14,9,3.4,0,"flat"]]},
cells:{name:"Cells",w:12,d:8,at:[22,2],in:"raid",turn:-90,style:"mud",fh:3,floors:[{rooms:[["Guard",0,0,4,8,"office"],["Cell 1",4,0,4,5,"bath"],["Cell 2",8,0,4,5,"hostage"],["Cell hall",4,5,8,3,"hall"]],doors:[[2,8],[4,6.5],[6,5],[10,5]],stairs:[]}],roofs:[[0,0,12,8,3.4,0,"flat"]]},
gatehut:{name:"Gate hut",w:6,d:5,at:[11,23],in:"raid",turn:0,style:"mud",fh:3,floors:[{rooms:[["Gate hut",0,0,6,5,"office"]],doors:[[0,2.5]],stairs:[]}],roofs:[[0,0,6,5,3.4,0,"flat"]]}
};
// Shift Hall: fixed concrete ring around the moving plywood, one 3 m gap per side: x, z, w, d
B.mod.ring=[10,5,50,31];
const LAYOUTS=[ // plywood layouts for the Shift Hall's set floor; off = where they sit in the hall
{name:"House",off:[18,11],rooms:[["Hall",14,0,3,22,"hall"],["Living room",0,15,14,7,"living"],["Kitchen",0,8,14,7,"kitchen"],["Bedroom",0,0,14,8,"bed"],["Front room",17,11,11,11,"room"],["Family room",17,0,11,11,"living"],["Back store",28,0,8,14,"store"],["Last room",28,14,8,8,"hostage"]],doors:[[15.5,22],[14,18],[14,11],[14,4],[17,16],[17,5],[28,5],[28,18],[32,14],[15.5,0]],traps:[[15.5,13,"wire"],[22,5,"plate"],[32,14,"door"]]},
{name:"Office",off:[14,10],rooms:[["Reception",16,18,12,6,"desk"],["South hall",0,15,44,3,"hall"],["West hall",0,9,3,6,"hall"],["East hall",41,9,3,6,"hall"],["North hall",0,6,44,3,"hall"],["Records",3,9,12,6,"store"],["Server room",15,9,14,6,"server"],["Break room",29,9,12,6,"cafe"],["Office 1",0,18,8,6,"office"],["Office 2",8,18,8,6,"office"],["Office 3",28,18,8,6,"office"],["Office 4",36,18,8,6,"office"],["Office 5",0,0,11,6,"office"],["Office 6",11,0,11,6,"office"],["Office 7",22,0,11,6,"office"],["Boardroom",33,0,11,6,"brief"]],doors:[[22,24],[22,18],[4,18],[12,18],[32,18],[40,18],[1.5,15,"o2.6"],[1.5,9,"o2.6"],[42.5,15,"o2.6"],[42.5,9,"o2.6"],[9,15],[22,9],[35,15],[5,6],[16,6],[27,6],[38,6]],traps:[[14,16.5,"beam"],[38,6,"door"],[28,7.5,"lights"]]},
{name:"Aircraft and train",off:[14,10],plane:true,rooms:[["Cockpit",0,1,3,4,"room"],["Galley",3,1,3,4,"room"],["Cabin",6,1,24,4,"seats"],["Rear galley",30,1,4,4,"room"],["Train car 1",0,17,14,3,"seats2"],["Train car 2",14,17,14,3,"seats2"],["Train car 3",28,17,14,3,"seats2"]],doors:[[3,3],[6,3],[30,3],[4.5,5],[32,5],[14,18.5],[28,18.5],[3,20],[11,20],[17,20],[25,20],[31,20],[39,20]],traps:[[18,3,"wire"],[28,18.5,"door"]]},
{name:"Trap maze",off:[18,10],rooms:[0,1,2].flatMap(r=>[0,1,2,3].map(c=>["Cell "+(r*4+c+1),c*9,r*8,9,8,(r+c)%3?"room":"cover"])),doors:[[4.5,24],[9,20],[13.5,16],[18,12],[22.5,16],[27,20],[31.5,16],[22.5,8],[18,4],[9,4],[4.5,8],[4.5,16,"h"],[31.5,8],[36,4]],traps:[[9,20,"wire"],[15,11,"plate"],[22.5,16,"door"],[22.5,12,"lights"],[13,4,"beam"],[5,12,"plate"],[31.5,16,"wire"]]}];

const SITE={
 // the same black sign at every entrance: building, x, z
 signs:[["test",167,268],["train",112,252],["mod",212,252],["canopy",197,293],["arch",197,342],["frame",197,387],["consul",75,82],["house",209,82],["station",76,96],["row",182,96],["fuel",228,96]],plot:[271,430],raid:{at:[195,48],turn:0,w:62,d:56},
 // the CQB Lot: its own wall and gate, four sites, one street
 lot:{x0:12,z0:12,x1:259,z1:160,gate:[125,135]},
 roads:[{n:"Gate road",w:7,p:[[-30,260],[6,260],[60,260],[130,260],[212,260]]},{n:"Range road",w:6,p:[[192,262],[192,300],[192,349],[192,397]]},{n:"Main road",w:7,p:[[130,260],[130,200],[130,140],[130,89]]},{n:"Lot street",w:8,p:[[20,89],[90,89],[170,89],[251,89]]}],
 drives:[["test",[175,262],[175,296]],["testout",[89,262],[89,296]],["train",[104,258],[104,242]],["mod",[204,258],[204,236]],["canopy",[193,300],[202,300]],["arch",[193,349],[200,349]],["frame",[193,394],[209,394]],["fuel",[238,92],[238,111]],["consul",[66,86],[66,74]],["station",[64,92],[64,105]],["raid",[200.5,86],[200.5,74]],["row",[191,92],[191,108]]].map(d=>({n:d[0],p:d.slice(1)})),
 tunnel:[[177.2,116.7],[176,110],[196,98],[230,72],[232,44],[222,30],[221.3,28.3]]};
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
