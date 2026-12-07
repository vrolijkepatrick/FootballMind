import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
import { createHarness } from "./answer_route_harness.mjs";
const require=createRequire(import.meta.url), engine=require("../game/database.js");
const read=f=>fs.readFileSync(new URL("../data/"+f,import.meta.url),"utf8");
const db=engine.build(...["FootballMind_database","FootballMind_legends","FootballMind_career_corrections","FootballMind_club_competitions"]
  .map(f=>JSON.parse(read(f+".json"))));
const lines=read("willem-ii/verified.csv").trimEnd().split("\n").slice(1);
const csv=line=>[...line.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)].map(m=>m[1]?.replaceAll('""','"')??m[2]);
const archive=lines.map(csv);
let count=0;
for(const [,name,id,,clubs,additions] of archive) {
  for(const col of clubs.split("; ")) {
    assert(engine.evaluateAnswer(db,{playerId:id,row:"Willem II",column:col}).accepted,`${name} / ${id}: Willem II × ${col}`);
  }
  for(const c of additions.split("; ").filter(Boolean)) {
    assert(db.players[db.playerLookup[id]].firstTeamClubs.includes(c), `${name}: no senior evidence for ${c}`);
    count++;
  }
}
assert.equal(count,401);
const key=club=>engine.clueKey(club,db.clueAliases);
const ids=club=>db.clubPlayers[key(club)];
const psv=new Set(ids("PSV"));
const both=ids("Willem II").filter(index=>psv.has(index));
assert(both.length>=23);
const {run}=createHarness(db);
for(const [name,query,column] of [["Adil Ramzi","Ramzi","PSV"],["Jaap Stam","Jaap Stam","PSV"],["Sami Hyypiä","Hyypia","Liverpool"],["Thom Haye","Thom Haye","ADO Den Haag"]]){
 const r=await run({query,name,row:"Willem II",column});
 assert.equal(r.result,"GOED",JSON.stringify(r));
 assert(r.boardShowsCorrect&&r.sameCanonicalObject);
}
assert(!engine.evaluateAnswer(db,{playerId:"TM4359",row:"Willem II",column:"Ajax"}).accepted);
console.log(`${archive.length} verified profiles; ${count} added links. Willem II: ${ids("Willem II").length} playable records. Willem II × PSV: ${both.length} accepted names.`);
