"""Apply only positive senior-match evidence, preserving all prior corrections."""
import json,gzip,collections as C, pathlib as P
base=json.load(open('baseline-game.json')); players={p['id']:p for p in base['players']}
root=P.Path('FootballMind'); output=root/'data/FootballMind_career_corrections.json'
cor=json.load(open(output)); lookup={r['id']:r for r in cor['players'] if r.get('id')}
nat=json.load(open('sources/national-confirmed.json')); sc=json.load(open('sources/sc-confirmed.json'))
evidence={}
def e(r):
 return evidence.setdefault(r['id'],{'id':r['id'],'name':players[r['id']]['name'],'change':{'clubs':[],'firstTeamClubs':[],'internationalTeams':[],'sources':[]},'clubMatches':[],'nationalMatches':[]})
def extend(r,k,vals):
 r['change'][k]=list(dict.fromkeys(r['change'][k]+vals))
for r in nat:
 assert not players[r['id']]['internationalTeams']; x=e(r)
 extend(x,'internationalTeams',[r['country']]);extend(x,'sources',r['sources']);x['nationalIdentityEvidence']=r;x['nationalMatches']=r['identity']['witnesses']
for r in sc:
 if not(r['clubAdditions'] or r['firstTeamAdditions']):continue
 x=e(r);extend(x,'clubs',r['clubAdditions']);extend(x,'firstTeamClubs',r['firstTeamAdditions'])
 for w in r['witnesses']:
  if w['club'] not in r['firstTeamAdditions']+r['clubAdditions']:continue
  assert w['games']>0 and w['archiveBirthDateVerified']
  x['clubMatches'].append({**w,'target':w['club']})
  extend(x,'sources',[w['stats'],w['roster'],w['sourcePlayerURL']]+(['https://www.wikidata.org/wiki/'+w['wikidataQid']] if w.get('wikidataQid') else []))
for id,r in evidence.items():
 assert id not in cor['identityOverrides'],id
 p=players[id]; row=lookup.get(id)
 if row is None:row={'id':id,'name':p['name']};cor['players'].append(row)
 for k,vals in r['change'].items():
  if vals:row[k]=list(dict.fromkeys(row.get(k,[])+vals))
output.write_text(json.dumps(cor,ensure_ascii=False,indent=2)+'\n')
prefix=root/'data/carrierecontrole/panini-2027-01-01'
prefix.parent.mkdir(exist_ok=True)
def write_gz(name,data):
 with gzip.open(str(prefix)+name+'.json.gz','wt',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,separators=(',',':'))
write_gz('-bewijzen',list(evidence.values()))
write_gz('-twijfelgevallen',{'national':json.load(open('sources/national-held.json')),'club':json.load(open('sources/sc-held.json'))})
selected=json.load(open('sources/sc/selected.json')); done={(r['club'],r['year']) for r in selected}; plan=json.load(open('sources/statscrew-plan.json'))
write_gz('-hervattingspunten',{'completedSeasons':[{k:r[k] for k in ['club','year','league','sourceClub','roster','stats'] if k in r} for r in selected],'confirmedClubPlayers':sc,'unprocessed':[{k:r[k] for k in ['club','year','players']} for r in plan if (r['club'],r['year']) not in done]})
pan=lambda id:any(s.startswith('FM-PANINI-') for s in players[id]['sourceIds'])
summary={'playerCountBefore':base['playerCount'],'playerCountAfterExpected':base['playerCount'],'countryBeforeMissing':sum(not p['internationalTeams'] for p in players.values()),'paniniMissingBefore':sum(not p['internationalTeams'] and pan(p['id']) for p in players.values()),'improved':len(evidence),'paniniImproved':sum(pan(id) for id in evidence),'countryLinks':len(nat),'paniniCountryLinks':sum(pan(r['id']) for r in nat),'newClubs':sum(len(x['change']['clubs']) for x in evidence.values()),'firstTeamClubs':sum(len(x['change']['firstTeamClubs']) for x in evidence.values()),'clubWitnessRows':sum(len(x['clubMatches']) for x in evidence.values()),'nationalWitnessRows':sum(len(x['nationalMatches']) for x in evidence.values()),'newPlayers':0,'combinedConfirmedUnique':len({r['id'] for r in nat+sc}),'heldUnique':len({r['id'] for r in json.load(open('sources/national-held.json'))+json.load(open('sources/sc-held.json'))}),'historicalClubSeasonsRemaining':len(plan)-len(done),'statsCrew':json.load(open('sources/sc-summary.json'))}
summary['countryAfterMissingExpected']=summary['countryBeforeMissing']-summary['countryLinks'];summary['paniniMissingAfterExpected']=summary['paniniMissingBefore']-summary['paniniCountryLinks']
P.Path('sources/applied-evidence.json').write_text(json.dumps(list(evidence.values()),ensure_ascii=False));P.Path('sources/applied-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print(json.dumps(summary,indent=2))
