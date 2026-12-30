#!/usr/bin/env python3
"""Conservative French career comparison. Inputs: rebuilt game, TM zip, 11footy SQLite, output dir.
Read actual positive match minutes with same-team starting/substitution witnesses. No contract-only flags.
The French team variants below are limited to source team IDs in actual French league matches; not global aliases.
"""
import collections as C,csv,gzip,io,json,re,sqlite3,sys,unicodedata,zipfile
from pathlib import Path
base,tmzip,eleven,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
def n(s): return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFD',str(s or '').lower()) if unicodedata.category(c)!='Mn')).strip()
def pn(s): return n(re.sub(r'\s*\(\d+\)$','',str(s or ''))).replace('’',"'")
def compact(s):return ''.join(c for c in pn(s) if c.isalnum())
def namekey(s):return tuple(sorted(re.findall(r'[^\W_]+',pn(s),re.UNICODE)))
def write(file,o): (out/file).write_text(json.dumps(o,ensure_ascii=False,separators=(',',':'))+'\n')
db=json.load(open(base));players={p['id']:p for p in db['players']};aliases=db['clueAliases']; allclubs={n(c):c for p in players.values() for c in p['clubs']}
def key(s):
 k=n(s); seen=set()
 while k in aliases and k not in seen:seen.add(k);k=n(aliases[k])
 return k
# Full verified identities as used in club competitions / existing game records. Do not equate reserves.
G={
'Évian':['Evian Thonon Gaillard','Evian Thonon Gaillard FC','Évian'],'AC Ajaccio':['AC Ajaccio'],'Auxerre':['AJ Auxerre','Auxerre'],'AS Monaco':['AS Monaco','Monaco'],'AS Nancy':['AS Nancy Lorraine','AS Nancy-Lorraine','AS Nancy','Nancy'],'Angers SCO':['Angers','Angers SCO'],'FC Annecy':['Annecy','FC Annecy'],'AC Arles-Avignon':['AC Arles-Avignon','AC Arles','Arles'],'SC Bastia':['Bastia','SC Bastia'],'Bordeaux':['Bordeaux','G. Bordeaux','FC Girondins Bordeaux','Girondins de Bordeaux','Girondins Bordeaux'],'US Boulogne':['Boulogne','US Boulogne'],'Stade Brestois':['Brest','Stade Brestois','Stade Brestois 29'],'SM Caen':['Caen','SM Caen'],'Clermont Foot':['Clermont Foot','Clermont Foot 63'],'Dijon FCO':['Dijon','Dijon FCO'],'USL Dunkerque':['Dunkerque','USL Dunkerque'],'FC Istres':['FC Istres','Istres FC','Istres Football Club'],'GFC Ajaccio':['GFC Ajaccio','G. Ajaccio','GFCO Ajaccio'],'Grenoble Foot 38':['Grenoble','Grenoble Foot 38'],'Guingamp':['Guingamp','EA Guingamp'],'Le Havre AC':['Le Havre AC','Le Havre'],'Le Mans':['Le Mans','Le Mans FC','Le Mans UC 72'],'Lens':['Lens','RC Lens'],'Lille OSC':['Lille','LOSC Lille','Lille OSC'],'FC Lorient':['Lorient','FC Lorient'],'Olympique Lyon':['Lyon','Olympique Lyon','Olympique Lyonnais'],'Olympique Marseille':['Marseille','Olympique Marseille','Olympique de Marseille'],'FC Metz':['Metz','FC Metz'],'Montpellier':['Montpellier','Montpellier HSC'],'Nantes':['Nantes','FC Nantes'],'OGC Nice':['Nice','OGC Nice'],'Nîmes Olympique':['Nimes','Nîmes Olympique'],'Paris FC':['Paris FC'],'Paris Saint-Germain':['Paris Saint-Germain','PSG'],'Pau FC':['Pau','Pau FC'],'Red Star FC':['Red Star FC 93','Red Star FC','AS Red Star 93'],'Rodez AF':['Rodez Aveyron','Rodez AF','Rodez'],'Amiens SC':['SC Amiens','Amiens SC'],'Saint-Étienne':['Saint-Étienne','AS Saint-Étienne','AS St.-Étienne','St. Etienne','AS Saint-Etienne','St.-Étienne'],'CS Sedan':['Sedan','CS Sedan','CS Sedan-Ardennes'],'FC Sochaux':['Sochaux','FC Sochaux','FC Sochaux-Montbéliard'],'Stade Lavallois':['Stade Laval','Stade Lavallois'],'Rennes':['Stade Rennais','Stade Rennais FC','Rennes'],'Stade Reims':['Stade de Reims','Stade Reims','Reims'],'RC Strasbourg Alsace':['Strasbourg','R. Strasbourg','RC Strasbourg','RC Strasbourg Alsace'],'Toulouse':['Toulouse','FC Toulouse','Toulouse FC'],'Troyes':['Troyes','ESTAC Troyes'],'Valenciennes FC':['Valenciennes','Valenciennes FC','US Valenciennes'],
}
# Evian: the historical professional club only (FFF 7 December 2016 liquidation). Never equate with Thonon Évian successor.
GK={n(v):k for k,vs in G.items() for v in [k,*vs]}
def fk(s):return key(GK.get(n(s),s))
def equiv(s):return fk(s) if n(s) in GK else key(s)
def names(p):return {pn(p['name']),*(pn(x) for x in p.get('aliases',[]))}
source_map=C.defaultdict(set); fnames=C.defaultdict(set); fcompact=C.defaultdict(set); ftoken=C.defaultdict(set)
for p in players.values():
 for s in p['sourceIds']:
  if re.fullmatch(r'TM\d+',s):source_map[s[2:]].add(p['id'])
 for a in names(p):
  fnames[a].add(p['id']);fcompact[compact(a)].add(p['id']);ftoken[namekey(a)].add(p['id'])
