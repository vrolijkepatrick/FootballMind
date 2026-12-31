#!/usr/bin/env python3
"""Second independent comparison: all Spain club match rows (including Copa del Rey and Supercopa), 
plus complete available worldwide match data for already identified Spanish league/cup players.
Uses existing stable TM IDs, exact normalized name and independent existing-career overlap; positive played minutes
and actual same-side lineups. No new players from one source alone. Separately verified historical cases optional."""
import collections as C,csv,gzip,io,json,re,sys,unicodedata,zipfile,ast,difflib
from pathlib import Path
base,first,tmzip,manualpath,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
def n(s): return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFD',str(s or '').lower()) if unicodedata.category(c)!='Mn')).strip()
def pn(s):return n(re.sub(r'\s*\(\d+\)$','',str(s or ''))).replace('’',"'")
def cmp(s):return ''.join(c for c in pn(s) if c.isalnum())
def toks(s):return tuple(re.findall(r'[^\W_]+',pn(s),re.UNICODE))
def write(file,o):(out/file).write_text(json.dumps(o,ensure_ascii=False,separators=(',',':'))+'\n')
def reserve(s): return bool(re.search(r'\b(?:u\s*\d{1,2}|under\s*\d{1,2}|reserves?|academy|jugend|primavera|ii|iii|jong)\b|\s+B$|castilla|fortuna|barça atl[eèé]tic|sevilla atl[eèé]tico|next gen|juvenil|cantera',s,re.I))
def ageok(d,date):
 try:return 14<=int(date[:4])-int(d[:4])<=46
 except:return False
db=json.load(open(base));players={p['id']:p for p in db['players']};aliases=db['clueAliases']; allclubs={n(c):c for p in players.values() for c in p['clubs']}
def key(s):
 k=n(s); seen=set()
 while k in aliases and k not in seen:seen.add(k);k=n(aliases[k])
 return k
a=ast.parse(Path(__file__).with_name('verify_spain_careers.py').read_text()); G=next(ast.literal_eval(x.value) for x in a.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='G' for t in x.targets)); GK={n(v):k for k,vs in G.items() for v in [k,*vs]}
foreign={'newcastle united':'Newcastle United','manchester united':'Manchester United','manchester city':'Manchester City','hull city':'Hull City','fc porto':'FC Porto','sl benfica':'Benfica','sporting cp':'Sporting Portugal','inter milan':'Inter','ac milan':'AC Milan','ac florenz':'Fiorentina','fc bayern munich':'Bayern München','fc bayern munchen':'Bayern München','as roma':'AS Roma','juventus fc':'Juventus','ss lazio':'Lazio','club brugge kv':'Club Brugge','west bromwich albion':'West Bromwich Albion','tottenham hotspur':'Tottenham Hotspur','bsc young boys':'BSC Young Boys','fc girondins bordeaux':'Bordeaux','olympique lyonnais':'Olympique Lyon','olympique de marseille':'Olympique Marseille','fc nantes':'Nantes','stade rennais fc':'Rennes','losc lille':'Lille OSC','rc lens':'Lens','as saint-etienne':'Saint-Étienne','fc toulouse':'Toulouse','ac sparta praha':'Sparta Praag','fc twente enschede':'FC Twente','fc schalke 04':'Schalke 04'}
foreign.update({'acf fiorentina': 'Fiorentina', 'udinese calcio': 'Udinese', 'genoa cfc': 'Genoa', 'vitoria guimaraes sc': 'Vit. Guimarães', 'vitoria guimaraes': 'Vit. Guimarães', 'lille': 'Lille OSC', 'ssc napoli': 'Napoli', 'uc sampdoria': 'Sampdoria', 'us sassuolo': 'Sassuolo', 'cagliari calcio': 'Cagliari', 'estac troyes': 'Troyes', 'tsg 1899 hoffenheim': 'TSG Hoffenheim', 'sunderland afc': 'Sunderland', 'gd estoril praia': 'Estoril', 'gd chaves': 'Chaves', 'pas lamia 1964': 'PAS Lamia', 'montpellier hsc': 'Montpellier', 'stade brestois 29': 'Stade Brestois', 'feyenoord rotterdam': 'Feyenoord', 'fc pacos de ferreira': 'Paços Ferreira', 'fc sochaux-montbeliard': 'FC Sochaux', 'delfino pescara 1936': 'Pescara', 'us salernitana 1919': 'Salernitana', 'gnk dinamo zagreb': 'Dinamo Zagreb', 'fk partizan belgrade': 'Partizan', 'vitesse arnhem': 'Vitesse', 'us lecce': 'Lecce', 'palermo fc': 'Palermo', 'frosinone calcio': 'Frosinone', 'sint-truidense vv': 'Sint-Truiden', 'union saint-gilloise': 'Union SG', 'oud-heverlee leuven': 'OH Leuven', 'ao xanthi': 'Xanthi', 'fc bayern munchen': 'Bayern München'})
def equiv(s):return key(GK.get(n(s),foreign.get(n(s),s)))
def affix(s):
 t=equiv(s).split()
 # Treat legal suffix variant as answer name repair only. No global aliases.
 while len(t)>1 and t[0] in ('fc','cf','cd','sc','sd','ud','rc','rcd','ac','as','sv','fk','sk','af','kv','ks','ce','ue','ad','tsv','vfb','vfl','if','bk','ik'):t=t[1:]
 while len(t)>1 and t[-1] in ('fc','cf','cd','sc','sd','ud','rc','rcd','ac','as','sv','fk','sk','af','kv','ks','ce','ue','ad','if','bk','ik','sad','s.a.d.'):t=t[:-1]
 return ' '.join(t)
