import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
import { createHarness } from "./answer_route_harness.mjs";
const require=createRequire(import.meta.url);
const engine=require("../game/database.js");
const read=f=>JSON.parse(fs.readFileSync(new URL("../data/"+f+".json",import.meta.url),"utf8"));
const database=engine.build(...["FootballMind_database","FootballMind_legends","FootballMind_career_corrections","FootballMind_club_competitions"].map(read));
const {run}=createHarness(database);
for(const [id,name,queries] of [
  ["TM30668","Derk Boerrigter",["Boerrigter","Derk Boerigter"]],
  ["TM34382","Evander Sno",["Evander Sno","Sno"]]
]){
  for(const query of queries){
    const r=await run({name,query,row:"Ajax",column:"RKC Waalwijk"});
    assert.equal(r.result,"GOED",JSON.stringify(r));
    assert.equal(r.selectedPlayerId,id);
    assert(r.boardShowsCorrect&&r.sameCanonicalObject);
  }
  assert(!engine.evaluateAnswer(database,{playerId:id,row:"Ajax",column:"Willem II"}).accepted);
}
console.log("Ajax × RKC accepts Derk Boerrigter (and Boerigter spelling) and Evander Sno through search and answer submission.");
