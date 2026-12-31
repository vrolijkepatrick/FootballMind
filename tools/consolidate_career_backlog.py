#!/usr/bin/env python3
"""Consolidate two independent bulk rounds, keep exact source evidence and original queue row identities.
No global aliases changed. Explicit, country-specific equivalences for game answer labels.
Run from repository root with baseline, rounds, historical-identity crosswalk, and destination.
"""
import ast,json,gzip,collections as C,sys,re,unicodedata,hashlib
from pathlib import Path
base,r1,r2,hist,out=map(Path,sys.argv[1:6]);scopepath=Path(sys.argv[6]) if len(sys.argv)>6 else None;out.mkdir(parents=True,exist_ok=True)
def load(p):return json.load((gzip.open if str(p).endswith('.gz') else open)(p,'rt'))
def write(p,v,indent=None):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=indent,separators=None if indent else (',',':'))+'\n')
def gz(p,v):Path(p).write_bytes(gzip.compress((json.dumps(v,ensure_ascii=False,separators=(',',':'))+'\n').encode(),mtime=0))
def n(s):return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFD',str(s or '')) if not ('\u0300'<=c<='\u036f')).lower()).strip()
db=load(base);P={p['id']:p for p in db['players']};aliases=db['clueAliases']
def key(s):
 k=n(s);seen=set()
 while k in aliases and k not in seen:seen.add(k);k=n(aliases[k])
 return k
def affix(s):
 t=re.findall(r'[^\W_]+',n(s));aff={'fc','cf','sc','ac','afc','fk','sk','sv','tsv','vfb','vfl','spvgg','ks','rc','cd','ud','as','us','af','kv','ce','ue','ad','if','bk','ik','sad','s','a','d'}
 while len(t)>1 and t[0] in aff:t=t[1:]
 while len(t)>1 and t[-1] in aff:t=t[:-1]
 return ' '.join(t)