known={pid:{key(c) for c in p['clubs']} for pid,p in players.items()};known_equiv={pid:{equiv(c) for c in p['clubs']} for pid,p in players.items()};known_affix={pid:{affix(c) for c in p['clubs']} for pid,p in players.items()};senior={pid:{key(c) for c in p['firstTeamClubs']} for pid,p in players.items()}
def names(p):return {pn(p['name']),*(pn(x) for x in p.get('aliases',[]))}
z=zipfile.ZipFile(tmzip)
def rows(f):return csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=z.open(f+'.csv.gz')),encoding='utf-8'))
tm={r['player_id']:r for r in rows('players')}; source_map=C.defaultdict(set); exact=C.defaultdict(set); compact=C.defaultdict(set); last=C.defaultdict(set); dob_to_fm=C.defaultdict(set)
for pid,p in players.items():
 for s in p['sourceIds']:
  if re.fullmatch(r'TM\d+',s):
   tid=s[2:];source_map[tid].add(pid);b=tm.get(tid,{}).get('date_of_birth','')[:10]
   if b:dob_to_fm[b].add(pid)
 for name in names(p):
  exact[name].add(pid);compact[cmp(name)].add(pid)
  if toks(name):last[toks(name)[-1]].add(pid)
S=json.load(open(first/'summary.json'));raw=json.load(open(first/'evidence.json')); review=json.load(open(first/'review.json')); profiles=S['newPlayerProfiles']
consolidated={}; held_new=[]; C11='https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10'; CTM='https://github.com/dcaribou/transfermarkt-datasets'
for row in raw:
 pid=row['id'];p=players.get(pid)
 if not p:
  prof=profiles[pid];name=prof['name'];birth=prof['dob'];tokens=toks(name);candidate=set(compact[cmp(name)])|set(dob_to_fm[birth]);candidate|=last[tokens[-1]] if tokens else set();clubs={equiv(x['club']) for x in row['changes']}; suspects=[]
  for cid in candidate:
   cp=players[cid];possible=False
   existing_dobs={tm.get(s[2:],{}).get('date_of_birth','')[:10] for s in cp['sourceIds'] if re.fullmatch(r'TM\d+',s)}-{''}
   if existing_dobs and birth not in existing_dobs:continue
   for cn in names(cp):
    ct=toks(cn);ratio=difflib.SequenceMatcher(None,cmp(name),cmp(cn)).ratio();overlap=bool(clubs&known_equiv[cid])
    if cmp(name)==cmp(cn) or (ratio>=.92 and (overlap or birth in existing_dobs)) or (len(tokens)>1 and len(ct)>1 and (set(tokens)<=set(ct) or set(ct)<=set(tokens)) and (overlap or birth in existing_dobs)) or (birth in existing_dobs and len(set(tokens)&set(ct))>=1 and ratio>=.68 and overlap):possible=True;break
   if possible:suspects.append({'id':cid,'name':cp['name']})
  if suspects:
   held_new.append({'id':pid,'name':name,'birthDate':birth,'possibleExisting':suspects,'reason':'secondary near-name/club/DOB duplicate screen'});continue
 consolidated[pid]={'id':pid,'name':row['name'],'clubs':{key(e['club']):e for e in row['changes'] if not reserve(e['club'])}}
