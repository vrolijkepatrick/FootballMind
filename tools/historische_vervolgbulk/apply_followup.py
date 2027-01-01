"""Apply only independently proven positive senior appearances and explicit nationality evidence."""
import json,gzip,collections as C,pathlib as P,unicodedata,re
root=P.Path('FootballMind'); base=json.load(open('round2/baseline-game.json')); players={p['id']:p for p in base['players']}
output=root/'data/FootballMind_career_corrections.json'; cor=json.load(open(output)); lookup={r['id']:r for r in cor['players'] if r.get('id')}
nat=json.load(open('round2/country-confirmed.json')); sc=json.load(open('round2/sc-confirmed.json')); priorSc=json.load(open('sources/sc-confirmed.json'));cand={r['id']:r for r in json.load(open('round2/country-candidates.json'))}
evidence={}; priorById={r['id']:r for r in priorSc}; currentById={r['id']:r for r in sc}
def e(r):return evidence.setdefault(r['id'],{'id':r['id'],'name':players[r['id']]['name'],'change':{'clubs':[],'firstTeamClubs':[],'internationalTeams':[],'sources':[]},'clubMatches':[],'nationalityEvidence':[]})
def extend(r,k,vals):r['change'][k]=list(dict.fromkeys(r['change'][k]+vals))
# Two manually reviewed dual-citizenship profiles. Both country labels are explicitly listed in the same exact-ID source profile.
for id,source in [('FM-PANINI-0c39331f80004e','https://www.transfermarkt.com/aziz-doufikar/profil/spieler/268037'),('FM-PANINI-18235b65ba0a30','https://www.transfermarkt.com/mourad-mghizrat/profil/spieler/4162')]:
 p=cand[id];assert not any(r['id']==id for r in nat)
 nat.append(dict(id=id,name=p['name'],country='Nederland',countries=['Nederland','Marokko'],source=source,sourceEvidence='explicit dual citizenship: Morocco and Netherlands in same source player profile; direct player ID, DOB, and matching previous StatsCrew player identity. Dutch citizenship agrees with Reep; Moroccan nationality corroborated by biography.',sourcePlayerId=p['tm'],birthDate=p['dob'],qid=p['qid'],identityEvidence='exact full name, DOB, stable source ID and verified played games',sources=[source,'https://'+p['wikilang']+'.wikipedia.org/w/index.php?oldid='+str(p['revision'])]))
def norm(s):return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn')).strip()
def key(s):return base['clueAliases'].get(norm(s),norm(s))
variants={'Australië':'Australia','Griekenland':'Greece','Hongarije':'Hungary','Zuid-Afrika':'South Africa','Denemarken':'Denmark','België':'Belgium'}
for r in nat:
 p=players[r['id']];assert not p['internationalTeams']
 x=e(r);countries=r.get('countries',[r['country']]); labels=list(countries);extra=[]
 for country in countries:
  v=variants.get(country)
  if v and key(v)!=key(country):labels.append(v);extra.append(v)
 x['countryLabelVariants']=extra
 extend(x,'internationalTeams',labels);extend(x,'sources',r['sources']+['https://github.com/withqwerty/reep/tree/6cda9c0b89ecc1a314a032ab96749e9a039b9fcd','https://www.wikidata.org/wiki/'+r['qid']])
 # Attach the actual independently verified identity evidence used for the country lookup.
 matches=[w for a in [priorById.get(r['id']),currentById.get(r['id'])] if a for w in a['witnesses'] if w['dob']==r['birthDate'] and w['games']>0 and w['archiveBirthDateVerified']]
 assert matches,r['id']
 w=matches[0]
 if r['sourceEvidence'].startswith('KNVB actual'):
  cr=cand[r['id']]
  if cr.get('revision'):extend(x,'sources',['https://'+cr['wikilang']+'.wikipedia.org/w/index.php?oldid='+str(cr['revision'])])
 extend(x,'sources',[w['stats'],w['roster'],w['sourcePlayerURL']])
 x['nationalityEvidence'].append({**r,'countries':countries,'labelVariants':extra,'identityClubWitness':{k:w[k] for k in ['id','dob','club','season','games','stats','roster','sourcePlayerURL']}})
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
prefix=root/'data/carrierecontrole/panini-vervolgbulk-2027-01-01'
def write_gz(name,data):
 with gzip.open(str(prefix)+name+'.json.gz','wt',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,separators=(',',':'))
write_gz('-bewijzen',list(evidence.values()))
# Do not republish web excerpt text. Preserve distinct attempted query and source URL per candidate.
attempts=C.defaultdict(list)
for f in P.Path('round2').glob('*search.jsonl'):
 for line in f.read_text().splitlines():
  for r in json.loads(line):
   urls=re.findall(r'^.*?\((https?://[^\s]+)\)\s*$',r.get('text',''),re.M)
   attempts[r['id']].append({'query':r['q'],'urls':list(dict.fromkeys(urls)),'retrievalStatus':'results' if urls else 'no indexed results'})