# Only unambiguous senior-club labels. Source club ID, country and match evidence are preserved; no global alias rewrite.
# Do not conflate historic predecessor/successor clubs or youth/reserve teams.
maps={
'Netherlands':{'Feyenoord Rotterdam':'Feyenoord','Vitesse Arnhem':'Vitesse','Roda JC Kerkrade':'Roda JC','De Graafschap Doetinchem':'De Graafschap','Heracles Almelo':'Heracles Almelo','N.E.C. Nijmegen':'NEC','NEC Nijmegen':'NEC','AZ Alkmaar':'AZ','PSV Eindhoven':'PSV','Ajax Amsterdam':'Ajax','FC Twente Enschede':'FC Twente','FC Groningen':'FC Groningen','NAC Breda':'NAC Breda','ADO Den Haag':'ADO Den Haag','Sparta Rotterdam':'Sparta Rotterdam','SC Heerenveen':'SC Heerenveen','Heerenveen':'SC Heerenveen','Fortuna Sittard':'Fortuna Sittard','RKC Waalwijk':'RKC Waalwijk','Willem II Tilburg':'Willem II','Go Ahead Eagles Deventer':'Go Ahead Eagles','FC Utrecht':'FC Utrecht'},
'Germany':{'Hamburg SV':'Hamburger SV','Hamburger SV':'Hamburger SV','Bayern Munich':'Bayern München','FC Bayern Munich':'Bayern München','FC Bayern München':'Bayern München','FC Cologne':'1. FC Köln','1. FC Cologne':'1. FC Köln','1.FC Köln':'1. FC Köln','1. FC Köln':'1. FC Köln','Mainz':'1. FSV Mainz 05','Mainz 05':'1. FSV Mainz 05','1.FSV Mainz 05':'1. FSV Mainz 05','Hertha Berlin':'Hertha BSC','Hertha BSC Berlin':'Hertha BSC','TSG 1899 Hoffenheim':'TSG Hoffenheim','1899 Hoffenheim':'TSG Hoffenheim','VfL Wolfsburg':'Wolfsburg','FC Schalke 04':'Schalke 04','1.FC Union Berlin':'1. FC Union Berlin','1.FC Nuremberg':'1. FC Nürnberg','1.FC Nürnberg':'1. FC Nürnberg','Nürnberg':'1. FC Nürnberg','SV Werder Bremen':'Werder Bremen','Bayer 04 Leverkusen':'Bayer Leverkusen','Borussia Mönchengladbach':'Borussia Mönchengladbach','Bor. Mönchengladbach':'Borussia Mönchengladbach','VfB Stuttgart':'VfB Stuttgart','1.FC Kaiserslautern':'1. FC Kaiserslautern','Kaiserslautern':'1. FC Kaiserslautern','TSV Eintracht Braunschweig':'Eintracht Braunschweig','Borussia Dortmund':'Borussia Dortmund'},
'Portugal':{'SL Benfica':'Benfica','Sporting CP':'Sporting Portugal','Sporting Clube de Portugal':'Sporting Portugal','SC Braga':'Braga','Sporting Braga':'Braga','Vitória Guimarães SC':'Vitória Guimarães','Vitória Guimarães':'Vitória Guimarães','Rio Ave FC':'Rio Ave','Boavista FC':'Boavista','FC Porto':'FC Porto','Marítimo':'CS Marítimo','FC Paços de Ferreira':'Paços de Ferreira','FC Famalicão':'Famalicão','GD Estoril Praia':'Estoril Praia','Moreirense FC':'Moreirense','Portimonense SC':'Portimonense','Gil Vicente FC':'Gil Vicente','Vitória Setúbal FC':'Vitória Setúbal'},
'Italy':{'ACF Fiorentina':'Fiorentina','AC Florenz':'Fiorentina','Udinese Calcio':'Udinese','Juventus FC':'Juventus','UC Sampdoria':'Sampdoria','Genoa CFC':'Genoa','SSC Napoli':'Napoli','Empoli FC':'Empoli','Cagliari Calcio':'Cagliari','Torino FC':'Torino','US Sassuolo':'Sassuolo','US Lecce':'Lecce','AC Milan':'AC Milan','Inter Milan':'Inter','AS Roma':'AS Roma','SS Lazio':'Lazio','FC Internazionale Milano':'Inter','Bologna FC 1909':'Bologna','Hellas Verona FC':'Hellas Verona'},
'Scotland':{'Celtic FC':'Celtic','Rangers FC':'Rangers','Dundee United FC':'Dundee United','St. Mirren FC':'St. Mirren','St. Johnstone FC':'St. Johnstone','Ross County FC':'Ross County','Heart of Midlothian FC':'Heart of Midlothian','Hibernian FC':'Hibernian','Aberdeen FC':'Aberdeen','Partick Thistle FC':'Partick Thistle','Hamilton Academical FC':'Hamilton Academical','Inverness Caledonian Thistle FC':'Inverness Caledonian Thistle','Motherwell FC':'Motherwell','Kilmarnock FC':'Kilmarnock','Dundee FC':'Dundee'},
'Belgium':{'Club Brugge KV':'Club Brugge','Club Brugge':'Club Brugge','RSC Anderlecht':'Anderlecht','Royal Antwerp FC':'Antwerp','KAA Gent':'KAA Gent','Royal Charleroi SC':'Charleroi','Sint-Truidense VV':'Sint-Truiden','KRC Genk':'Genk','Standard Liège':'Standard Luik','Standard Liege':'Standard Luik','Oud-Heverlee Leuven':'OH Leuven'},
'Switzerland':{'BSC Young Boys':'Young Boys','FC Basel 1893':'FC Basel','FC Zürich':'FC Zürich','FC Zurich':'FC Zürich'},
'Denmark':{'FC Copenhagen':'FC Kopenhagen','FC København':'FC Kopenhagen','FC Nordsjaelland':'FC Nordsjælland','Odense Boldklub':'Odense BK','Brøndby IF':'Brøndby IF'},
'Serbia':{'Red Star Belgrade':'Rode Ster Belgrado','FK Crvena Zvezda':'Rode Ster Belgrado','FK Partizan Belgrade':'Partizan Belgrado'},
'Czech Republic':{'Sparta Prague':'Sparta Praag','AC Sparta Praha':'Sparta Praag','Slavia Prague':'Slavia Praag'},
'Croatia':{'GNK Dinamo Zagreb':'Dinamo Zagreb'},
'Spain':{'Athletic Club':'Athletic Bilbao','Athletic Club Bilbao':'Athletic Bilbao','Deportivo La Coruna':'Deportivo La Coruña','Dep. La Coruña':'Deportivo La Coruña','Real Club Deportivo de La Coruña':'Deportivo La Coruña','Real Valladolid CF':'Real Valladolid','Real Zaragoza SAD':'Real Zaragoza','CF Elche':'Elche CF','Gimnàstic de Tarragona':'Gimnàstic','Gimnastic de Tarragona':'Gimnàstic','Levante UD':'Levante','Real Betis Balompié':'Real Betis','Racing de Santander':'Racing Santander','Racing Club de Santander':'Racing Santander','RC Celta de Vigo':'Celta Vigo','FC Sevilla':'Sevilla','Sevilla FC':'Sevilla','FC Barcelona':'Barcelona','Real Madrid CF':'Real Madrid'},
'France':{'FC Nantes':'Nantes','Stade Rennais FC':'Rennes','Stade Rennais':'Rennes','AJ Auxerre':'Auxerre','FC Girondins de Bordeaux':'Bordeaux','Girondins de Bordeaux':'Bordeaux','Olympique de Marseille':'Olympique Marseille','Olympique Lyonnais':'Olympique Lyon','RC Lens':'Lens','LOSC Lille':'Lille OSC','Toulouse FC':'Toulouse','FC Toulouse':'Toulouse','Stade Brestois 29':'Stade Brestois','AS Saint-Étienne':'Saint-Étienne'},
}
# Reuse the country-specific equivalences already reviewed in earlier official rounds.
for ct,f,var in [('France','tools/verify_france_careers.py','G'),('Spain','tools/verify_spain_careers.py','G'),('England','tools/finalize_england_careers.py','groups')]:
 tree=ast.parse(Path(f).read_text());g=next(ast.literal_eval(a.value) for a in tree.body if isinstance(a,ast.Assign) and any(isinstance(t,ast.Name) and t.id==var for t in a.targets))
 for preferred,variants in g.items():
  for v in [preferred,*variants]:maps.setdefault(ct,{})[v]=preferred