print('New identities held after secondary scan',len(held_new),'accepted preliminary',sum(pid not in players for pid in consolidated),flush=True)
def add(pid,name,club,proof,scope):
 k=key(club);p=players.get(pid)
 if k in senior.get(pid,set()) or reserve(club):return
 prior=known.get(pid,set());eq=known_equiv.get(pid,set());kind='newPlayerClub' if not p else 'seniorOnly' if k in prior else 'answerNameRepair' if equiv(club) in eq or affix(club) in known_affix.get(pid,set()) else 'newCareerClub'
 obj=consolidated.setdefault(pid,{'id':pid,'name':name,'clubs':{}}); e=obj['clubs'].setdefault(k,{'club':club,'kind':kind,'newClub':k not in prior,'evidence':[],'scopes':[]})
 if scope not in e['scopes']:e['scopes'].append(scope)
 if len(e['evidence'])<7 and proof not in e['evidence']:e['evidence'].append(proof)
# Match-level club ID/name corroboration in games and player-specific transfer records.
trans=C.defaultdict(lambda:C.defaultdict(set))
for r in rows('transfers'):
 for side in ['from','to']:
  if r[side+'_club_id'] and r[side+'_club_name']:trans[r['player_id']][r[side+'_club_id']].add(r[side+'_club_name'])
competitions={r['competition_id']:r for r in rows('competitions')};clubs_tm={t['club_id']:t for t in rows('clubs')}
games={};clubnames=C.defaultdict(set);spanish_game_ids=set();spain_idnames=C.defaultdict(set);spanish_comps={'ES1','CDR','SUC'}
for g in rows('games'):
 co=competitions.get(g['competition_id'],{})
 if co.get('type') not in ('domestic_league','domestic_cup','international_cup','other') or not g['home_club_goals'].isdigit() or not g['away_club_goals'].isdigit():continue
 games[g['game_id']]=g
 if g['competition_id'] in spanish_comps:spanish_game_ids.add(g['game_id'])
 for side in ['home','away']:
  name=g[side+'_club_name'];cid=g[side+'_club_id']
  if name:clubnames[n(name)].add(cid)
  if g['competition_id'] in spanish_comps and name:spain_idnames[cid].add(name)
# Eligibility from either independently matched 11footy player or existing FM TM ID and independent pre-existing club overlap.
existing_eligible={}
for tid,ids in source_map.items():
 if len(ids)!=1 or tid not in tm:continue
 pid=next(iter(ids));p=players[pid];prof=tm[tid];pnms={cmp(prof['name']),cmp(prof['first_name']+' '+prof['last_name'])}
 if not (pnms & {cmp(x) for x in names(p)}) or not prof['date_of_birth']:continue
 if pid in S['verifiedIds'] or any(equiv(v) in known_equiv[pid] for vs in trans[tid].values() for v in vs):existing_eligible[tid]=pid
identified={tid:pid for tid,pid in existing_eligible.items() if pid in S['verifiedIds']}
identified.update({pid[2:]:pid for pid in consolidated if pid not in players and re.fullmatch(r'TM\d+',pid)})
# First collect Spanish match identity coverage, then use those validated Spanish candidates for worldwide scan.
source_ids=C.defaultdict(set);span_candidate_ids=set();cs=C.Counter();percomp=C.defaultdict(C.Counter);cup_held=C.Counter()
for r in rows('appearances'):
 g=games.get(r['game_id'])
 if not g or g['game_id'] not in spanish_game_ids:continue
 co=g['competition_id'];source_ids[co].add(r['player_id']);percomp[co]['allSourceRows']+=1
 if not r['minutes_played'].isdigit() or int(r['minutes_played'])<=0:continue
 percomp[co]['positiveSourceRows']+=1;tid=r['player_id'];pid=existing_eligible.get(tid) or identified.get(tid)
 if not pid:cup_held[co]+=1;continue
 if not ageok(tm[tid]['date_of_birth'],g['date']) or r['player_club_id'] not in (g['home_club_id'],g['away_club_id']):continue
 if cmp(r['player_name']) not in {cmp(tm[tid]['name']),cmp(tm[tid]['first_name']+' '+tm[tid]['last_name'])}:continue
 span_candidate_ids.add(tid)
