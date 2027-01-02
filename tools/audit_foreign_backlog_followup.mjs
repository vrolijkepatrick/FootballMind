import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url),e=require('../game/database.js');
const [beforePath,afterPath,evidencePath]=process.argv.slice(2);
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const before=read(beforePath),after=read(afterPath),rows=read(evidencePath);
const old=new Map(before.players.map(p=>[p.id,p])),now=new Map(after.players.map(p=>[p.id,p]));
assert.equal(now.size,after.playerCount);assert.equal(now.size,old.size);assert.deepEqual(before.rules,after.rules);
assert.deepEqual(after.clueAliases,before.clueAliases);
const priorAmb=new Set(before.ambiguities.map(JSON.stringify));
for(const a of after.ambiguities)assert(priorAmb.has(JSON.stringify(a)),JSON.stringify(a));
const expected=new Set(rows.map(r=>r.id));
let changed=0,checked=0,clubChecks=0,countryChecks=0,pairs=0,negative=0,reuse=0,aliases=0,sourceWitnesses=0;
for(const [id,p] of old){
 const n=now.get(id);assert(n,id);assert.equal(n.name,p.name);
 for(const f of ['clubs','firstTeamClubs','internationalTeams','awards','competitions','aliases','sourceIds','sources']){
  const s=new Set(n[f]||[]);for(const v of p[f]||[])assert(s.has(v),`lost ${id} ${f} ${v}`);
 }
 if(p.cupWins)assert.deepEqual(p.cupWins,n.cupWins);
 if(p.image)assert.equal(p.image,n.image);
 if(JSON.stringify(p)!==JSON.stringify(n)){assert(expected.has(id),`unexpected change ${id}`);changed++}
}
assert.equal(changed,expected.size);
const key=x=>e.clueKey(x,after.clueAliases);
const sourceIDs=new Map();for(const p of after.players)for(const id of p.sourceIds){if(!sourceIDs.has(id))sourceIDs.set(id,new Set());sourceIDs.get(id).add(p.id)}
for(const p of before.players)for(const id of p.sourceIds)assert(sourceIDs.get(id).has(p.id));
for(const r of rows){
 const p=now.get(r.id),ix=after.playerLookup[p.id];assert.equal(after.players[ix].id,p.id);
 assert(after.nameLookup[e.norm(p.name)].includes(ix));const entry=e.searchEntry(p);assert.equal(e.searchScore(entry,e.norm(p.name)),0);checked++;
 for(const n of p.aliases){assert(after.nameLookup[e.norm(n)].includes(ix));aliases++}
 for(const c of r.change.internationalTeams){assert(p.internationalTeams.some(v=>key(v)===key(c)),[p.name,c]);assert(after.countryPlayers[key(c)].includes(ix));countryChecks++;
  for(const club of p.clubs.filter(x=>key(x)!==key(c))){assert(e.evaluateAnswer(after,{playerId:p.id,row:c,column:club}).accepted,[p.name,c,club]);pairs++;
   assert(e.evaluateAnswer(after,{playerId:p.id,row:c,column:club,usedPlayerIds:[p.id]}).accepted);reuse++;
  }
  assert(!e.evaluateAnswer(after,{playerId:p.id,row:c,column:'__nonexistent_test_club_20261231__'}).accepted);negative++;
 }
 for(const c of r.change.firstTeamClubs){
  assert(p.firstTeamClubs.some(v=>key(v)===key(c)),[p.id,c]);assert(after.clubPlayers[key(c)].includes(ix));clubChecks++;
  const v=r.clubMatches.filter(w=>key(w.target)===key(c));assert(v.length,[p.id,c]);for(const w of v){assert(w.birthDate && w.witnesses?.length && w.source && w.positiveMatchRows>0);const check=z=>{assert(z.source && z.sourcePlayerId && z.birthDate===w.birthDate && z.matchId && z.matchDate && z.identity.id===r.id && z.identity.birthDate===z.birthDate && z.identity.reep_id && z.clubId && z.sourceClub);if(z.kind==="11footy"){assert(z.matchMinutes>0 && (z.started || z.minuteOn!==null || z.cameOn===1) && z.sameSideLineup)}else if(z.kind==="wyscout"){assert(z.eventId && z.eventName && ["1H","2H"].includes(z.eventPeriod) && z.eventSecond>=0)}else assert.fail(z.kind)};for(const z of w.witnesses)check(z);check(w.identityAnchor);sourceWitnesses++}
  for(const other of p.clubs.filter(x=>key(x)!==key(c))){assert(e.evaluateAnswer(after,{playerId:p.id,row:c,column:other}).accepted,[p.name,c,other]);pairs++}
  assert(!e.evaluateAnswer(after,{playerId:p.id,row:c,column:'__nonexistent_test_club_20270101__'}).accepted);negative++;

  for(const country of p.internationalTeams){assert(e.evaluateAnswer(after,{playerId:p.id,row:country,column:c}).accepted);pairs++}
 }
 if(r.change.internationalTeams.length){
   assert(r.nationalityEvidence.length);
   for(const ne of r.nationalityEvidence){
      assert(ne.source && ne.birthDate && ne.identityEvidence && ne.countries.length);
      const w=ne.identityClubWitness;assert(w.games>0 && w.dob===ne.birthDate && w.id && w.stats && w.roster);
      for(const country of ne.countries)assert(r.change.internationalTeams.some(x=>key(x)===key(country)));
      sourceWitnesses++;
   }
 }

}
const a=e.audit(after);assert.equal(a.failed,0);
console.log(JSON.stringify({before:before.playerCount,after:after.playerCount,changed,checked,clubChecks,countryChecks,sourceWitnesses,pairs,negative,reuse,aliases,engineAudit:[a.passed,a.failed],lostFields:0,duplicateCanonicalIDs:0,newAmbiguities:0},null,2));
