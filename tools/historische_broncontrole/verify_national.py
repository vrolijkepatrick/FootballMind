import json,csv,glob,re,unicodedata,collections as C
base=json.load(open('baseline-game.json'));P={p['id']:p for p in base['players']};rc=json.load(open('sources/reep-candidates.json'));panid=json.load(open('sources/wd-identity-overlap.json'));rows=json.load(open('sources/national-candidates.json'))
raw={k:v for f in glob.glob('sources/wd/batch-*.json')+glob.glob('sources/wd-extra/batch-*.json') for k,v in json.load(open(f))['entities'].items()}
teams={x['key_wikidata']:x for x in csv.DictReader(open('sources/reep/data/teams.csv')) if x['key_wikidata']}
def norm(s):return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFD',str(s or '').lower()) if not unicodedata.combining(c))).strip()
def key(s):
 k=norm(s);seen=set()
 while k in base['clueAliases'] and k not in seen:seen.add(k);k=norm(base['clueAliases'][k])
 return k
alias={'kingdom of the netherlands':'Netherlands','kingdom of denmark':'Denmark','czech republic':'Czechia','czechia':'Czech Republic','the gambia':'Gambia','gambia':'The Gambia','republic of ireland':'Ireland','ivory coast':"Cote d'Ivoire",'côte d’ivoire':"Cote d'Ivoire",'turkey':'Türkiye','cape verde':'Cape Verde'}
def nk(s):
 n=norm(s)
 if n in ('czechia','czech republic'):return key('Czech Republic')
 if n in ('gambia','the gambia'):return key('The Gambia')
 return key(alias.get(n,s))
clue_names={nk(c):c for p in P.values() for c in p['internationalTeams'] if nk(c) not in ('n/a','unknown','onbekend')}
# Club labels reviewed earlier in FootballMind, plus exact literal contemporary forms.
G={'feyenoord rotterdam':'Feyenoord','afc ajax':'Ajax','psv eindhoven':'PSV','nec nijmegen':'NEC','n.e.c.':'NEC','az alkmaar':'AZ','sbv vitesse':'Vitesse','excelsior rotterdam':'Excelsior','sc telstar':'Telstar','roda jc kerkrade':'Roda JC','fc twente enschede':'FC Twente','willem ii tilburg':'Willem II'}
def ck(s):return key(G.get(norm(s),s))
def val(s):return s.get('datavalue',{}).get('value',{})
def year(sn):
 try:return int(val(sn)['time'][1:5])
 except:return None
def reserves(n):return bool(re.search(r'\b(?:jong|reserves?|u\s*\d+|under\s*\d+|academy|jugend|youth|women|vrouwen|juvenil|ii|iii)\b|\s+[Bb]$',norm(n)))
dateby=C.defaultdict(list)
for f in glob.glob('FootballMind/data/nl-*/verified.csv'):
 for r in csv.DictReader(open(f)):
  if str(r['wedstrijden']).isdigit() and int(r['wedstrijden'])>0:dateby[r['game_id']].append(r)
changes=[];held=[]
for x in rows:
 p=P[x['id']];r=rc[x['id']][0];e=raw.get(x['qid'],{});claims=e.get('claims',{})
 # source citizenship agreement; country of birth is not nationality; actual national match must also agree.
 countries={nk(w['country']) for w in x['witnesses']};cit=nk(r['nationality'])
 if len(countries)!=1 or cit not in countries:
  held.append({'id':p['id'],'name':p['name'],'reason':'national match team and register nationality disagree or multiple national teams','registerCountry':r['nationality'],'actualTeams':sorted({w['country'] for w in x['witnesses']})});continue
 country=clue_names.get(cit)
 if not country:
  held.append({'id':p['id'],'name':p['name'],'reason':'country clue not uniquely mapped','country':r['nationality']});continue
 # Reep nationality is an auxiliary identity source, actual senior international play is separately witnessed.
 # Legacy records require independent prior club/season evidence: not a name-only association.
 matching=[];keys={ck(a) for a in p['clubs']};senior={ck(a) for a in p['firstTeamClubs']}
 for s in claims.get('P54',[]):
  if s['rank']=='deprecated':continue
  t=teams.get(val(s['mainsnak']).get('id'))
  if not t or reserves(t['name']):continue
  k=ck(t['name'])
  if k not in keys:continue
  a=s.get('qualifiers',{});lo=next((v for q in a.get('P580',[]) if (v:=year(q)) is not None),None);hi=next((v for q in a.get('P582',[]) if (v:=year(q)) is not None),None)
  apps=[]
  for sn in a.get('P1350',[]):
   try:apps.append(float(val(sn)['amount']))
   except:pass
  if not lo or not hi or lo>hi or not apps or max(apps)<=0 or not 14<=lo-int(x['birthDate'][:4])<=46:continue
  dates=[{'club':v['club'],'season':v['seizoen'],'matches':v['wedstrijden'],'source':v['bron']} for v in dateby[p['id']] if ck(v['club'])==k and lo-1<=int(v['seizoen'][:4])<=hi]
  matching.append({'club':t['name'],'canonical':k,'start':lo,'end':hi,'wdApps':max(apps),'statement':s['id'],'priorSeniorEvidence':k in senior,'independentArchiveEvidence':dates})
 pan=panid.get(p['id'])
 panmatching=[a for a in pan.get('hits',[]) if a['appearances'] and a['appearances']>0] if pan else []
 identity=x['stableTM'] or bool(panmatching) or any(m['independentArchiveEvidence'] for m in matching) or (len({m['canonical'] for m in matching})>=2 and any(m['priorSeniorEvidence'] for m in matching))
 if not identity:held.append({'id':p['id'],'name':p['name'],'reason':'no stable game ID or independently corroborating dated earlier club','matchedClubs':matching});continue
 evidence={'id':p['id'],'name':p['name'],'country':country,'registerCountry':r['nationality'],'identity':x,'clubIdentityEvidence':matching,'paniniIdentityEvidence':panmatching,'sources':['https://github.com/withqwerty/reep/tree/6cda9c0b89ecc1a314a032ab96749e9a039b9fcd','https://www.wikidata.org/wiki/'+x['qid'],'https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10']}
 changes.append(evidence)
print('national confirmed',len(changes),'Panini',sum(x['id'].startswith('FM-PANINI') for x in changes),'held',len(held))
print([(x['name'],x['country']) for x in changes])
json.dump(changes,open('sources/national-confirmed.json','w'),ensure_ascii=False);json.dump(held,open('sources/national-held.json','w'),ensure_ascii=False)