eligible=identified|{tid:existing_eligible[tid] for tid in span_candidate_ids if tid in existing_eligible}
print('Spanish appearance identities',len(set().union(*source_ids.values())),'stable FM / name / DOB / overlap identified',len(span_candidate_ids),'worldwide candidates',len(eligible),flush=True)
cand={};held_groups={};verified=set();verified_spain=set();verified_pairs=set();spain_verified_clubs=set()
def hold(reason,pid,tid,cid,club,g):
 cs[reason]+=1
 k=(pid,cid,reason)
 e=held_groups.setdefault(k,{'id':pid,'sourcePlayerId':tid,'clubId':cid,'club':club,'reason':reason,'exampleGameId':g['game_id'],'exampleDate':g['date'],'rows':0});e['rows']+=1
for r in rows('appearances'):
 tid=r['player_id'];pid=eligible.get(tid);g=games.get(r['game_id'])
 if not pid or not g:continue
 cs['sourceRows']+=1
 if not r['minutes_played'].isdigit() or int(r['minutes_played'])<=0:continue
 cs['positiveRows']+=1
 prof=tm[tid];p=players.get(pid);cid=r['player_club_id'];sp=g['competition_id'] in spanish_comps;co=competitions[g['competition_id']]
 if cid==g['home_club_id']:club=g['home_club_name']
 elif cid==g['away_club_id']:club=g['away_club_name']
 else:
  hold('invalidMatchSide',pid,tid,cid,'',g);continue
 if not ageok(prof['date_of_birth'],g['date']) or cmp(r['player_name']) not in {cmp(prof['name']),cmp(prof['first_name']+' '+prof['last_name'])}:
  hold('nameOrAgeConflict',pid,tid,cid,club,g);continue
 if not club or reserve(club) or len(clubnames[n(club)])!=1:
  hold('heldClubIdentity',pid,tid,cid,club,g);continue
 # Deliberately hold ambiguous succession/name collisions rather than conflate clubs.
 if re.search(r'\b(?:molenbeek|belenenses|thonon|evian|évian|lorca|salamanca|extremadura|lleida|logroñes|logrones|ourense|reus|badalona|xerez|ceuta)\b',club,re.I):
  # Keep unequivocal match names in Spanish competition only, require actual dated source ID and exact name; no generic canonical shortcuts.
  if not sp or not re.fullmatch(r'(?:AD Ceuta FC|Xerez CD|Xerez Deportivo FC|CF Reus Deportiu|Reus FC Reddis|CD Extremadura 1924|Extremadura UD|UD Logroñés|SD Logroñés|Salamanca CF UDS|Unionistas CF|CD Ourense|Ourense CF|UD Ourense|UE Lleida \(- 2011\)|Club Lleida Esportiu|CF Lorca Deportiva|Lorca FC|CF Badalona|CF Badalona Futur)',club,re.I):
   hold('ambiguousSuccessorClub',pid,tid,cid,club,g);continue
 if sp:
  if len(spain_idnames[cid])!=1:hold('heldClubIdentity',pid,tid,cid,club,g);continue
  # The match table uses stable ID + exact name. For a lower-tier team absent from clubs.csv, require same player transfer ID/name as corroboration.
  if cid not in clubs_tm and not any(equiv(v)==equiv(club) for v in trans[tid].get(cid,set())):
   hold('lowerTierClubNoTransferCorroboration',pid,tid,cid,club,g);continue
  target=GK.get(n(club),club)
 else:
  if cid not in clubs_tm:hold('heldForeignClubIdentity',pid,tid,cid,club,g);continue
  target=foreign.get(n(club),club)
  if n(club) in GK and clubs_tm[cid].get('domestic_competition_id')=='ES1':target=GK[n(club)]
  if key(target) not in allclubs and key(target) not in known.get(pid,set()) and not any(equiv(v)==equiv(club) for v in trans[tid].get(cid,set())):
   hold('heldForeignClubIdentity',pid,tid,cid,club,g);continue
 k=key(target)
 # Existing confirmed entries need not be reprocessed: preserve exact earlier work.
 if pid in players and (k in senior[pid] or k in consolidated.get(pid,{}).get('clubs',{})) and not sp:
  cs['alreadyProven']+=1;continue
 if not sp:
  target=next((x for x in players.get(pid,{}).get('clubs',[]) if key(x)==k),allclubs.get(k,target))
 cand[(g['game_id'],tid,cid)]=(pid,target,club,r,g,co)
