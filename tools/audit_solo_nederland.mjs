import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import { createRequire } from "node:module";
import { createHarness } from "./answer_route_harness.mjs";
const require=createRequire(import.meta.url);
const engine=require("../game/database.js");
const read=(path)=>fs.readFileSync(new URL("../"+path,import.meta.url),"utf8");
const db=engine.build(...["FootballMind_database","FootballMind_legends","FootballMind_career_corrections","FootballMind_club_competitions"]
  .map(f=>JSON.parse(read("data/"+f+".json"))));
const session=createHarness(db), ctx=session.context;
const ids=clue=>db.cluePlayers[engine.clueKey(clue,db.clueAliases)] || [];
const options=(a,b)=>{const wanted=new Set(ids(b));return ids(a).filter(i=>wanted.has(i)).map(i=>db.players[i]);};
const originalUI=read("game/solo.js");
const html=read("game/index.html");
assert(html.indexOf('src="solo-nederland.js') < html.indexOf('src="solo.js'));
assert.match(originalUI,/data-solo-pool="nl"[^>]*>Solo Nederland · 5×5/);
vm.runInContext(read("game/solo-nederland.js"),ctx);
vm.runInContext(read("game/solo-wereld.js"),ctx);
vm.runInContext(originalUI.replace(/FootballMindSolo\.init\(\);\s*$/,""),ctx);
const dutchClubs=new Set(vm.runInContext("FootballMindSoloNederland.clubs",ctx));
assert.equal(dutchClubs.size,40);
const boardCount=90, covered=new Set(), signatures=new Set(), pairCoverage=new Set();
const easyClubs=new Set(vm.runInContext("FootballMindSoloNederland.easyClubs",ctx));
assert.equal(easyClubs.size,12);
const mediumClubs=new Set(vm.runInContext("FootballMindSoloNederland.mediumClubs",ctx));
assert(!easyClubs.has("FC Wageningen"));
const seenEasy=new Set(),top=new Set(["Ajax","PSV","Feyenoord"]);
const avgEasy=[];
let awardBoards=0;
const award="Topscorer Eredivisie";
const countries=new Set(vm.runInContext("FootballMindSoloNederland.countries",ctx));
const countryBoards=new Map();
const rawSet=read("game/solo-nederland.js").match(/const familiarNames = new Set\(\[([\s\S]*?)\]\.map/)[1];
const familiar=new Set(JSON.parse("["+rawSet+"]").map(engine.norm));
const known=p=>p.legend||[p.name,...(p.aliases||[])].some(n=>familiar.has(engine.norm(n)));
let worldSeed=237;
const random=()=>{worldSeed=(Math.imul(worldSeed,1664525)+1013904223)>>>0;return worldSeed/2**32;};
ctx.testRandom=random;
for (const difficulty of ["easy","medium","hard"]) {
  const minimum=difficulty==="easy" ? 10 : difficulty==="medium" ? 5 : 1;
  for(let n=0;n<boardCount;n++){
    const board=vm.runInContext(`FootballMindSoloNederland.generate(state.database, '${difficulty}', testRandom)`,ctx);
    assert.equal(board.rows.length,5);
    assert.equal(board.columns.length,5);
    assert.equal(new Set([...board.rows,...board.columns]).size,10);
    if(difficulty==="easy"){
      assert(top.has(board.rows[0]),"An Easy row must start with a top club");
      assert(top.has(board.columns[0]),"An Easy column must start with a different top club");
      assert([...top].every(c=>[...board.rows,...board.columns].includes(c)));
      avgEasy.push(board.rows.flatMap(r=>board.columns.map(c=>options(r,c).some(known))).filter(Boolean).length);
    }
    if(difficulty==="medium"){assert([...board.rows,...board.columns].every(c=>mediumClubs.has(c)||c===award||countries.has(c))); if(board.rows.includes(award))awardBoards++;for(const c of board.rows.filter(c=>countries.has(c)))countryBoards.set(c,(countryBoards.get(c)||0)+1);}
    if(difficulty==="hard")assert([...board.rows,...board.columns].some(c=>!mediumClubs.has(c)));
    for(const c of [...board.rows,...board.columns]){
      assert(dutchClubs.has(c)||c===award||countries.has(c),c);if(dutchClubs.has(c))covered.add(c);
      if(difficulty==="easy"){assert(easyClubs.has(c),c);seenEasy.add(c);}
    }
    signatures.add([...board.rows].sort().join("|")+";"+[...board.columns].sort().join("|"));
    for(const a of board.rows) for (const b of board.columns) {
      const results=options(a,b);
      assert(results.length>=(a===award||countries.has(a)?3:minimum),`${a} × ${b}`);
      if(difficulty==="easy")assert(results.filter(known).length>=3,`Familiar answers: ${a} × ${b}`);
      pairCoverage.add([a,b].sort().join("|"));
      assert(engine.evaluateAnswer(db,{playerId:results[0].id,row:a,column:b}).accepted);
    }
  }
}
assert(awardBoards>=5, "Rare topscorer boards missing");
assert(countryBoards.size===11, "Not enough distinct country rows");
assert(countryBoards.has("Marokko"), "Marokko missing");
console.log("Country boards",Object.fromEntries(countryBoards));
for(const c of countries){ const visual=vm.runInContext(`fmClueVisual(${JSON.stringify(c)})`,ctx);assert(visual.flagMap,c);assert.equal(visual.name,c);}

assert.equal(seenEasy.size, easyClubs.size);
const titlePlayers=db.players.filter(p=>p.awards.includes(award));
assert.equal(titlePlayers.length,51);
for(const [name,club] of [["Georgios Giakoumakis","VVV-Venlo"],["Anastasios Douvikas","FC Utrecht"],["Vangelis Pavlidis","AZ"],["Willy Brokamp","MVV Maastricht"],["Leo Canjels","NAC Breda"],["Sem Steijn","FC Twente"]]){
  const p=titlePlayers.find(x=>x.name===name); assert(p,name);
  assert(engine.evaluateAnswer(db,{playerId:p.id,row:award,column:club,cellAvailable:true}).accepted,name);
}
for(const id of ["TM424784","LEGEND-LUIS-SUAREZ-SPANJE","TM113649"]){
  const p=db.players.find(x=>x.id===id);assert(p&&!p.awards.includes(award),id);
}
assert.equal(engine.audit(db).failed,0);
console.log("Topscorer: 51 exact identities; "+awardBoards+" medium boards; wrong namesakes rejected.");
const answerVisibility=avgEasy.reduce((sum,n)=>sum+n,0)/avgEasy.length;
assert(answerVisibility>=20,`Only ${answerVisibility} cells have a familiar answer on an average board`);
console.log(`Easy: ${answerVisibility.toFixed(1)}/25 cells on average have a curated name, with all three top clubs present.`);
assert(covered.size>=30,`Only ${covered.size} different clubs appeared`);
assert(signatures.size>=180,`Only ${signatures.size} different boards appeared`);
assert(pairCoverage.has("ADO Den Haag|FC Volendam"),"ADO × Volendam never appeared");
const liveDutch=vm.runInContext("FootballMindSolo.generateBoard('easy', 'nl')",ctx);
assert(liveDutch.rows.every(c=>easyClubs.has(c)));
for(const r of liveDutch.rows)for(const c of liveDutch.columns)assert(options(r,c).length>=10);
vm.runInContext("buildClueIndex()",ctx);
const world=vm.runInContext("FootballMindSolo.generateBoard('medium')",ctx);
assert(world.rows.some(c=>!dutchClubs.has(c)),"World default disappeared");
const r=await session.run({name:"Dejan Govedarica",query:"Govedarica",row:"FC Volendam",column:"RKC Waalwijk"});
assert.equal(r.result,"GOED"); assert(r.boardShowsCorrect);
const topscorerRoute=await session.run({name:"Georgios Giakoumakis",query:"Giakoumakis",row:award,column:"VVV-Venlo"});
assert.equal(topscorerRoute.result,"GOED"); assert(topscorerRoute.boardShowsCorrect);
for(const [name,club] of [["Ali Boussaboun","ADO Den Haag"],["Oussama Assaidi","SC Heerenveen"]]){const p=db.players.find(p=>p.name===name);assert(engine.evaluateAnswer(db,{playerId:p.id,row:"Marokko",column:club,cellAvailable:true}).accepted,name)}
const countryRoute=await session.run({name:"Nordin Amrabat",query:"Amrabat",row:"Marokko",column:"PSV"});assert.equal(countryRoute.result,"GOED");assert(countryRoute.boardShowsCorrect);
const saved=[
  {id:"old",name:"Oud",difficulty:"medium",date:"2026-01-01",score:13,elapsedMs:1000},
  {id:"nl",name:"Nieuw",pool:"nl",difficulty:"medium",date:"2026-01-01",score:14,elapsedMs:500}
];
ctx.localStorage={getItem:()=>JSON.stringify(saved)};
assert.equal(vm.runInContext("FootballMindSolo.ranked('medium').map(r=>r.id).join(',')",ctx),"old");
assert.equal(vm.runInContext("FootballMindSolo.ranked('medium','nl').map(r=>r.id).join(',')",ctx),"nl");
console.log(`${boardCount*3} Dutch boards, ${boardCount*3*25} valid cells, ${covered.size} clubs, ${signatures.size} board layouts. Easy uses only its 12-club pool and every square has at least 10 valid players; existing international mode and scores unchanged.`);