# Prefer the existing configured clue; otherwise use the most frequently stored
# existing game label among explicit same-club variants. Never invent a new label
# where the game already has a canonical answer, or map generic 'Nacional'.
frequency=C.Counter(key(c) for p in P.values() for c in p['clubs'])
display={key(c):c for p in P.values() for c in p['clubs']}
configured=load('data/FootballMind_club_competitions.json')['clubCompetitions']
configured_keys={key(c):c for c in configured}
for ct,vals in maps.items():
 families=C.defaultdict(set)
 for a,b in vals.items():families[b].update([a,b])
 for preferred,variants in families.items():
  conf=[v for v in variants if key(v) in configured_keys]
  active=sorted(conf or list(variants),key=lambda v:(-frequency[key(v)],v))
  chosen=active[0] if active else preferred
  chosen=configured_keys.get(key(chosen),display.get(key(chosen),chosen))
  for v in variants: vals[v]=chosen
M={ct:{n(k):v for k,v in vals.items()} for ct,vals in maps.items()}
# Hold explicitly complex successor identities, even where an actual match was identified.
# A later source-specific review can safely reinstate distinct exact club IDs.
held_labels={n(x) for x in ['B SAD','Belenenses SAD','Belenenses','SK Beveren','KSK Beveren','Waasland-Beveren','Palermo','Palermo FC','FCSB','Steaua Bucuresti','Steaua București']}
def held(club,proof):return n(club) in held_labels or n(proof.get('sourceClub')) in held_labels
def canonical(club,proof):
 ct=proof.get('country','');raw=proof.get('sourceClub',club)
 # Only the explicit source-country label equivalence; do not infer a generic alias.
 return M.get(ct,{}).get(n(raw),M.get(ct,{}).get(n(club),club))
