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
const ids=clue=>db.clubPlayers[engine.clueKey(clue,db.clueAliases)] || [];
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
assert.equal(easyClubs.size,19);
assert(!easyClubs.has("FC Wageningen"));
const seenEasy=new Set(),top=new Set(["Ajax","PSV","Feyenoord"]);
const avgEasy=[];
const rawSet=read("game/solo-nederland.js").match(/const familiarNames = new Set\(\[([\s\S]*?)\]\.map/)[1];
const familiar=new Set(JSON.parse("["+rawSet+"]").map(engine.norm));
const known=p=>p.legend||[p.name,...(p.aliases||[])].some(n=>familiar.has(engine.norm(n)));
let worldSeed=237;
const random=()=>{worldSeed=(Math.imul(worldSeed,1664525)+1013904223)>>>0;return worldSeed/2**32;};
ctx.testRandom=random;
for (const difficulty of ["easy","medium","hard"]) {
  const minimum=difficulty==="easy" ? 8 : 1;
  for(let n=0;n<boardCount;n++){
    const board=vm.runInContext(`FootballMindSoloNederland.generate(state.database, '${difficulty}', testRandom)`,ctx);
    assert.equal(board.rows.length,5);
    assert.equal(board.columns.length,5);
    assert.equal(new Set([...board.rows,...board.columns]).size,10);
    if(difficulty==="easy"){
      assert(top.has(board.rows[0]),"An Easy row must start with a top club");
      assert(top.has(board.columns[0]),"An Easy column must start with a different top club");
      avgEasy.push(board.rows.flatMap(r=>board.columns.map(c=>options(r,c).some(known))).filter(Boolean).length);
    }
    for(const c of [...board.rows,...board.columns]){
      assert(dutchClubs.has(c),c);covered.add(c);
      if(difficulty==="easy"){assert(easyClubs.has(c),c);seenEasy.add(c);}
    }
    signatures.add([...board.rows].sort().join("|")+";"+[...board.columns].sort().join("|"));
    for(const a of board.rows) for (const b of board.columns) {
      const results=options(a,b);
      assert(results.length>=minimum,`${a} × ${b}`);
      pairCoverage.add([a,b].sort().join("|"));
      assert(engine.evaluateAnswer(db,{playerId:results[0].id,row:a,column:b}).accepted);
    }
  }
}
assert.equal(seenEasy.size, easyClubs.size);
const answerVisibility=avgEasy.reduce((sum,n)=>sum+n,0)/avgEasy.length;
assert(answerVisibility>=20,`Only ${answerVisibility} cells have a familiar answer on an average board`);
console.log(`Easy: ${answerVisibility.toFixed(1)}/25 cells on average have a curated name, with one top club on both axes.`);
assert(covered.size>=30,`Only ${covered.size} different clubs appeared`);
assert(signatures.size>=240,`Only ${signatures.size} different boards appeared`);
assert(pairCoverage.has("ADO Den Haag|FC Volendam"),"ADO × Volendam never appeared");
const liveDutch=vm.runInContext("FootballMindSolo.generateBoard('easy', 'nl')",ctx);
assert(liveDutch.rows.every(c=>easyClubs.has(c)));
for(const r of liveDutch.rows)for(const c of liveDutch.columns)assert(options(r,c).length>=8);
vm.runInContext("buildClueIndex()",ctx);
const world=vm.runInContext("FootballMindSolo.generateBoard('medium')",ctx);
assert(world.rows.some(c=>!dutchClubs.has(c)),"World default disappeared");
const r=await session.run({name:"Dejan Govedarica",query:"Govedarica",row:"FC Volendam",column:"RKC Waalwijk"});
assert.equal(r.result,"GOED"); assert(r.boardShowsCorrect);
const saved=[
  {id:"old",name:"Oud",difficulty:"medium",date:"2026-01-01",score:13,elapsedMs:1000},
  {id:"nl",name:"Nieuw",pool:"nl",difficulty:"medium",date:"2026-01-01",score:14,elapsedMs:500}
];
ctx.localStorage={getItem:()=>JSON.stringify(saved)};
assert.equal(vm.runInContext("FootballMindSolo.ranked('medium').map(r=>r.id).join(',')",ctx),"old");
assert.equal(vm.runInContext("FootballMindSolo.ranked('medium','nl').map(r=>r.id).join(',')",ctx),"nl");
console.log(`${boardCount*3} Dutch boards, ${boardCount*3*25} valid cells, ${covered.size} clubs, ${signatures.size} board layouts. Easy uses only its 19-club pool and every square has at least 8 valid players; existing international mode and scores unchanged.`);
