import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url), e=require('../game/database.js');
const files=['FootballMind_database.json','FootballMind_legends.json','FootballMind_career_corrections.json','FootballMind_club_competitions.json'];
const read=f=>JSON.parse(fs.readFileSync(new URL('../data/'+f,import.meta.url),'utf8'));
const d=process.argv[2]?JSON.parse(fs.readFileSync(process.argv[2],'utf8')):e.build(...files.map(read));
const entries=d.players.filter(p=>p.name.toLowerCase()==='john de wolf');
assert.equal(entries.length,1);const p=entries[0]; assert.equal(p.id,'LEGEND-JOHN-DE-WOLF');
const clubs=['Sparta Rotterdam','FC Groningen','Feyenoord','Wolverhampton Wanderers','VVV-Venlo','H. Ashkelon','Helmond Sport'];
for(const club of clubs){assert(p.firstTeamClubs.some(c=>e.clueKey(c,d.clueAliases)===e.clueKey(club,d.clueAliases)),club)}
assert(e.search(d.players.map(e.searchEntry),'John de Wolf').some(x=>x.player.id===p.id));
let pairChecks=0;
for(let i=0;i<clubs.length;i++)for(let j=i+1;j<clubs.length;j++){
  const result=e.evaluateAnswer(d,{playerId:p.id,row:clubs[i],column:clubs[j],cellAvailable:true,usedPlayerIds:[p.id]});assert(result.accepted,JSON.stringify(result.debug));pairChecks++;
}
assert(e.evaluateAnswer(d,{playerId:p.id,row:'Sparta',column:'Feyenoord',cellAvailable:true}).accepted);
assert(!e.evaluateAnswer(d,{playerId:p.id,row:'Ajax',column:'Feyenoord',cellAvailable:true}).accepted);
const a=e.audit(d);assert.equal(a.failed,0);
console.log(JSON.stringify({player:p.name,id:p.id,playerCount:d.playerCount,clubs:p.clubs,firstTeamClubs:p.firstTeamClubs,pairChecks,spartaAlias:true,negativeCase:true,reuse:true,engineAudit:[a.passed,a.failed]},null,2));
