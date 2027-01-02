import json,gzip,collections as C,pathlib as P,unicodedata,re,hashlib
root=P.Path('FootballMind');b=json.load(open('round5/baseline-game.json'));players={r['id']:r for r in b['players']};e=json.load(open('round5/applied-evidence.json'));s=json.load(open('round5/summary.json'));rs=json.load(open('round5/resolved.json'))
def n(t):return re.sub(r'[^a-z0-9]+',' ',''.join(c for c in unicodedata.normalize('NFD',t.casefold()) if unicodedata.category(c)!='Mn')).strip()
def k(t):return b['clueAliases'].get(''.join(c for c in unicodedata.normalize('NFD',t.lower()) if unicodedata.category(c)!='Mn'),n(t))
# Manual country-specific grouping of unambiguous aliases seen in candidate report. This does not alter game alias rules.
families={
 'England':[['Wigan','Wigan Athletic'],['Derby','Derby County'],['Birmingham','Birmingham City'],['Blackburn','Blackburn Rovers'],['Bolton','Bolton Wanderers'],['Charlton','Charlton Athletic'],['Newcastle','Newcastle United'],['Leeds','Leeds United'],['Norwich','Norwich City'],['West Brom','West Bromwich Albion'],['Ipswich','Ipswich Town'],['Leicester','Leicester City'],['Sheffield Utd','Sheff Utd','Sheffield United'],['Sheffield Wed','Sheffield Wednesday'],['Tottenham','Tottenham Hotspur'],['Wolves','Wolverhampton Wanderers'],['QPR','Queens Park Rangers'],['Nottingham','Nottingham Forest'],['Coventry','Coventry City'],['Preston','Preston North End'],['Bournemouth','AFC Bournemouth']],
 'France':[['Lille','LOSC Lille','Lille OSC','Lille OSC Métropole'],['Metz','FC Metz'],['Lens','RC Lens'],['Montpellier','Montpellier HSC'],['Bastia','SC Bastia'],['Valenciennes','Valenciennes FC','US Valenciennes'],['Brest','Stade Brestois','Stade Brestois 29'],['Reims','Stade Reims','Stade de Reims'],['Nantes','FC Nantes'],['Auxerre','AJ Auxerre'],['Dijon','Dijon FCO'],['Grenoble','Grenoble Foot 38'],['Dunkerque','USL Dunkerque'],['Red Star FC 93','Red Star FC','Red Star'],['Strasbourg','R. Strasbourg','RC Strasbourg Alsace','RC Strasbourg'],['Rennes','Stade Rennais','Stade Rennais FC'],['Lorient','FC Lorient'],['Sochaux','FC Sochaux','FC Sochaux-Montbéliard'],['Pau','Pau FC'],['Annecy','FC Annecy'],['Troyes','ESTAC Troyes'],['Lyon','Olympique Lyon','Olympique Lyonnais'],['Marseille','Olympique Marseille','Olympique de Marseille'],['Monaco','AS Monaco'],['Nice','OGC Nice'],['Paris Saint-Germain','PSG']],
 'Spain':[['Athletic Club','Athletic Bilbao','Athletic Club Bilbao','Athletic'],['Mallorca','RCD Mallorca'],['Osasuna','CA Osasuna'],['Leganés','CD Leganés'],['Elche','Elche CF'],['Córdoba','Córdoba CF'],['Alavés','Deportivo Alavés'],['Eibar','SD Eibar'],['Gimnàstic','Gimnàstic de Tarragona'],['Getafe','Getafe CF'],['Girona','Girona FC'],['Celta Vigo','Celta de Vigo','RC Celta de Vigo'],['Castellón','CD Castellón'],['Las Palmas','UD Las Palmas'],['Almería','UD Almería'],['Deportivo','Dep. La Coruña','Deportivo La Coruña','RC Deportivo de La Coruña'],['Real Betis','Real Betis Balompié'],['Villarreal','Villarreal CF'],['Barcelona','FC Barcelona'],['Real Madrid','Real Madrid CF'],['Atlético Madrid','Atlético de Madrid'],['Málaga','Málaga CF'],['Espanyol','RCD Espanyol'],['Levante','Levante UD'],['Real Sociedad','Real Sociedad de Fútbol'],['Cádiz','Cádiz CF'],['Huesca','SD Huesca'],['Eldense','CD Eldense'],['Racing','Racing Santander','Real Racing Club']]
}
fam={}
for ct,gs in families.items():
 for i,g in enumerate(gs):
  for cl in g:fam[(ct,n(cl))]=f'{ct}:{i}'