def merge_unique(out,vals):
 for v in vals:
  if v not in out:out.append(v)
# Identity source URLs for older players from Wikidata Spain or the newly queried crosswalk.
historical={x['tmId']:x for x in load(hist)}
from_spain=C.defaultdict(set)
for x in load('data/carrierecontrole/spanje-wikidata-openstaand.json.gz'):
 if x.get('tm') and x.get('dob') and x.get('person'):from_spain[(x['tm'],x['dob'][:10])].add(x['person'])
def enrich(v):
 v=dict(v)
 if v.get('identity','').startswith('Wikidata'):
  tid=str(v.get('tmId',''))
  if tid in historical and historical[tid]['birthDate']==v.get('birthDate'):v['identitySource']=historical[tid]['source']
  elif len(from_spain[(tid,v.get('birthDate'))])==1:v['identitySource']=next(iter(from_spain[(tid,v['birthDate'])])).replace('http://www.wikidata.org/entity/','https://www.wikidata.org/wiki/')
 return v
s1=load(r1/'summary.json');s2=load(r2/'summary.json');new={x['id']:x for x in s1['newPlayerProfiles']+s2['newPlayerProfiles']}
# A separately regenerated exact-competition scope prevents 'Russian Premier League'
# or 'Austrian Bundesliga' from being misclassified. Only genuine target country
# candidate identities and actual target-country witnesses lead to changes.
scoped=load(scopepath/'scope.json') if scopepath else None
scoped_q=load(scopepath/'queue.json') if scopepath else []
def qkey(q):return (q['file'],str(q['index']),q['rowHash'],q['land'])
qkeys={qkey(q) for q in scoped_q}
countryland={'Netherlands':'Nederland','Germany':'Duitsland','England':'Engeland','Wales':'Engeland','France':'Frankrijk','Spain':'Spanje'}
def lands_for(pid,vals):
 if not scoped:return set()
 lands=set(scoped['pids'].get(pid,[]))
 for v in vals:
  if v.get('country') in countryland:lands.add(countryland[v['country']])
  if v.get('source') and v['source'].endswith('11footy-2026-11-10'):
   lands.update(scoped['sids'].get(str(v.get('sourcePlayerId')),[]));lands.update(scoped['tids'].get(str(v.get('tmId')),[]))
  else:lands.update(scoped['tids'].get(str(v.get('sourcePlayerId')),[]))
 return lands
changes=C.defaultdict(dict);held_proposals=[];mapped=C.Counter();excluded_scope=set();scope_by_id=C.defaultdict(set)
# Collect all candidate proofs once, so foreign club additions of a target player are retained.
for rd in [r1,r2]:
 for rr in load(rd/'evidence.json'):
  scope_by_id[rr['id']].update(lands_for(rr['id'],[v for e in rr['changes'] for v in e['evidence']]))
 for rr in load(rd/'resolutions.json'):
  if not scoped or qkey(rr) in qkeys:scope_by_id[rr['id']].add(rr['land'])