known={p['id']:{key(c) for c in p['clubs']} for p in players.values()}; known_equiv={p['id']:{equiv(c) for c in p['clubs']} for p in players.values()}; senior={p['id']:{key(c) for c in p['firstTeamClubs']} for p in players.values()}
z=zipfile.ZipFile(tmzip)
def rows(f):return csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=z.open(f+'.csv.gz')),encoding='utf-8'))
tm={r['player_id']:r for r in rows('players')}; tmdob=C.defaultdict(set); tmcompact=C.defaultdict(set); tmtoken=C.defaultdict(set)
for tid,r in tm.items():
 for na in {pn(r['name']),pn(' '.join([r['first_name'],r['last_name']]))}:
  if na and r['date_of_birth']:
   date=r['date_of_birth'][:10];tmdob[(na,date)].add(tid);tmcompact[(compact(na),date)].add(tid);tmtoken[(namekey(na),date)].add(tid)
trans=C.defaultdict(set)
for t in rows('transfers'):
 for f in ('from_club_name','to_club_name'):
  if t.get(f): trans[t['player_id']].add(key(t[f]))
C11='https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10'; CTM='https://github.com/dcaribou/transfermarkt-datasets';
c=sqlite3.connect(eleven);c.row_factory=sqlite3.Row
p11={r['player_id']:dict(r) for r in c.execute('SELECT player_id,name,birth_date FROM players')};
q="""SELECT p.player_id,p.team_id,t.name AS club,t.country,s.name AS season,co.name AS league,co.code,p.appearances,p.minutes,p.season_id FROM player_season_totals p JOIN teams t USING(team_id) JOIN seasons s USING(season_id) JOIN competitions co USING(competition_id) WHERE t.kind='club' AND p.appearances>0 AND co.code IN ('PL','ELC','LL','LL2','SA','SB','BL','BL2','L1','L2','CL','CLQ','EL','ELQ','ECL','ECLQ','USC')"""
by11=C.defaultdict(list); french=set(); league_ids=C.defaultdict(set); coverage=C.defaultdict(C.Counter); teamids=C.defaultdict(set); france_teamids=set()
for row in c.execute(q):
 r=dict(row);by11[r['player_id']].append(r);teamids[(n(r['club']),r['country'])].add(r['team_id'])
 if r['code'] in ('L1','L2'):
  french.add(r['player_id']);league_ids[r['code']].add(r['player_id']);coverage[r['league']][r['season']]+=1;france_teamids.add(r['team_id'])
