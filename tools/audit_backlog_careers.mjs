import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url),engine=require('../game/database.js');
const [beforePath,afterPath,out]=process.argv.slice(2);
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const before=read(beforePath),after=read(afterPath),evidence=read(out+'/evidence.json'),summary=read(out+'/summary.json'),resolutions=read(out+'/resolutions.json'),maps=read(out+'/alias-mapping.json').countrySpecificAliases;
const byId=new Map(after.players.map(p=>[p.id,p])),oldById=new Map(before.players.map(p=>[p.id,p]));
assert.equal(byId.size,after.players.length,'duplicate canonical ID');
assert.equal(after.playerCount,after.players.length);
assert.equal(after.playerCount,before.playerCount+summary.newPlayers);
assert.deepEqual(after.rules,before.rules);
const previousAmb=new Set(before.ambiguities.map(v=>JSON.stringify(v)));
for(const amb of after.ambiguities)assert(previousAmb.has(JSON.stringify(amb)),`new ambiguous identity ${JSON.stringify(amb)}`);
let lost=0,clubChecks=0,pairChecks=0,nameChecks=0,aliasChecks=0,negativeChecks=0,identityChecks=0,ledgerChecks=0,ledgerIdentityChecks=0;
const identitiesBefore=new Map(),identitiesAfter=new Map();
function remember(m,id,p){if(!m.has(id))m.set(id,new Set());m.get(id).add(p.id)}
for(const p of before.players){const n=byId.get(p.id);assert(n,`lost player ${p.id}`);for(const field of ['clubs','firstTeamClubs','internationalTeams','awards','competitions','aliases','sourceIds','sources']){const values=new Set(n[field]||[]);for(const val of p[field]||[]){if(!values.has(val)){console.error('lost',p.id,field,val);lost++}}}assert.equal(n.name,p.name);if(p.image)assert.equal(n.image,p.image);if(p.cupWins)assert.deepEqual(n.cupWins,p.cupWins);for(const id of p.sourceIds||[])remember(identitiesBefore,id,p)}
assert.equal(lost,0);
for(const p of after.players)for(const id of p.sourceIds||[])remember(identitiesAfter,id,p);
for(const [id,p] of identitiesAfter)assert(p.size<=(identitiesBefore.get(id)?.size||1),`new shared source ID ${id}`);
const allEntries=after.players.map(engine.searchEntry);
const normMap=Object.fromEntries(Object.entries(maps).map(([ct,m])=>[ct,Object.fromEntries(Object.entries(m).map(([a,b])=>[engine.norm(a),b]))]));
const seniorKeys=new Map();
const senior=p=>{let a=seniorKeys.get(p.id);if(!a){a=new Set((p.firstTeamClubs||[]).map(v=>engine.clueKey(v,after.clueAliases)));seniorKeys.set(p.id,a)}return a};
const validWitness=v=>{assert(v.matchMinutes>0,'nonpositive minutes');assert(v.matchDate&&v.sourcePlayerId,'missing source ID/date');if(v.source.includes('transfermarkt-datasets'))assert(v.sameSideLineup&&v.clubId&&v.gameId,'missing TM lineup evidence');else assert(v.teamId&&v.matchId,'missing 11footy actual match witness')};
for(const row of evidence){const p=byId.get(row.id);assert(p,`missing ${row.id}`);const idx=after.playerLookup[p.id];assert.equal(after.players[idx].id,p.id);assert(after.nameLookup[engine.norm(p.name)].includes(idx));nameChecks++;
 const entry=allEntries[idx];assert.equal(engine.searchScore(entry,engine.norm(p.name)),0);
 for(const a of p.aliases||[]){assert(after.nameLookup[engine.norm(a)].includes(idx));assert.equal(engine.searchScore(entry,engine.norm(a)),0);aliasChecks++}
 for(const c of row.changes){const k=engine.clueKey(c.club,after.clueAliases);assert(senior(p).has(k),`missing senior ${p.id} ${c.club}`);assert(after.clubPlayers[k]?.includes(idx));assert(after.cluePlayers[k]?.includes(idx));assert(engine.playerMatchesClue(p,c.club,after.clueAliases));assert(c.evidence.length);for(const v of c.evidence)validWitness(v);clubChecks++;
 const other=p.clubs.find(x=>engine.clueKey(x,after.clueAliases)!==k);if(other){assert(engine.evaluateAnswer(after,{playerId:p.id,row:c.club,column:other,query:p.name}).accepted);assert(engine.evaluateAnswer(after,{playerId:p.id,row:c.club,column:other,usedPlayerIds:[p.id]}).accepted);pairChecks++}
 assert(!engine.evaluateAnswer(after,{playerId:p.id,row:c.club,column:'__nonexistent_backlog_audit_club__'}).accepted);negativeChecks++;
 }}
