import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
const require=createRequire(import.meta.url), engine=require("../game/database.js");
const read=f=>fs.readFileSync(new URL("../data/"+f,import.meta.url),"utf8");
const db=engine.build(...["FootballMind_database","FootballMind_legends","FootballMind_career_corrections","FootballMind_club_competitions"]
  .map(f=>JSON.parse(read(f+".json"))));
const summary=JSON.parse(read("nl-2000-2011/summary.json"));
const csv=line=>[...line.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)].map(m=>m[1]?.replaceAll('""','"')??m[2]);
const rows=path=>read("nl-2000-2011/"+path+".csv").trimEnd().split("\n").slice(1).map(csv);
const proof=rows("verified");
assert.equal(proof.length,summary.club_links);
const archived=rows("coverage");
assert.equal(archived.length,408);
assert.equal(summary.club_seasons_available,408);
assert.equal(rows("needs-review").length,summary.held_for_review);
const seasons=new Set(archived.map(r=>r[0]));
assert.equal(seasons.size,11);
const seen=new Set(), divisions=new Set();
for (const [id,name,club,season,division,games,,source] of proof) {
  assert(seasons.has(season),season);
  assert(["NETERE","NETEER"].includes(division),division);
  assert(Number(games)>0,name);
  assert.match(source,/^https:\/\/www\.statscrew\.com\/worldfootball\/stats\/t-/);
  const k=engine.clueKey(club,db.clueAliases),index=db.playerLookup[id],p=db.players[index];
  assert(p,`Missing ${id} ${name}`);
  assert(db.clubPlayers[k]?.includes(index),`Missing club: ${id} ${name} ${club}`);
  assert(p.firstTeamClubs.some(c=>engine.clueKey(c,db.clueAliases)===k), `Missing first-team evidence: ${id} ${club}`);
  const uniqueKey=id+"|"+k;
  assert(!seen.has(uniqueKey),`Duplicate verified link: ${uniqueKey}`);
  seen.add(uniqueKey);divisions.add(division);
}
assert.equal(divisions.size,2);
assert(engine.audit(db).failed===0);
console.log(`${summary.new_players} new players; ${summary.existing_profiles_updated} reinforced profiles; ${proof.length} senior club links; 408 club seasons in both leagues.`);