# French club names only normalized if that source team occurs in an actual French league.
def teamkey(e): return fk(e['club']) if e['team_id'] in france_teamids else key(e['club'])
review=[]; stats=C.Counter(); matched={}; new_profiles={}; candidates={}; witness={}; source_unique=C.defaultdict(set)
for sid in sorted(french):
 r=p11[sid]; dob=r['birth_date']; sn=pn(r['name']); tids=tmdob.get((sn,dob),set()) | tmcompact.get((compact(sn),dob),set()) | tmtoken.get((namekey(sn),dob),set())
 if len(tids)!=1 or not dob or not sn:
  review.append({'source':'11footy','sourcePlayerId':sid,'name':r['name'],'birthDate':dob,'reason':'no unique exact TM name+date of birth','candidateTMIds':sorted(tids)});continue
 tid=next(iter(tids)); ids=source_map.get(tid,set()); profile=tm[tid]; tmnames={pn(profile['name']),pn((profile['first_name']+' '+profile['last_name']).strip())};
 if len(ids)>1:
  review.append({'source':'11footy','sourcePlayerId':sid,'tmId':tid,'name':r['name'],'reason':'multiple FM canonical identities'});continue
 if len(ids)==1:
  pid=next(iter(ids)); p=players[pid]
  if not ({compact(x) for x in names(p)} & {compact(x) for x in tmnames} or {namekey(x) for x in names(p)} & {namekey(x) for x in tmnames}) or not any(teamkey(e) in known_equiv[pid] for e in by11[sid]):
   review.append({'source':'11footy','sourcePlayerId':sid,'tmId':tid,'fmId':pid,'name':r['name'],'reason':'identity name or independent prior career overlap not established'});continue
 else:
  # New only if unique two-source name and DOB, no existing same-name candidate at all, and later actual French appearance.
  if len(sn.split())<2 or any(fnames[x] or fcompact[compact(x)] or ftoken[namekey(x)] for x in tmnames|{sn}):
   review.append({'source':'11footy','sourcePlayerId':sid,'tmId':tid,'name':r['name'],'reason':'possible existing identity or incomplete name; no new record'});continue
  pid='TM'+tid;new_profiles[pid]={'name':profile['name'],'dob':dob,'sourcePlayerId':sid,'tmId':tid}
 candidates[sid]=(pid,tid,dob)
# Do not link two distinct 11footy player IDs to the same TM identity unless verified separately.
reverse=C.defaultdict(list)
for sid,(pid,*_) in candidates.items():reverse[pid].append(sid)
for pid,sids in reverse.items():
 if len(sids)>1:
  for sid in sids:review.append({'source':'11footy','sourcePlayerId':sid,'fmId':pid,'reason':'multiple source IDs for one FM identity'});candidates.pop(sid)
  new_profiles.pop(pid,None)
print('France source identities',len(french),'candidate identities',len(candidates),'potential new',len(new_profiles),flush=True)
# Only positive minutes plus actual starting/sub entry, valid home/away side; exclude club teams not present in game.
for row in c.execute('''SELECT a.player_id,a.team_id,m.season_id,m.match_id,m.local_date,a.minutes_played,mp.started,mp.minute_on FROM player_match_statistics a JOIN matches m USING(match_id) JOIN match_players mp ON mp.match_id=a.match_id AND mp.team_id=a.team_id AND mp.player_id=a.player_id WHERE m.status='played' AND (a.team_id=m.home_team_id OR a.team_id=m.away_team_id) AND a.minutes_played>0 AND (mp.started=1 OR mp.minute_on IS NOT NULL OR a.came_on=1)'''):
 if row[0] in candidates:witness.setdefault((row[0],row[1],row[2]),tuple(row[3:]))
print('Positive season-team witnesses',len(witness),flush=True)
def ageok(dob,date):
 try:return 14<=int(date[:4])-int(dob[:4])<=46
 except:return False
