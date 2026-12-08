import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import { createRequire } from "node:module";
import { createHarness } from "./answer_route_harness.mjs";
const require=createRequire(import.meta.url);
const engine=require("../game/database.js");
const read=path=>fs.readFileSync(new URL("../"+path,import.meta.url),"utf8");
const db=engine.build(...["FootballMind_database","FootballMind_legends","FootballMind_career_corrections","FootballMind_club_competitions"]
  .map(f=>JSON.parse(read("data/"+f+".json"))));
const session=createHarness(db), ctx=session.context;
const html=read("game/index.html");
assert(html.indexOf('src="solo-wereld.js') < html.indexOf('src="solo.js'));
vm.runInContext(read("game/club-logos-nl.js"),ctx);
vm.runInContext(read("game/solo-wereld.js"),ctx);
vm.runInContext(read("game/solo-nederland.js"),ctx);
const src=read("game/solo.js");
assert.match(src,/generateBoard\(difficulty, boardPool === 'nl' \? 'nl' : 'world-broad'\)/);
vm.runInContext(src.replace(/FootballMindSolo\.init\(\);\s*$/,""),ctx);
const pool=vm.runInContext("FootballMindSoloWorld.clubs",ctx);
const key=x=>engine.clueKey(x,db.clueAliases);
const ids=x=>db.cluePlayers[key(x)]||[];
const graph=new Map();
for(const name of pool){
  assert(db.clubPlayers[key(name)]?.length,`Missing ${name}`);
  const v=vm.runInContext(`fmClueVisual(${JSON.stringify(name)})`,ctx);
  assert.match(v.logo,/teamlogo\/\d+\.png$/,`Missing badge: ${name}`);
}
vm.runInContext("buildClueIndex()",ctx);
const easyClubs=vm.runInContext("FootballMindSoloWorld.easyClubs",ctx);
const topClubs=vm.runInContext("FootballMindSoloWorld.topClubs",ctx);
const known=vm.runInContext("FootballMindSoloWorld.isFamiliar",ctx);
const boards=90;
for(const level of ["easy","medium","hard"]){
  const minimum=level==="easy"?5:level==="medium"?2:1, seen=new Set(), signature=new Set();
  for(let i=0;i<boards;i++){
    const board=vm.runInContext(`FootballMindSolo.generateBoard('${level}', 'world-broad')`,ctx);
    assert.equal(new Set(board.rows).size,5);assert.equal(new Set(board.columns).size,5);
    if(level==="easy") {assert(board.columns.every(c=>easyClubs.has(c)));assert(board.columns.filter(c=>topClubs.has(c)).length>=3);}
    signature.add([...board.rows].sort().join("|")+";"+[...board.columns].sort().join("|"));
    for(const c of board.columns){
      assert(pool.includes(c));seen.add(c);
      if(!graph.has(c))graph.set(c,new Set(ids(c)));
      for(const row of board.rows){
        const valid=[];
        for(const i of ids(row)){if(graph.get(c).has(i))valid.push(i);}
        if(level==="easy")assert(new Set(valid.filter(i=>known(db.players[i])).map(i=>engine.norm(db.players[i].name))).size>=2, `Known names: ${row} × ${c}`);
        assert(valid.length>=minimum,`${level}: ${row} × ${c}`);
        assert(engine.evaluateAnswer(db,{playerId:db.players[valid[0]].id,row,column:c}).accepted);
      }
    }
  }
  if(level==="hard")assert.equal(seen.size,pool.length); else assert(seen.size>=5);
  assert(signature.size>30);
  console.log(`${level}: ${seen.size}/${pool.length} clubs, ${boards} boards, ${boards*25} valid cells`);
}
const old=new Set(["Ajax","PSV","Feyenoord","Barcelona","Real Madrid","Manchester United","Liverpool","Arsenal","Chelsea","Manchester City","Bayern München","Borussia Dortmund","Juventus","AC Milan","Inter","Paris Saint-Germain"]);
assert(vm.runInContext("FootballMindSolo.generateBoard('medium')",ctx).columns.every(c=>old.has(c)),"Teams default changed");
const dutch=new Set(vm.runInContext("FootballMindSoloNederland.clubs",ctx));
assert(vm.runInContext("FootballMindSolo.generateBoard('medium','nl')",ctx).columns.every(c=>dutch.has(c)));
console.log("Entire international club pool playable; Teams and Solo Nederland unchanged.");