print('TM candidate rows',len(cand),'held groups',len(held_groups),flush=True)
lineup=set();wrong=set();games_people={(k[0],k[1]) for k in cand}
for r in rows('game_lineups'):
 k=(r['game_id'],r['player_id'],r['club_id'])
 if k in cand:lineup.add(k)
 elif (k[0],k[1]) in games_people:wrong.add((k[0],k[1]))
for k,(pid,target,club,r,g,co) in cand.items():
 tid=k[1];cid=k[2];sp=g['competition_id'] in spanish_comps
 if k not in lineup or (k[0],k[1]) in wrong:hold('lineupMissingOrConflict',pid,tid,cid,club,g);continue
 cs['verifiedIndividualAppearanceRows']+=1;verified.add(pid);verified_pairs.add((pid,key(target)));percomp[g['competition_id']]['verifiedIndividualAppearanceRows']+=1
 if sp:
  verified_spain.add(pid);spain_verified_clubs.add(cid);percomp[g['competition_id']]['verifiedSpanishRows']+=1
 proof={'source':CTM,'competition':co['name'],'season':g['season'],'gameURL':g['url'],'gameId':k[0],'sourcePlayerId':tid,'sourceClubId':cid,'sourceClub':club,'date':g['date'],'minutes':int(r['minutes_played']),'lineupClubConfirmed':True}
 add(pid,players[pid]['name'] if pid in players else profiles[pid]['name'],target,proof,'TM Spanish cup / world senior match')
print('TM positive lineup records',cs['verifiedIndividualAppearanceRows'],'distinct player clubs',len(verified_pairs),'Spanish identities',len(verified_spain),flush=True)
# historical independent manual witnesses; new records require verified independent DOB and no existing equivalent or possible same name.
M=json.load(open(manualpath));manual=M['cases'];historical=M.get('newProfiles',{});valid_manual=set()
for m in manual:
 pid=m['id'];p=players.get(pid)
 if p:
  assert pn(m['name']) in names(p),(pid,m['name'])
 else:
  assert pid in historical
  pr=historical[pid];assert not compact[cmp(pr['name'])]
  for alias in pr.get('aliases',[]):
   if len(alias.split())>1: assert not compact[cmp(alias)],(pid,alias)
 proof={**m,'source':m['sources'][-1],'identitySource':m['sources'][0],'proofType':'actual senior appearance from official club/federation or independent season record'}
 valid_manual.add(pid);add(pid,m['name'],m['club'],proof,'individual historic or lower tier')
# Review any historically ambiguous foreign labels that came from the initial 11footy pass.
hist_hold=[]
for pid,obj in list(consolidated.items()):
 for k,e in list(obj['clubs'].items()):
  if reserve(e['club']) or re.search(r'\b(?:molenbeek|belenenses|thonon|evian|évian)\b',e['club'],re.I):
   hist_hold.append({'id':pid,'name':obj['name'],'change':e,'reason':'ambiguous foreign successor name or reserve; held'});del obj['clubs'][k]
 if not obj['clubs']:del consolidated[pid]
# New records must still include an actual Spanish league witness after all exclusions.
for pid,obj in list(consolidated.items()):
 if pid not in players and pid not in historical and not any(any(ev.get('competition') in ('La Liga','Segunda División') for ev in e['evidence']) for e in obj['clubs'].values()):
  held_new.append({'id':pid,'name':obj['name'],'reason':'no surviving Spanish league witness'});del consolidated[pid]
