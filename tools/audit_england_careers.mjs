import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url), engine=require('../game/database.js');
const [beforePath,afterPath,evidencePath]=process.argv.slice(2);
const before=JSON.parse(fs.readFileSync(beforePath)),after=JSON.parse(fs.readFileSync(afterPath)), evidence=JSON.parse(fs.readFileSync(evidencePath));
const byId=new Map(after.players.map(p=>[p.id,p])),oldById=new Map(before.players.map(p=>[p.id,p]));
assert.equal(byId.size,after.players.length,'duplicate canonical ID');
assert.equal(after.playerCount,after.players.length);assert.equal(before.players.length+2,after.players.length);
assert.equal(after.ambiguities.length,before.ambiguities.length,'identity ambiguities changed');
assert.deepEqual(after.rules,before.rules,'rules changed');
let lost=0,clubChecks=0,pairChecks=0,nameChecks=0,aliasChecks=0,negativeChecks=0;
for(const p of before.players){const n=byId.get(p.id);assert(n,`lost player ${p.id}`);for(const field of ['clubs','firstTeamClubs','internationalTeams','awards','competitions','aliases','sourceIds','sources']){const values=new Set(n[field]||[]);for(const val of p[field]||[]){if(!values.has(val)){console.error('lost',p.id,field,val);lost++}}}assert.equal(n.name,p.name);if(p.image)assert.equal(n.image,p.image);if(p.cupWins)assert.deepEqual(n.cupWins,p.cupWins)}
assert.equal(lost,0);
const allEntries=after.players.map(engine.searchEntry);
const baselineKeys=new Set(before.players.flatMap(p=>p.clubs.map(c=>engine.clueKey(c,before.clueAliases))));
for(const row of evidence){const p=byId.get(row.id);assert(p,`missing ${row.id}`);const idx=after.playerLookup[p.id];assert.equal(after.players[idx].id,p.id);assert(after.nameLookup[engine.norm(p.name)].includes(idx));nameChecks++;
const entry=allEntries[idx];assert.equal(engine.searchScore(entry,engine.norm(p.name)),0);
for(const a of p.aliases||[]){assert(after.nameLookup[engine.norm(a)].includes(idx));assert.equal(engine.searchScore(entry,engine.norm(a)),0);aliasChecks++}
for(const c of row.changes){const k=engine.clueKey(c.club,after.clueAliases);assert(p.firstTeamClubs.some(x=>engine.clueKey(x,after.clueAliases)===k),`missing senior ${p.id} ${c.club}`);assert(after.clubPlayers[k]?.includes(idx));assert(after.cluePlayers[k]?.includes(idx));assert(engine.playerMatchesClue(p,c.club,after.clueAliases));clubChecks++;
const other=p.clubs.find(x=>engine.clueKey(x,after.clueAliases)!==k);if(other){assert(engine.evaluateAnswer(after,{playerId:p.id,row:c.club,column:other,query:p.name}).accepted);assert(engine.evaluateAnswer(after,{playerId:p.id,row:c.club,column:other,usedPlayerIds:[p.id]}).accepted);pairChecks++}
assert(!engine.evaluateAnswer(after,{playerId:p.id,row:c.club,column:'__nonexistent_club_english_career_audit__'}).accepted);negativeChecks++;
}}
const negativeCases=[['TM38253','1.FSV Mainz 05'],['TM102226','Hannover 96'],['TM112935','RB Leipzig'],['TM170527','FC Augsburg'],['TM170527','Borussia Mönchengladbach'],['FM-SOCCERBASE-55921','Swansea City']];
for(const [id,club] of negativeCases){const p=byId.get(id);assert(p);assert(!engine.playerMatchesClue(p,club,after.clueAliases),`${p.name} wrongly linked with ${club}`);negativeChecks++}
// Global search through real engine: sample from distinct actual correction cases,
// including the new lower-league players. Do not expect every common name in top 30.
const names=['Wes Morgan','Jesse Joronen','Alex Hurst','Scott Barrow','Adriano Moke','Glen Kamara','Sammie Szmodics','Matej Vydra','Joel Robles'];
for(const n of names){const target=after.players.find(p=>p.name===n);assert(target,n);assert(engine.search(allEntries,n,30).some(r=>r.player.id===target.id),`search ${n}`)}
const report={before:before.playerCount,after:after.playerCount,clubChecks,pairChecks,negativeChecks,nameChecks,aliasChecks,globalSearchChecks:names.length,lostFields:lost,ambiguousBefore:before.ambiguities.length,ambiguousAfter:after.ambiguities.length,duplicateCanonicalIDs:0,negativeCases:negativeCases.map(([id,club])=>({id,club,accepted:false})),reuse:after.rules.allowPlayerReuse};
console.log(JSON.stringify(report,null,2));
