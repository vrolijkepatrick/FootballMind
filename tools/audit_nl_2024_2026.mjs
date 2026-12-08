import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
const require=createRequire(import.meta.url);
const engine=require("../game/database.js");
const read=f=>fs.readFileSync(new URL("../data/"+f,import.meta.url),"utf8");
const db=engine.build(...["FootballMind_database","FootballMind_legends","FootballMind_career_corrections","FootballMind_club_competitions"]
  .map(f=>JSON.parse(read(f+".json"))));
const summary=JSON.parse(read("nl-2024-2026/summary.json"));
const csv=line=>[...line.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)]
  .map(m=>m[1]?.replaceAll('""','"')??m[2]);
const rows=path=>read("nl-2024-2026/"+path+".csv").trimEnd().split("\n").slice(1).map(csv);
const matches=rows("matches"), extras=rows("supplementary-matches"), coverage=rows("coverage"), proof=rows("verified");
assert.equal(matches.length,summary.matches_verified);
assert.equal(coverage.length,114);
assert.equal(coverage.length,summary.club_seasons_expected);
assert.equal(proof.length,summary.club_links);
assert.equal(rows("needs-review").length,summary.held_for_review);
const played=new Map();
for(const [season,division,id,url,date,home,away] of [...matches,...extras]){
  assert.match(id,/^\d+$/);
  assert(["2024/25","2025/26","2026/27"].includes(season));
  assert(["NETERE","NETEER","KNVB","UCL","UEL","UECL","UCLQ","UELQ","UECLQ","NLSC"].includes(division));
  assert.equal(url,"https://www.fotmob.com/match/"+id);
  assert(date<="2026-12-08");
  assert.notEqual(home,away);
  assert(!played.has(url));
  played.set(url,{season,division,home,away});
}
assert.equal(coverage.reduce((sum,r)=>sum+Number(r[3]),0), 2*summary.matches_expected);
assert.equal(coverage.reduce((sum,r)=>sum+Number(r[4]),0), 2*matches.length);
const clubSeasons=new Set(coverage.filter(r=>r[6]==="0"&&Number(r[4])>0).map(r=>r.slice(0,3).join("|")));
const seen=new Set();
for(const [id,name,club,season,division,games,,source] of proof){
  assert.notEqual(id,"FM-FOTMOB-0");
  assert(!/^jong\b/i.test(club));
  const evidence=played.get(source);
  if(id==="TM323910" && club==="Heracles Almelo"){
    assert.equal(source,"https://www.statscrew.com/worldfootball/stats/t-HERAL361/y-2019");
    assert.equal(season,"2019/20");
    assert.equal(Number(games),26);
  } else if(id==="TM74857" && club==="Girona FC"){
    assert.equal(source,"https://www.fcbarcelona.com/en/football/first-team/news/4550198/ter-stegen-loaned-to-ajax");
    assert.equal(Number(games),2);
  } else if(id==="TM1049598" && club==="Juventus"){
    assert.equal(source,"https://www.ajax.nl/teams/jong-ajax/diego-pugno");
    assert.equal(Number(games),1);
  } else {
    assert(evidence && evidence.season===season && evidence.division===division && [evidence.home,evidence.away].includes(club), name+" "+club);
    if(["NETERE","NETEER"].includes(division))assert(clubSeasons.has([season,division,club].join("|")));
  }
  assert(Number(games)>0);
  const key=engine.clueKey(club,db.clueAliases),index=db.playerLookup[id],p=db.players[index];
  assert(p, "Speler ontbreekt: "+id);
  assert(db.clubPlayers[key]?.includes(index), name+" mist "+club);
  assert(p.firstTeamClubs.some(c=>engine.clueKey(c,db.clueAliases)===key));
  const unique=id+"|"+key;
  assert(!seen.has(unique));
  seen.add(unique);
}
const evaluate=(playerId,row,column)=>engine.evaluateAnswer(db,{playerId,row,column});
assert(evaluate("TM187492","Ajax","Borussia Dortmund").accepted);
assert(evaluate("TM74857","Ajax","Barcelona").accepted);
assert(evaluate("TM74857","Ajax","Girona FC").accepted);
assert(evaluate("TM420210","PSV","Feyenoord").accepted);
assert(evaluate("TM568158","Feyenoord","Real Sociedad").accepted);
assert(evaluate("TM1049598","Ajax","Juventus").accepted);
assert(evaluate("TM1141074","Willem II","FC Eindhoven").accepted);
assert(!evaluate("TM1015401","Ajax","De Graafschap").accepted);
assert(!evaluate("FM-FOTMOB-1792483","AZ","Telstar").accepted);
assert(engine.search(db.players.filter(p=>p.id==="TM74857").map(engine.searchEntry),"Mark André ter Stegen").length===1);
assert(evaluate("TM323910","PSV","Heracles Almelo").accepted);
assert(!evaluate("LEGEND-RONALD-KOEMAN","PSV","Telstar").accepted);
assert(evaluate("TM271549","TOP Oss","Telstar").accepted);
assert(db.players[db.playerLookup["TM1175838"]].clubs.includes("Willem II"));
assert(evaluate("TM93081","FC Utrecht","PEC Zwolle").accepted);
assert(evaluate("TM6400","Willem II","RKC Waalwijk").accepted);
assert(!evaluate("TM273054","Ajax","De Graafschap").accepted);
const loans=rows("loan-checks");
assert.equal(loans.length,82);
assert.equal(loans.filter(r=>r[3]==="telt mee").length,79);
for(const [name,club,,status,id,url] of loans){
  if(status!=="telt mee")continue;
  const evidence=played.get(url);
  const index=db.playerLookup[id], key=engine.clueKey(club,db.clueAliases);
  assert(evidence && [evidence.home,evidence.away].includes(club), name+" "+club);
  assert(db.clubPlayers[key]?.includes(index), name+" mist huurclub "+club);
}
assert(engine.audit(db).failed===0);
console.log(summary);