# Report counts after known equivalents; no global alias or competition mapping mutation.
records=[];details=[];counts=C.Counter();verified_ids=(set(S['verifiedIds'])&players.keys())|verified|valid_manual
for pid,obj in sorted(consolidated.items()):
 entries=list(obj['clubs'].values())
 for e in entries:
  if pid in players:
   k=key(e['club']);e['newClub']=k not in known[pid];e['kind']='seniorOnly' if not e['newClub'] else 'answerNameRepair' if equiv(e['club']) in known_equiv[pid] or affix(e['club']) in known_affix[pid] else 'newCareerClub'
 counts.update(e['kind'] for e in entries)
 sources=sorted({v['source'] for e in entries for v in e['evidence']}|{CTM} if pid in profiles or any(v['source'] in (CTM,C11) for e in entries for v in e['evidence']) else {v['source'] for e in entries for v in e['evidence']})
 rec={'id':pid,'name':obj['name'],'clubs':[e['club'] for e in entries if e['newClub']],'firstTeamClubs':[e['club'] for e in entries],'sources':sources}
 if pid not in players:
  profile=profiles.get(pid,historical.get(pid));rec['identityKey']='dob:'+profile['dob'];rec['verifiedSeparateIdentity']=True
  if profile.get('aliases'):rec['aliases']=profile['aliases']
  if pid in historical:rec['internationalTeams']=['Spain'];rec['legend']=True
  verified_ids.add(pid)
 records.append(rec);details.append({'id':pid,'name':obj['name'],'changes':entries})
verified_ids=(verified_ids&players.keys())|{r['id'] for r in records if r['id'] not in players}
s={'before':len(players),'expectedAfter':len(players)+sum(r['id'] not in players for r in records),'changedExistingPlayers':sum(r['id'] in players for r in records),'newPlayers':sum(r['id'] not in players for r in records),'newPlayerProfiles':[{'id':r['id'],**profiles.get(r['id'],historical.get(r['id'],{}))} for r in records if r['id'] not in players],'records':len(records),'newAnswerLinks':sum(r['kind']!='seniorOnly' for x in details for r in x['changes']),'trulyNewCareerClubLinksExistingPlayers':counts['newCareerClub'],'answerNameRepairs':counts['answerNameRepair'],'newPlayerClubLinks':counts['newPlayerClub'],'seniorOnly':counts['seniorOnly'],'firstTeamFlags':sum(counts.values()),'uniqueVerifiedFMPlayers':len(verified_ids),'uniqueVerifiedExistingFMPlayers':len(verified_ids&players.keys()),'reviewEntries':len(review),'newIdentityHeld':len(held_new),'manualPositiveCases':len(manual),'manualUniquePlayers':len(valid_manual),'tmAdditional':{**dict(cs),'verifiedUniqueFMPlayers':len(verified),'verifiedUniquePlayerClubPairs':len(verified_pairs),'spainVerifiedUniqueFMPlayers':len(verified_spain),'spainVerifiedUniqueClubIds':len(spain_verified_clubs),'spainSourceUniquePlayerIds':len(set().union(*source_ids.values())),'spainSourceUniqueByCompetition':{k:len(v) for k,v in source_ids.items()},'spainUnmatchedPositiveRows':dict(cup_held),'heldUniquePlayerClubReasonGroups':len(held_groups),'byCompetition':{k:{**dict(v),'name':competitions.get(k,{}).get('name',''),'seasons':sorted({g['season'] for g in games.values() if g['competition_id']==k})} for k,v in percomp.items()}},'firstPass':{k:v for k,v in S.items() if k not in ('verifiedIds','changedIds','newPlayerProfiles')},'verifiedIds':sorted(verified_ids),'changedIds':sorted(consolidated),'removedPlayers':0,'fullyCheckedCareers':0,'fullyCheckedCompetitions':0,'historicalOrReserveHeld':len(hist_hold),'classificationNote':'New club means previously absent normalized game key after reviewed Spanish/foreign equivalences and conservative legal-affix comparison. Not exhaustive globally.'}
write('records.json',records);write('evidence.json',details);write('review.json',review);write('held_new.json',held_new);write('tm_held.json',list(held_groups.values()));write('historical_held.json',hist_hold);write('summary.json',s);print({k:v for k,v in s.items() if not isinstance(v,(list,dict))},flush=True)
