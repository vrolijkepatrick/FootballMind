import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url),e=require('../game/database.js');
const files=['FootballMind_database.json','FootballMind_legends.json','FootballMind_career_corrections.json','FootballMind_club_competitions.json'];
const read=f=>JSON.parse(fs.readFileSync(new URL('../data/'+f,import.meta.url),'utf8'));
const d=process.argv[2]?JSON.parse(fs.readFileSync(process.argv[2],'utf8')):e.build(...files.map(read));
const entries=d.players.filter(p=>p.name.toLowerCase()==='marco boogers');assert.equal(entries.length,1);const p=entries[0];assert.equal(p.id,'FM-PANINI-526781a6c1cae4');
const clubs=['FC Dordrecht','FC Utrecht','Fortuna Sittard','RKC Waalwijk','Sparta Rotterdam','West Ham United','FC Volendam'];
assert(p.internationalTeams.includes('Nederland'));for(const club of clubs)assert(p.firstTeamClubs.some(c=>e.clueKey(c,d.clueAliases)===e.clueKey(club,d.clueAliases)),club);
assert(e.search(d.players.map(e.searchEntry),'Marco Boogers').some(x=>x.player.id===p.id));
let pairChecks=0;const clues=[...clubs,'Nederland'];for(let i=0;i<clues.length;i++)for(let j=i+1;j<clues.length;j++){const r=e.evaluateAnswer(d,{playerId:p.id,row:clues[i],column:clues[j],cellAvailable:true,usedPlayerIds:[p.id]});assert(r.accepted,JSON.stringify(r.debug));pairChecks++;}
assert(e.evaluateAnswer(d,{playerId:p.id,row:'Nederland',column:'West Ham'}).accepted);assert(!e.evaluateAnswer(d,{playerId:p.id,row:'Nederland',column:'FC Groningen'}).accepted);
const q=d.players[d.playerLookup['TM645686']];assert.equal(q.name,'Lamare Bogarde');assert(q.firstTeamClubs.includes('Bristol Rovers'));assert(q.firstTeamClubs.includes('Aston Villa'));assert(e.evaluateAnswer(d,{playerId:q.id,row:'Nederland',column:'Aston Villa'}).accepted);assert(e.evaluateAnswer(d,{playerId:q.id,row:'Nederland',column:'Bristol Rovers'}).accepted);assert(!e.evaluateAnswer(d,{playerId:q.id,row:'Nederland',column:'West Ham United'}).accepted);
const a=e.audit(d);assert.equal(a.failed,0);console.log(JSON.stringify({playerCount:d.playerCount,boogers:{id:p.id,clubs:p.clubs,firstTeamClubs:p.firstTeamClubs,countryClue:'Nederland',pairChecks,westHamAlias:true,groningenRejected:true},bogarde:{id:q.id,clubs:q.clubs,firstTeamClubs:q.firstTeamClubs,westHamRejected:true,astonVillaAndBristolAccepted:true},engineAudit:[a.passed,a.failed]},null,2));
