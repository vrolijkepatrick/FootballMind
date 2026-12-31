import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url),e=require('../game/database.js');
const files=['FootballMind_database.json','FootballMind_legends.json','FootballMind_career_corrections.json','FootballMind_club_competitions.json'];
const read=f=>JSON.parse(fs.readFileSync(new URL('../data/'+f,import.meta.url),'utf8'));
const d=process.argv[2]?JSON.parse(fs.readFileSync(process.argv[2],'utf8')):e.build(...files.map(read));
const entries=d.players.filter(p=>p.name.toLowerCase()==='didier martel');assert.equal(entries.length,1);const p=entries[0];assert.equal(p.id,'FM-PANINI-cfbf5bced3433f');
const clubs=['FC Utrecht','Vitesse','Helmond Sport','Nîmes Olympique','LB Châteauroux','ASOA Valence','Paris Saint-Germain'];
assert(p.internationalTeams.includes('Frankrijk'));for(const club of clubs)assert(p.firstTeamClubs.some(c=>e.clueKey(c,d.clueAliases)===e.clueKey(club,d.clueAliases)),club);
assert(e.search(d.players.map(e.searchEntry),'Didier Martel').some(x=>x.player.id===p.id));
let pairChecks=0;const clues=[...clubs,'Frankrijk'];for(let i=0;i<clues.length;i++)for(let j=i+1;j<clues.length;j++){const r=e.evaluateAnswer(d,{playerId:p.id,row:clues[i],column:clues[j],cellAvailable:true,usedPlayerIds:[p.id]});assert(r.accepted,JSON.stringify(r.debug));pairChecks++;}
assert(e.evaluateAnswer(d,{playerId:p.id,row:'France',column:'FC Utrecht'}).accepted);assert(!e.evaluateAnswer(d,{playerId:p.id,row:'Frankrijk',column:'Ajax'}).accepted);
const a=e.audit(d);assert.equal(a.failed,0);console.log(JSON.stringify({player:p.name,id:p.id,playerCount:d.playerCount,clubs:p.clubs,firstTeamClubs:p.firstTeamClubs,countryClue:'Frankrijk',pairChecks,alias:true,negativeCase:true,reuse:true,engineAudit:[a.passed,a.failed]},null,2));