changes={}; confirmed=set(); verified_ids=set(); verified_france_ids=set(); source_stats=C.defaultdict(C.Counter); match_ids=set(); seen_french_new=set();
def add(pid,club,proof,scope):
 p=players.get(pid); k=key(club); prior=known.get(pid,set()); eq=known_equiv.get(pid,set());
 confirmed.add((pid,k));verified_ids.add(pid)
 if k in senior.get(pid,set()):return
 if p: kind='seniorOnly' if k in prior else 'answerNameRepair' if k in eq else 'newCareerClub'
 else: kind='newPlayerClub'
 obj=changes.setdefault(pid,{'id':pid,'name':p['name'] if p else new_profiles[pid]['name'],'clubs':{}})
 entry=obj['clubs'].setdefault(k,{'club':club,'kind':kind,'newClub':k not in prior,'evidence':[],'scopes':[]})
 if scope not in entry['scopes']:entry['scopes'].append(scope)
 if len(entry['evidence'])<5 and proof not in entry['evidence']:entry['evidence'].append(proof)
for sid,(pid,tid,dob) in candidates.items():
 for e in by11[sid]:
  scope=e['league'];source_stats[scope]['candidateSeasonRows']+=1;match=witness.get((sid,e['team_id'],e['season_id']));fr=e['team_id'] in france_teamids;k=teamkey(e);french_league=e['code'] in ('L1','L2')
  if not match or not ageok(dob,match[1]) or not e['country'] or len(teamids[(n(e['club']),e['country'])])!=1:
   review.append({'source':'11footy','sourcePlayerId':sid,'fmId':pid,'club':e['club'],'season':e['season'],'reason':'no positive unambiguous played-match witness'});continue
  if fr and (n(e['club']) not in GK or fk(e['club'])==key('Évian') and match[1][:10]>='2016-12-02'):
   review.append({'source':'11footy','sourcePlayerId':sid,'fmId':pid,'club':e['club'],'season':e['season'],'reason':'French historical club identity not unambiguous; hold'});continue
  if not fr and (k not in allclubs and k not in known.get(pid,set()) or k not in known.get(pid,set()) and k not in trans.get(tid,set())):
   review.append({'source':'11footy','sourcePlayerId':sid,'fmId':pid,'club':e['club'],'season':e['season'],'reason':'foreign club identity needs existing club or transfer corroboration'});continue
  # Player-specific correction target; original existing labels untouched.
  club=GK[n(e['club'])] if fr else next((v for v in players.get(pid,{}).get('clubs',[]) if key(v)==k),allclubs.get(k,e['club']))
  source_stats[scope]['verifiedSeasonRows']+=1;source_unique[scope].add(pid);match_ids.add((sid,match[0],e['team_id']))
  if french_league:verified_france_ids.add(pid);seen_french_new.add(pid)
  ev={'source':C11,'competition':scope,'season':e['season'],'sourcePlayerId':sid,'tmId':tid,'birthDate':dob,'teamId':e['team_id'],'sourceClub':e['club'],'matchId':match[0],'matchDate':match[1],'matchMinutes':match[2],'seasonAppearances':e['appearances']}
  add(pid,club,ev,scope)
# A new profile must have French-league proof, not merely a foreign link. Hold near-name duplicates for review.
for pid in list(new_profiles):
 if pid not in seen_french_new:changes.pop(pid,None);new_profiles.pop(pid,None);verified_ids.discard(pid)
# French super cup actual played matches in the already verified TM archive (not prior top-tier scope).
games={g['game_id']:g for g in rows('games') if g['competition_id']=='FRCH'};clubs_tm={t['club_id']:t for t in rows('clubs')};cup={};cup_ids=set();cup_stats=C.Counter()
for r in rows('appearances'):
 g=games.get(r['game_id']);
 if not g:continue
 cup_stats['sourceRows']+=1;tid=r['player_id'];cup_ids.add(tid);ps=source_map.get(tid,set());profile=tm.get(tid,{})
 if len(ps)!=1 or not r['minutes_played'].isdigit() or int(r['minutes_played'])<=0:continue
 pid=next(iter(ps));p=players[pid];d=profile.get('date_of_birth','')[:10];clubid=r['player_club_id'];cname=clubs_tm.get(clubid,{}).get('name','')
 if not ageok(d,g['date']) or pn(profile.get('name','')) not in names(p) or clubid not in (g['home_club_id'],g['away_club_id']) or n(cname) not in GK:continue
 cup[(g['game_id'],tid,clubid)]=(pid,cname,r,g)
