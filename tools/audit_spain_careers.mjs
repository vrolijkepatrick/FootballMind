import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url), engine=require('../game/database.js');
const [beforePath,afterPath,evidencePath,summaryPath]=process.argv.slice(2);
const before=JSON.parse(fs.readFileSync(beforePath)),after=JSON.parse(fs.readFileSync(afterPath)), evidence=JSON.parse(fs.readFileSync(evidencePath)),summary=JSON.parse(fs.readFileSync(summaryPath));
const repairs=JSON.parse(fs.readFileSync(new URL("../data/carrierecontrole/spanje-identiteitscorrecties.json",import.meta.url)));
const allowed=new Set(repairs.flatMap(r=>Object.entries(r.remove).flatMap(([f,vs])=>vs.map(v=>JSON.stringify([r.id,f,v])))));
const intentionalLosses=[];
const byId=new Map(after.players.map(p=>[p.id,p])),oldById=new Map(before.players.map(p=>[p.id,p]));
assert.equal(byId.size,after.players.length,'duplicate canonical ID');
assert.equal(after.playerCount,after.players.length);assert.equal(before.players.length+summary.newPlayers,after.players.length);
const allowedResolved=new Set(['Luis Suárez','Raúl']);assert.deepEqual(after.ambiguities,before.ambiguities.filter(a=>!(a.layer==='legend'&&allowedResolved.has(a.name))),'unexpected ambiguity change');assert.deepEqual(after.rules,before.rules,'rules changed');
let lost=0,clubChecks=0,pairChecks=0,nameChecks=0,aliasChecks=0,negativeChecks=0,identityChecks=0;
const identitiesBefore=new Map(),identitiesAfter=new Map();
function remember(m,id,p){if(!m.has(id))m.set(id,new Set());m.get(id).add(p.id)}
for(const p of before.players){const n=byId.get(p.id);assert(n,`lost player ${p.id}`);for(const field of ['clubs','firstTeamClubs','internationalTeams','awards','competitions','aliases','sourceIds','sources']){const values=new Set(n[field]||[]);for(const val of p[field]||[]){if(!values.has(val)){const k=JSON.stringify([p.id,field,val]);if(allowed.has(k))intentionalLosses.push({id:p.id,field,value:val});else{console.error('lost',p.id,field,val);lost++}}}}assert.equal(n.name,p.name);if(p.image)assert.equal(n.image,p.image);if(p.cupWins)assert.deepEqual(n.cupWins,p.cupWins);for(const id of p.sourceIds||[])remember(identitiesBefore,id,p)}
assert.equal(lost,0);for(const r of repairs){const p=byId.get(r.id);for(const [f,vs] of Object.entries(r.remove)){for(const v of vs)assert(!(p[f]||[]).includes(v),`false fact retained ${r.id} ${f} ${v}`)}for(const a of r.addAwards||[])assert(p.awards.includes(a),`missing correct award ${r.id} ${a}`);if(r.identity!==p.name)assert(p.aliases.includes(r.identity));}for(const p of after.players)for(const id of p.sourceIds||[])remember(identitiesAfter,id,p);
for(const [id,p] of identitiesAfter)assert(p.size<=(identitiesBefore.get(id)?.size||1),`new shared source ID ${id}`);
const allEntries=after.players.map(engine.searchEntry);
for(const row of evidence){const p=byId.get(row.id);assert(p,`missing ${row.id}`);const idx=after.playerLookup[p.id];assert.equal(after.players[idx].id,p.id);assert(after.nameLookup[engine.norm(p.name)].includes(idx));nameChecks++;
const entry=allEntries[idx];assert.equal(engine.searchScore(entry,engine.norm(p.name)),0);
for(const a of p.aliases||[]){assert(after.nameLookup[engine.norm(a)].includes(idx));assert.equal(engine.searchScore(entry,engine.norm(a)),0);aliasChecks++}
for(const c of row.changes){const k=engine.clueKey(c.club,after.clueAliases);assert(p.firstTeamClubs.some(x=>engine.clueKey(x,after.clueAliases)===k),`missing senior ${p.id} ${c.club}`);assert(after.clubPlayers[k]?.includes(idx));assert(after.cluePlayers[k]?.includes(idx));assert(engine.playerMatchesClue(p,c.club,after.clueAliases));clubChecks++;
const other=p.clubs.find(x=>engine.clueKey(x,after.clueAliases)!==k);if(other){assert(engine.evaluateAnswer(after,{playerId:p.id,row:c.club,column:other,query:p.name}).accepted);assert(engine.evaluateAnswer(after,{playerId:p.id,row:c.club,column:other,usedPlayerIds:[p.id]}).accepted);pairChecks++}
assert(!engine.evaluateAnswer(after,{playerId:p.id,row:c.club,column:'__nonexistent_club_spanish_career_audit__'}).accepted);negativeChecks++;
}}
for(const x of summary.newPlayerProfiles){const p=byId.get(x.id);assert(p,`new identity missing ${x.id}`);assert(!oldById.has(x.id));assert.equal(p.name,x.name);assert(p.firstTeamClubs.length);assert.equal(identitiesAfter.get(x.id)?.size,1);identityChecks++}
const negativeCases=[['LEGEND-LASZLO-KUBALA','Pro Patria'],['TM424784','Barcelona'],['TM424784','Ajax'],['TM424784','Watford'],['TM1174407','Real Madrid'],['TM520093','Real Madrid'],['TM479587','Real Madrid']];
for(const [id,club] of negativeCases){const p=byId.get(id);assert(p);assert(!engine.playerMatchesClue(p,club,after.clueAliases),`${p.name} wrongly linked with ${club}`);const other=p.clubs[0];assert(!engine.evaluateAnswer(after,{playerId:id,row:club,column:other,query:p.name}).accepted);negativeChecks++;}
const names=['Telmo Zarra','Andoni Zubizarreta','Quini','Laszlo Kubala','Alfredo Di Stefano','Luis Suárez Miramontes','Raúl González Blanco','Luis Javier Suárez Charris','Luis Alberto Suárez Díaz'];
for(const n of names){const target=after.players.find(p=>[p.name,...(p.aliases||[])].some(a=>engine.norm(a)===engine.norm(n)));assert(target,n);assert(engine.search(allEntries,n,30).some(r=>r.player.id===target.id),`search ${n}`)}
console.log(JSON.stringify({before:before.playerCount,after:after.playerCount,clubChecks,pairChecks,negativeChecks,nameChecks,aliasChecks,globalSearchChecks:names.length,newIdentityChecks:identityChecks,lostFields:lost,intentionalLosses,ambiguousBefore:before.ambiguities.length,ambiguousAfter:after.ambiguities.length,duplicateCanonicalIDs:0,negativeCases:negativeCases.map(([id,club])=>({id,club,firstTeamAccepted:false})),reuse:after.rules.allowPlayerReuse},null,2));