for rdir in [r1,r2]:
 for r in load(rdir/'evidence.json'):
  if scoped and not scope_by_id[r['id']]:excluded_scope.add(r['id']);continue
  for e in r['changes']:
   for raw in e['evidence']:
    v=enrich(raw)
    if held(e['club'],v):
     held_proposals.append({'id':r['id'],'name':r['name'],'club':e['club'],'evidence':v,'reason':'distinct historic/successor club identity requires additional review'})
     continue
    club=canonical(e['club'],v);k=key(club)
    if key(e['club'])!=k:mapped[(e['club'],club,v['country'])]+=1
    entry=changes[r['id']].setdefault(k,{'club':club,'evidence':[],'scopes':[],'sourceAnswerNames':[]})
    merge_unique(entry['sourceAnswerNames'],[e['club']]);merge_unique(entry['evidence'],[v]);merge_unique(entry['scopes'],sorted(scope_by_id[r['id']]) if scoped else e['scopes'])
# A prior source label could already be first-team-confirmed while the actual game
# clue label was missing. Feed verified queue proofs into the same canonicalization
# path so every resolved club claim has an accepted first-team game answer.
for rd in [r1,r2]:
 for rr in load(rd/'resolutions.json'):
  if scoped and qkey(rr) not in qkeys:continue
  for q in rr['proof']:
   if not q.get('club'):continue
   for raw in q['witnesses']:
    v=enrich(raw)
    if held(q['club'],v):continue
    club=canonical(q['club'],v);k=key(club)
    e=changes[rr['id']].setdefault(k,{'club':club,'evidence':[],'scopes':[],'sourceAnswerNames':[]})
    merge_unique(e['evidence'],[v]);merge_unique(e['scopes'],[rr['land']]);merge_unique(e['sourceAnswerNames'],[q['club']])
# Do not add a new player unless a targeted-league actual-match witness survives consolidation.
valid_new={pid for pid,es in changes.items() if pid in new and any(v['source'].endswith('11footy-2026-11-10') and v.get('competitionCode') in ('PL','ELC','LL','LL2','BL','BL2','L1','L2') for e in es.values() for v in e['evidence'])}
records=[];details=[];counts=C.Counter();associated=C.defaultdict(set);verified=set(s1['verifiedIds'])|set(s2['verifiedIds'])
for pid,es in sorted(changes.items()):
 if pid not in P and pid not in valid_new:continue
 p=P.get(pid,new.get(pid));old={key(c):c for c in p.get('clubs',[])};senior={key(c) for c in p.get('firstTeamClubs',[])}
 entries=[]
 for k,e in sorted(es.items()):
  if k in senior:continue
  # Count equivalent baseline answer forms conservatively, without changing their stored names.
  ct={v['country'] for v in e['evidence']}
  alt={key(M.get(x,{}).get(n(c),c)) for x in ct for c in p.get('clubs',[])}
  aff={affix(c) for c in p.get('clubs',[])}
  nc=k not in old
  kind='newPlayerClub' if pid not in P else 'seniorOnly' if not nc else 'answerNameRepair' if k in alt or affix(e['club']) in aff else 'newCareerClub'
  e.update(kind=kind,newClub=nc)
  entries.append(e);counts[kind]+=1
  for l in e['scopes']:associated[l].add(pid)
 if entries:
  rec={'id':pid,'name':p['name'],'clubs':[e['club'] for e in entries if e['newClub']],'firstTeamClubs':[e['club'] for e in entries],'sources':sorted({v['source'] for e in entries for v in e['evidence']}|{v['identitySource'] for e in entries for v in e['evidence'] if v.get('identitySource')})}
  if pid not in P:rec.update(identityKey='dob:'+p['dob'],verifiedSeparateIdentity=True)
  records.append(rec);details.append({'id':pid,'name':p['name'],'changes':entries})