def f(ct,cl):return fam.get((ct,n(cl)),k(cl))
newphysical=aliases=0;byct=C.defaultdict(C.Counter);newexamples=[]
for r in e:
 p=players[r['id']]; seen=C.defaultdict(set)
 for m in r['clubMatches']:
  t=m['target'];w=m['witnesses'][0];ct=w['country'];seen[ct].update(f(ct,x) for x in p['clubs'])
  if t not in r['change']['clubs']:continue
  # The source team's explicit identity determines the physical club; hold physical counts if exact alias family is missing.
  ft=f(ct,w['sourceClub']);ta=f(ct,t)
  if ft in seen[ct] or ta in seen[ct]:aliases+=1;byct[ct]['answerNameVariants']+=1;m['linkClassification']='answerNameVariant'
  else:newphysical+=1;byct[ct]['newPhysicalCareerClubs']+=1;m['linkClassification']='newClubByExactAndExplicitAliasComparison';newexamples.append((p['name'],t,p['clubs']))
  seen[ct].update((ft,ta))
s.update(newPhysicalCareerClubs=newphysical,answerNameVariants=aliases,newAnswerLinks=sum(len(r['change']['clubs']) for r in e),byClubCountry={ct:dict(c) for ct,c in byct.items()},physicalCountNote='Conservative explicit country-specific alias family comparison; new answer names counted separately from physical clubs. No global alias changes.')
# Validate exact resolved frozen source rows and deduplicated ledger.
old=set()
for file in (root/'data/carrierecontrole').glob('achterstand-*-opgelost.json.gz'):
 if file.name=='achterstand-2027-01-02-eng-fr-es-opgelost.json.gz':continue
 for r in json.load(gzip.open(file,'rt')):old.add((r['file'],str(r['index']),r['rowHash'],r['land']))
assert len({(r['file'],str(r['index']),r['rowHash'],r['land']) for r in rs})==len(rs)
for r in rs:assert (r['file'],str(r['index']),r['rowHash'],r['land']) not in old
cor=root/'data/FootballMind_career_corrections.json';d=json.load(open(cor));lookup={r['id']:r for r in d['players'] if r.get('id')}
assert len(e)==len({r['id'] for r in e})
for r in e:
 id=r['id'];assert id in players and id not in d['identityOverrides']
 p=players[id];row=lookup.get(id)
 if row is None:row={'id':id,'name':p['name']};d['players'].append(row)
 for k0,vals in r['change'].items():
  if vals:row[k0]=list(dict.fromkeys(row.get(k0,[])+vals))
cor.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
prefix=root/'data/carrierecontrole/achterstand-2027-01-02-eng-fr-es'
def gz(name,data):
 with gzip.open(str(prefix)+name+'.json.gz','wt',encoding='utf-8') as fp:json.dump(data,fp,ensure_ascii=False,separators=(',',':'))
gz('-opgelost',rs);gz('-bewijzen',e);gz('-twijfelgevallen',json.load(open('round5/held.json')))
# Frozen sources, scope and exact resolved indices retained. Renew only with new source version or independent evidence.
gz('-hervattingspunten',{'eligibleIds':json.load(open('round5/eligible.json')),'checkedRowFiles':s['byFile'],'sourceVersions':s['coverage'],'resolvedLedger':prefix.name+'-opgelost.json.gz','sourceRules':'Exact original row digests already resolved in earlier ledgers excluded. Six 11footy league sources and all three Wyscout 2017/18 competition match sets screened using new Reep exact-ID and DOB crosswalk. Do not rerun this source/version batch unless new mapping/evidence; remaining rows stay in original files, distinct prior queues remain untouched.'})
P.Path('round5/applied-evidence.json').write_text(json.dumps(e,ensure_ascii=False));P.Path('round5/summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2));P.Path('round5/newphysical-examples.json').write_text(json.dumps(newexamples,ensure_ascii=False))
print('new answer links',s['newAnswerLinks'],'physical groups newly added',newphysical,'alias links',aliases,'firstteam',s['firstTeamLinks'],'players',s['uniqueImproved'])