countryHeld=[r for r in json.load(open('round2/country-held.json')) if r['id'] not in {x['id'] for x in nat}]
for h in countryHeld:h['searchAttempts']=attempts.get(h['id'],[])
clubHeld=json.load(open('round2/sc-held.json'))
write_gz('-twijfelgevallen',{'nationality':countryHeld,'club':clubHeld,'sourceHeldSeasons':json.load(open('round2/source-held.json'))})
previous=json.load(gzip.open(root/'data/carrierecontrole/panini-2027-01-01-hervattingspunten.json.gz','rt'))
selected=json.load(open('round2/selected.json')); done={(r['club'],r['year']) for r in selected};previous['completedSeasons'] += [{k:r[k] for k in ['club','year','league','sourceClub','roster','stats']} for r in selected]
previous['unprocessed']=[r for r in previous['unprocessed'] if (r['club'],r['year']) not in done]
previous['sourceHeldSeasons']+=json.load(open('round2/source-held.json'))
# Retain identity from both rounds plus exact season witnesses, not two copies of the same player.
cum={r['id']:r for r in previous['confirmedClubPlayers']}
for r in sc:
 if r['id'] not in cum:cum[r['id']]=r;continue
 prev=cum[r['id']]
 for k in ['clubAdditions','firstTeamAdditions']:prev[k]=list(dict.fromkeys(prev[k]+r[k]))
 prev['witnesses']=list({(x['id'],x['club'],x['season']):x for x in prev['witnesses']+r['witnesses']}.values())
 cum[r['id']]=prev
previous['confirmedClubPlayers']=list(cum.values())
previous['nationalVerifiedIds']=sorted(set(previous['nationalVerifiedIds'])|{r['id'] for r in nat})
previous['nationalityPending']=[{**h,'identityCandidate':{k:cand[h['id']].get(k) for k in ['name','dob','club','qid','tm','country']}} for h in countryHeld]
previous['nationalitySearchAttempts']=[{'id':id,'attempts':v} for id,v in attempts.items()]
write_gz('-hervattingspunten',previous)
pan=lambda id:any(s.startswith('FM-PANINI-') for s in players[id]['sourceIds'])
nationalpairs=sum(len(x.get('countries',[x['country']])) for x in nat)
summary={'playerCountBefore':base['playerCount'],'playerCountAfterExpected':base['playerCount'],'countryBeforeMissing':sum(not p['internationalTeams'] for p in players.values()),'paniniMissingBefore':sum(not p['internationalTeams'] and pan(p['id']) for p in players.values()),'improved':len(evidence),'paniniImproved':sum(pan(id) for id in evidence),'countryPlayers':len(nat),'nationalityPairs':nationalpairs,'paniniCountryPlayers':sum(pan(r['id']) for r in nat),'countryClueLinks':sum(len(x['change']['internationalTeams']) for x in evidence.values()),'nameVariantClueLinks':sum(len(x.get('countryLabelVariants',[])) for x in evidence.values()),'newClubs':sum(len(x['change']['clubs']) for x in evidence.values()),'firstTeamClubs':sum(len(x['change']['firstTeamClubs']) for x in evidence.values()),'clubWitnessRows':sum(len(x['clubMatches']) for x in evidence.values()),'newPlayers':0,'combinedConfirmedUnique':len({r['id'] for r in nat+sc}),'heldUnique':len({r['id'] for r in countryHeld+clubHeld}),'countryHeldUnique':len(countryHeld),'clubHeldRecords':len(clubHeld),'historicalClubSeasonsRemaining':len(previous['unprocessed']),'completedClubSeasonsCumulative':len(previous['completedSeasons']),'sourceHeldClubSeasonsRemaining':len(previous['sourceHeldSeasons']),'nationalityCandidates':len(cand),'nationalityEvidenceTypes':dict(C.Counter('KNVB youth eligibility (not senior caps)' if r['sourceEvidence'].startswith('KNVB actual youth') else 'KNVB senior eligibility' if r['sourceEvidence'].startswith('KNVB actual senior') else 'explicit citizenship from player profile' for r in nat)),'statsCrew':json.load(open('round2/sc-summary.json')),'newFullCareers':0,'removedLinks':0}
summary['countryAfterMissingExpected']=summary['countryBeforeMissing']-summary['countryPlayers'];summary['paniniMissingAfterExpected']=summary['paniniMissingBefore']-summary['paniniCountryPlayers']
P.Path('round2/applied-evidence.json').write_text(json.dumps(list(evidence.values()),ensure_ascii=False));P.Path('round2/applied-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print(json.dumps(summary,indent=2))