# Source rows are resolved exactly once per file/hash/index/country. Remove any resolution that depended solely on a held club.
R={};rejected_resolution=0
for rd in [r1,r2]:
 for rr in load(rd/'resolutions.json'):
  if scoped and qkey(rr) not in qkeys:continue
  pid=rr['id']
  if pid not in P and pid not in valid_new:continue
  good=[]
  for proof in rr['proof']:
   witnesses=[enrich(v) for v in proof['witnesses'] if not held(proof.get('club',''),v)]
   if not witnesses:break
   good.append({**proof,'witnesses':witnesses})
  if len(good)!=len(rr['proof']):rejected_resolution+=1;continue
  row={**rr,'proof':good};k=(row['file'],str(row['index']),row['rowHash'],row['land'])
  if k not in R:R[k]=row
  else:
   # Same original row proved independently; combine (not double counted).
   if R[k]['id']!=row['id']:R.pop(k,None);rejected_resolution+=1;continue
   for a,b in zip(R[k]['proof'],row['proof']):merge_unique(a['witnesses'],b['witnesses'])
# Resolve the newly included correctly classified English lower-league rows from
# the already available positive witnesses, without another expensive bulk scan.
# Unproven rows remain pending; name alone is never sufficient.
extra_reused=0
record_by_id={r['id']:r for r in records}
if scoped:
 import re
 def pn(s):return re.sub(r'[^\w]+',' ',n(s)).strip()
 byname=C.defaultdict(set)
 for pid in changes:
  if pid in P or pid in valid_new:
   pp=P.get(pid,new.get(pid))
   for name in [pp['name'],*pp.get('aliases',[])]:byname[pn(name)].add(pid)
 # Existing resolved ledger evidence includes already-confirmed clubs.
 witnessed=C.defaultdict(list)
 for pid,es in changes.items():
  for e in es.values():witnessed[pid].extend((e['club'],v) for v in e['evidence'])
 for rr in R.values():
  for q in rr['proof']:
   for v in q['witnesses']:
    witnessed[rr['id']].append((q.get('club') or v['sourceClub'],v))
 for q in scoped_q:
  if q['file']!='bulk4-openstaand.json' or qkey(q) in R or not q.get('club') or not q.get('name'):continue
  # The source snapshot represents 2024/25 for European leagues.
  cand=byname.get(pn(q['name']),set())
  if q.get('pids'):cand=cand&set(q['pids'])
  success={}
  for pid in cand:
   for cc,v in witnessed[pid]:
    if countryland.get(v.get('country'))!=q['land'] or not str(v.get('season','')).startswith('2024') or held(cc,v):continue
    ct=v.get('country');sm=M.get(ct,{})
    left={key(q['club']),key(sm.get(n(q['club']),q['club']))};right={key(cc),key(v['sourceClub']),key(sm.get(n(v['sourceClub']),v['sourceClub']))}
    if not left&right:continue
    # Candidate must already have an actual matching first-team game link after consolidation.
    record=record_by_id.get(pid)
    actual={key(x) for x in P.get(pid,{}).get('firstTeamClubs',[])}|{key(x) for x in (record or {}).get('firstTeamClubs',[])}
    if not actual&right:continue
    success.setdefault(pid,[]).append(v)
  if len(success)==1:
   pid,proof=next(iter(success.items()));R[qkey(q)]={**{k:q[k] for k in ('file','index','rowHash','land')},'id':pid,'kind':'clubConfirmed','proof':[{'club':q['club'],'witnesses':proof[:2]}]};extra_reused+=1