for(const x of summary.newPlayerProfiles){const p=byId.get(x.id);assert(p,`new identity missing ${x.id}`);assert(!oldById.has(x.id));assert.equal(p.name,x.name);assert(p.firstTeamClubs.length);assert.equal(identitiesAfter.get(x.id)?.size,1);identityChecks++}
const ledgerIds=new Set(),ledgerRows=new Set();let missing=[];
for(const row of resolutions){const p=byId.get(row.id);assert(p,`resolved identity not in game ${row.id}`);const rowKey=JSON.stringify([row.file,row.index,row.rowHash,row.land]);assert(!ledgerRows.has(rowKey),'duplicate resolution row');ledgerRows.add(rowKey);ledgerIds.add(row.id);
 for(const e of row.proof){assert(e.witnesses?.length);e.witnesses.forEach(validWitness);if(!e.club){ledgerIdentityChecks++;continue}
   const ks=new Set();for(const w of e.witnesses){const m=normMap[w.country]||{};const mapped=m[engine.norm(w.sourceClub)]||m[engine.norm(e.club)]||e.club;for(const label of [e.club,w.sourceClub,mapped])ks.add(engine.clueKey(label,after.clueAliases))}
   if(![...ks].some(k=>senior(p).has(k))){missing.push([p.id,e.club,[...ks],row.file]);continue}
   ledgerChecks++;
 }
}
if(missing.length){console.error('ledger confirmed clubs missing',missing.length,JSON.stringify(missing.slice(0,30)));assert.equal(missing.length,0)}
// Prior identity repair regressions: these are specifically invalid, not just missing first-team evidence.
const negativeCases=[['LEGEND-LASZLO-KUBALA','Pro Patria'],['TM424784','Barcelona'],['TM424784','Ajax'],['TM424784','Watford'],['TM1174407','Real Madrid'],['TM520093','Real Madrid'],['TM479587','Real Madrid']];
for(const [id,club] of negativeCases){const p=byId.get(id);assert(p);assert(!engine.playerMatchesClue(p,club,after.clueAliases),`wrong historical/identity clue ${p.name} ${club}`);assert(!engine.evaluateAnswer(after,{playerId:id,row:club,column:p.clubs[0],query:p.name}).accepted);negativeChecks++;}
assert(!byId.get('TM44352').awards.includes("Ballon d'Or"));assert(byId.get('LEGEND-LUIS-SUAREZ-SPANJE').awards.includes("Ballon d'Or"));
console.log(JSON.stringify({before:before.playerCount,after:after.playerCount,clubChecks,pairChecks,negativeChecks,nameChecks,aliasChecks,newIdentityChecks:identityChecks,ledgerChecks,ledgerIdentityChecks,ledgerRows:ledgerRows.size,ledgerUniquePlayers:ledgerIds.size,lostFields:lost,ambiguousBefore:before.ambiguities.length,ambiguousAfter:after.ambiguities.length,duplicateCanonicalIDs:0,newSharedSourceIds:0,reuse:after.rules.allowPlayerReuse},null,2));
