import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
const require=createRequire(import.meta.url);
const engine=require("../game/database.js");
const read=name=>fs.readFileSync(new URL("../data/FootballMind_"+name+".json",import.meta.url),"utf8");
const db=engine.build(...["database","legends","career_corrections","club_competitions"].map(s=>JSON.parse(read(s))));
const playerId="FM-PANINI-fc1fcb30ae3b5b";
const players=db.players.filter(p=>engine.norm(p.name)==="tom sier");
assert.equal(players.length,1);
assert.equal(players[0].id,playerId);
assert(players[0].firstTeamClubs.includes("Ajax"));
const combinations=[["Ajax","FC Volendam"],["Ajax","SC Heerenveen"],["FC Volendam","SC Heerenveen"]];
for(const pair of combinations)for(const [row,column] of [pair,[...pair].reverse()]){
  assert(engine.evaluateAnswer(db,{playerId,row,column,cellAvailable:true}).accepted, row+" × "+column);
}
assert(engine.search(players.map(engine.searchEntry),"Tom Sier").some(row=>row.player.id===playerId));
assert(engine.audit(db).failed===0);
console.log("Bestaand Tom Sier-profiel gevonden; Ajax–Volendam, Ajax–Heerenveen en Volendam–Heerenveen geaccepteerd in beide richtingen.");