lineups=set();wrong=set()
for r in rows('game_lineups'):
 k=(r['game_id'],r['player_id'],r['club_id'])
 if k in cup:lineups.add(k)
 elif r['game_id'] in games:wrong.add((r['game_id'],r['player_id']))
for k,(pid,cname,r,g) in cup.items():
 if k not in lineups or (k[0],k[1]) in wrong:cup_stats['lineupMissingOrConflict']+=1;continue
 cup_stats['verifiedMatchRows']+=1;source_unique['Trophée des Champions'].add(pid);verified_france_ids.add(pid)
 ev={'source':CTM,'competition':'Trophée des Champions','season':g['season'],'gameURL':g['url'],'sourcePlayerId':k[1],'sourceClubId':k[2],'sourceClub':cname,'gameId':k[0],'matchDate':g['date'],'matchMinutes':int(r['minutes_played']),'lineupClubConfirmed':True};add(pid,GK[n(cname)],ev,'Trophée des Champions')
# Build correction records append-only. A new identity requires no possible existing name collision.
records=[];details=[];counts=C.Counter();changed_scope=C.defaultdict(set)
for pid,obj in sorted(changes.items()):
 entries=list(obj['clubs'].values()); counts.update(e['kind'] for e in entries)
 for e in entries:
  for sc in e['scopes']:changed_scope[sc].add(pid)
 sources=sorted({v['source'] for e in entries for v in e['evidence']}|{CTM})
 rec={'id':pid,'name':obj['name'],'clubs':[e['club'] for e in entries if e['newClub']],'firstTeamClubs':[e['club'] for e in entries],'sources':sources}
 if pid in new_profiles:rec['identityKey']='dob:'+new_profiles[pid]['dob'];rec['verifiedSeparateIdentity']=True
 records.append(rec);details.append({'id':pid,'name':obj['name'],'changes':entries})
summary={'baselinePlayers':len(players),'sourceUniqueFrenchLeaguePlayerIds':len(french),'sourceUniqueByLeague':{k:len(v) for k,v in league_ids.items()},'matchedUniqueExistingFMPlayers':len(verified_ids&players.keys()),'verifiedUniqueFMPlayers':len(verified_ids),'verifiedFrenchLeagueOrCupPlayers':len(verified_france_ids),'sourceIdentityCandidates':len(candidates),'verifiedUniquePlayerClubPairs':len(confirmed),'verified11footySeasonRows':sum(v['verifiedSeasonRows'] for v in source_stats.values()),'unique11footyWitnessMatchPlayerTeam':len(match_ids),'changedExistingPlayers':sum(r['id'] in players for r in records),'newPlayers':sum(r['id'] not in players for r in records),'newPlayerProfiles':{pid:v for pid,v in new_profiles.items() if pid in changes},'newCareerClubLinks':counts['newCareerClub'],'answerNameRepairs':counts['answerNameRepair'],'newPlayerClubLinks':counts['newPlayerClub'],'seniorOnly':counts['seniorOnly'],'firstTeamFlags':sum(counts.values()),'reviewEntries':len(review),'frenchLeagueCoverage':{k:dict(sorted(v.items())) for k,v in coverage.items()},'byCompetition':{k:{**dict(v),'verifiedUniquePlayers':len(source_unique[k]),'changedPlayers':len(changed_scope[k])} for k,v in source_stats.items()},'tropheeDesChampions':{**dict(cup_stats),'sourceUniquePlayerIds':len(cup_ids),'verifiedUniquePlayers':len(source_unique['Trophée des Champions']),'seasons':sorted(set(g['season'] for g in games.values()))},'verifiedIds':sorted(verified_ids),'changedIds':sorted(changes),'reviewReasons':dict(C.Counter(r['reason'] for r in review))}
write('records.json',records);write('evidence.json',details);write('review.json',review);write('summary.json',summary);print({k:v for k,v in summary.items() if not isinstance(v,(dict,list))},flush=True)
