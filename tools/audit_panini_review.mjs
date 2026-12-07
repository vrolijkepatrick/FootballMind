import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
import { createHarness } from "./answer_route_harness.mjs";
const require = createRequire(import.meta.url);
const engine = require("../game/database.js");
const read = f => fs.readFileSync(new URL("../data/" + f, import.meta.url), "utf8");
const db = engine.build(...["FootballMind_database","FootballMind_legends","FootballMind_career_corrections","FootballMind_club_competitions"].map(f=>JSON.parse(read(f+".json"))));
const player = id => db.players[db.playerLookup[id]];
const accepts = (id,clubA,clubB) => engine.evaluateAnswer(db,{playerId:id,row:clubA,column:clubB}).accepted;
const lines = read("panini/reviewed.csv").trimEnd().split("\n").slice(1);
assert.equal(lines.length,201);
assert.equal(read("panini/needs-review.csv").trimEnd().split("\n").length,1);
const csv=line=>[...line.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)].map(m=>m[1]?.replaceAll('""','"')??m[2]);
for(const line of lines){
  const [name,club,,,,,,,id,,status] = csv(line);
  if(status==="clubembleem, geen speler"){assert.equal(name,"Badq");assert(!id);continue;}
  assert.equal(status,"gecontroleerd",line);
  assert(player(id),line);
  assert(accepts(id,club,club),line);
}
for (const [yes,a,b,no] of [
  ["VS28926","RKC Waalwijk","Sparta Rotterdam","TM93340"],
  ["VS3551","Sparta Rotterdam","Vitesse","TM297467"],
  ["TM7942","PSV","Barcelona","TM241354"],
  ["TM5352","Real Madrid","Vitesse","TM739071"],
  ["VS3598","Feyenoord","ADO Den Haag","TM24883"],
  ["VS3201","FC Utrecht","FC Wageningen",""],
]) {
  assert(accepts(yes,a,b),yes);
  if(no) assert(!accepts(no,a,b),no);
}
assert(!accepts("LEGEND-RUUD-KROL","FC Twente","Ajax"));
assert(!accepts("TM59504","PSV","Champions League winnaar"));
assert(accepts("TM44501","Real Madrid","Champions League winnaar"));
for (const id of ["TM118714","TM209153","TM211999","TM241354","TM979945"]) {
  const p=player(id);
  assert(!p.clubs.includes("PSV")&&!p.clubs.includes("Barcelona")&&!p.awards.includes("World Cup"), id);
}
const { run } = createHarness(db);
for (const spec of [
  {name:"Romário de Souza Faria", query:"Romario",row:"PSV",column:"Barcelona"},
  {name:"John Veldman",query:"John Veldman",row:"Willem II",column:"Sparta Rotterdam"},
  {name:"Koos van Tamelen",query:"Van Tamelen",row:"FC Utrecht",column:"FC Wageningen"}
]) {
  const result=await run(spec);
  assert.equal(result.result,"GOED",JSON.stringify(result));
  assert(result.boardShowsCorrect&&result.sameCanonicalObject);
}
console.log("200 reviewed player entries, 1 excluded club badge, 3 complete answer routes, and verified namesake exclusions.");