rows=list(R.values());byfile=C.Counter((r['land'],r['file']) for r in rows);byland=C.Counter(r['land'] for r in rows);byland_ids=C.defaultdict(set)
for r in rows:byland_ids[r['land']].add(r['id'])
beforefiles={(x['land'],x['file']):x['before'] for x in (scoped['counts'] if scoped else s1['byFile'])}
results=[{'land':l,'file':f,'before':v,'resolved':byfile[(l,f)],'remaining':v-byfile[(l,f)]} for (l,f),v in sorted(beforefiles.items())]
resolved_set={r['id'] for r in rows}
if scoped:verified={pid for pid in verified if pid in scoped['pids'] or scope_by_id.get(pid) or pid in resolved_set}
s={'before':len(P),'expectedAfter':len(P)+len(valid_new),'queueSourceRecordCountryAssignments':sum(beforefiles.values()),'resolvedSourceRecordCountryAssignments':len(rows),'uniqueResolvedSourceRows':len({(r['file'],str(r['index']),r['rowHash']) for r in rows}),'uniqueResolvedFMPlayers':len({r['id'] for r in rows}),'identityOnlyResolvedRows':sum(r['kind']=='identityConfirmedOnly' for r in rows),'clubConfirmedRows':sum(r['kind']=='clubConfirmed' for r in rows),'verifiedUniqueFMPlayers':len(verified& (P.keys()|valid_new)),'verifiedExistingFMPlayers':len(verified&P.keys()),'changedExistingPlayers':sum(r['id'] in P for r in records),'newPlayers':sum(r['id'] not in P for r in records),'newPlayerProfiles':[new[r['id']] for r in records if r['id'] not in P],'newAnswerLinks':counts['newCareerClub']+counts['answerNameRepair']+counts['newPlayerClub'],'trulyNewCareerClubLinksExistingPlayers':counts['newCareerClub'],'answerNameRepairs':counts['answerNameRepair'],'newPlayerClubLinks':counts['newPlayerClub'],'seniorOnly':counts['seniorOnly'],'firstTeamFlags':sum(counts.values()),'round1Positive11footySeasonWitnesses':s1['verified11footySeasonWitnesses'],'round2Positive11footySeasonWitnesses':s2['verified11footySeasonWitnesses'],'TMPositiveSameSideAppearanceRows':s1['verifiedTMPositiveSameSideAppearanceRows'],'TMSeasonWitnesses':s1['verifiedTMSeasonWitnesses'],'historicCrosswalkIdentities':len(historical),'historicRoundVerifiedUniquePlayers':s2['verifiedUniqueFMPlayers'],'heldSuccessorEvidenceRows':len(held_proposals),'heldResolutionAssignments':rejected_resolution,'excludedNonTargetOnlyCandidateIDs':len(excluded_scope),'extraCorrectlyScopedRowsResolvedByReusingEvidence':extra_reused,'resolvedCountryAssociations':{l:{'before':sum(x['before'] for x in results if x['land']==l),'resolved':byland[l],'remaining':sum(x['before'] for x in results if x['land']==l)-byland[l],'uniqueResolvedPlayers':len(byland_ids[l]),'associatedChangedPlayers':len(associated[l])} for l in s1['byLand']},'byFile':results,'removedPlayers':0,'removedLinks':0,'fullyCheckedCareers':0,'fullyCheckedCompetitions':0,'verifiedIds':sorted(verified&(P.keys()|valid_new)),'changedIds':sorted(r['id'] for r in records),'note':'Queue rows overlap within/across sources and countries; per-file counts are source rows, not unique players. Identity-only rows do not prove a specific club. Historic and successor cases held. Actual match and season units overlap; not unique match total. Previously verified career facts are not overwritten.'}
assert s['expectedAfter']==s['before']+s['newPlayers']
write(out/'records.json',records);write(out/'evidence.json',details);write(out/'summary.json',s);write(out/'resolutions.json',rows)
write(out/'held-successors.json',held_proposals);write(out/'alias-mapping.json',{'countrySpecificAliases':maps,'mappedEvidenceRows':[{'from':a,'to':b,'country':c,'evidenceRows':v} for (a,b,c),v in sorted(mapped.items())],'note':'Explicit country-specific labels for additions only; no global alias modifications or historical successor merging.'},2)
print({k:v for k,v in s.items() if not isinstance(v,(list,dict))})
print(s['resolvedCountryAssociations'])
print([x for x in results if x['file'] in ['engeland-openstaand.json.gz','engeland-duitsland-hercontrole.json','frankrijk-openstaand.json.gz','spanje-openstaand.json.gz']])
