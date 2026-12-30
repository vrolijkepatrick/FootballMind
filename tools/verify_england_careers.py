#!/usr/bin/env python3
"""Conservative reproducible English career evidence comparison (not scraper).
Usage: python tools/verify_england_careers.py BASE_GAME TM_ZIP ELEVEN_DB ELVIDGE_CSV OUT_DIR
Run on the unmodified rebuild. Records without safe identity are review-only.
"""
import collections as C, csv, gzip, hashlib, io, json, re, sqlite3, sys, unicodedata, zipfile
from pathlib import Path
base,tmzip,eleven,elvidge,out=map(Path,sys.argv[1:]); out.mkdir(parents=True,exist_ok=True)
def norm(s): return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFD',str(s).lower()) if unicodedata.category(c)!='Mn')).strip()
def pname(s): return norm(re.sub(r'\s*\(\d+\)$','',str(s))).replace('’',"'")
def write(path,obj): (out/path).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n')
db=json.load(open(base)); players={p['id']:p for p in db['players']}; aliases=db['clueAliases']; allclubs={norm(c):c for p in players.values() for c in p['clubs']};
def key(s):
 k=norm(s); return aliases.get(k,k)
# Only unambiguous equivalences; distinct successor clubs must not be conflated.
eng_alias={'dagenham and redbridge':'Dagenham & Redbridge FC','bradford park avenue':'Bradford (Park Avenue)','hereford united':'Hereford Utd.','morecambe':'Morecambe FC','rushden & diamonds':'Rushden & Diam.','wimbledon':'Wimbledon FC','workington':'Workington AFC','macclesfield town':'Macclesfield','chester':'Chester City','colchester united':'Colchester United'}
eng_alias_keys={norm(k):key(v) for k,v in eng_alias.items()}
def ck(s,eng=False): return eng_alias_keys.get(norm(s),key(s)) if eng else key(s)
def club_display(k,source):return allclubs.get(k,source)
# Direct source ID only; do not infer a Transfermarkt ID from a name.
tm_to_fm={s[2:]:p['id'] for p in players.values() for s in p['sourceIds'] if re.fullmatch(r'TM\d+',s)}
fm_names=C.defaultdict(set)
for p in players.values():
 for n in [p['name'],*p.get('aliases',[])]: fm_names[pname(n)].add(p['id'])
known={p['id']:{ck(c,True) for c in p['clubs']} for p in players.values()}; senior={p['id']:{ck(c,True) for c in p['firstTeamClubs']} for p in players.values()}
z=zipfile.ZipFile(tmzip)
def rows(n):return csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=z.open(n+'.csv.gz')),encoding='utf-8'))
tm={r['player_id']:r for r in rows('players')}; tm_by_name=C.defaultdict(list); tm_dob=C.defaultdict(set)
for tid,r in tm.items():
 for n in {pname(r['name']),pname(' '.join([r['first_name'],r['last_name']]))}:
  if n:
   tm_by_name[n].append(tid)
   if r['date_of_birth']: tm_dob[(n,r['date_of_birth'][:10])].add(tid)
trans=C.defaultdict(list)
for r in rows('transfers'):
 if r['transfer_date'] and r['player_id'] in tm_to_fm:
  trans[r['player_id']].append((r['transfer_date'],ck(r['from_club_name'],True),ck(r['to_club_name'],True),r['from_club_id'],r['to_club_id']))
for v in trans.values():v.sort()
def age_ok(dob,date):
 try:return 14<=int(date[:4])-int(dob[:4])<=46
 except:return False
def at_club(tid,k,date):
 # Transfer log corroborates identity at date, not the actual appearance.
 # Only a preceding arrival and no later departure before the match, max 5 years.
 prior=[t for t in trans.get(tid,[]) if t[0]<=date]
 if not prior:return None
 latest=prior[-1]; date0=latest[0]
 same={t[2] for t in prior if t[0]==date0}
 if same!={k} or int(date[:4])-int(date0[:4])>5:return None
 return {'transferDate':date0,'transferClubId':latest[4]}
changes={}; review=[]; stats=C.defaultdict(lambda:C.Counter()); matched=C.defaultdict(set); investigated=C.defaultdict(set); season_stats=C.defaultdict(C.Counter); confirmed=C.defaultdict(set); observed_ids=C.defaultdict(set)
source11='https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10'; sourceE='https://github.com/seanelvidge/England-football-results/blob/79660c59ffa33a0519d23cec1593e22b91cc4049/League_Results_Additional.csv'; sourceTM='https://github.com/dcaribou/transfermarkt-datasets';
# Guard existing source spelling, avoiding creation of a separate alias solely from a source variant.
actual_known={p['id']:{key(c):c for c in p['clubs']} for p in players.values()}; actual_senior={p['id']:{key(c) for c in p['firstTeamClubs']} for p in players.values()}
def flag(pid,club,evidence,group,eng=False):
 k=ck(club,eng); p=players[pid]; matched[group].add(pid); confirmed[group].add((pid,k));
 # Preserve existing spelling for existing club even if source uses explicit comparable alias.
 existing=next((x for x in p['clubs'] if ck(x,eng)==k),None)
 existingSenior=any(ck(x,eng)==k for x in p['firstTeamClubs'])
 if existingSenior:return
 display=existing or club_display(k,eng_alias.get(norm(club),club) if eng else club)
 new=existing is None
 raw=changes.setdefault(pid,{'id':pid,'name':p['name'],'clubs':{}})
 entry=raw['clubs'].setdefault(k,{'club':display,'newClub':new,'evidence':[]})
 if len(entry['evidence'])<6:entry['evidence'].append(evidence)
# 11footy: unique date/name -> TM source ID, corroborate FM identity and exact club history independently.
c=sqlite3.connect(eleven);c.row_factory=sqlite3.Row
p11={r['player_id']:dict(r) for r in c.execute('SELECT player_id,name,birth_date FROM players')};
q='''SELECT p.player_id,p.team_id,t.name AS club,t.country,s.name AS season,co.name AS league,co.code,p.appearances,p.minutes FROM player_season_totals p JOIN teams t USING(team_id) JOIN seasons s USING(season_id) JOIN competitions co USING(competition_id) WHERE t.kind='club' AND p.appearances>0 AND co.code IN ('PL','ELC','LL','LL2','SA','SB','BL','BL2','L1','L2','CL','CLQ','EL','ELQ','ECL','ECLQ','USC')'''
by11=C.defaultdict(list); english11=set(); teams11=C.defaultdict(set)
for row in c.execute(q):
 r=dict(row);by11[r['player_id']].append(r);teams11[(norm(r['club']),r['country'])].add(r['team_id'])
 if r['code'] in ('PL','ELC'):english11.add(r['player_id']);season_stats['11footy '+r['league']][r['season']]+=1
# Match-stat proof from actual played game with team verified, avoiding bench-only rows.
proof11={}
# Query only selected English-linked players later; use season totals to select and match rows for changed clubs.
for sid in english11:
 r=p11.get(sid,{}); investigated['11footy'].add(sid)
 for e in by11[sid]:
  if e['code'] in ('PL','ELC'):investigated['11footy '+e['league']].add(sid)
 if not r.get('birth_date') or not r.get('name'):
  review.append({'source':'11footy','playerId':sid,'name':r.get('name'),'reason':'missing DOB/name'});continue
 candidates=tm_dob.get((pname(r['name']),r['birth_date']),set())
 ids={tm_to_fm[t] for t in candidates if t in tm_to_fm}
 if len(candidates)!=1 or len(ids)!=1:
  review.append({'source':'11footy','playerId':sid,'name':r['name'],'reason':'no unique TM name + DOB with existing ID','tmCandidates':sorted(candidates)});continue
 tid=next(iter(candidates)); pid=next(iter(ids)); p=players[pid]
 # Guard against corrupted existing TM ID/name; name can be a verified alias.
 if pname(r['name']) not in {pname(p['name']),*(pname(n) for n in p.get('aliases',[]))}:
  review.append({'source':'11footy','playerId':sid,'name':r['name'],'reason':'FM identity name inconsistent','fmId':pid});continue
 club_overlap={ck(e['club'],e['country'] in ('England','Wales')) for e in by11[sid]} & known[pid]
 if not club_overlap:
  review.append({'source':'11footy','playerId':sid,'name':r['name'],'reason':'no independent club overlap','fmId':pid});continue
 proof11[sid]=(pid,tid,r['birth_date']); matched['11footy'].add(pid)
 for e in by11[sid]:
  if e['code'] in ('PL','ELC'):matched['11footy '+e['league']].add(pid)
# Check underlying match row for >0 minutes/appeared + actual starter/sub entry, valid home/away side.
# Directly group player season-team: one incontrovertible match witness is sufficient.
print('11footy identity matches',len(proof11),flush=True)
valid11={}
for row in c.execute('''SELECT a.player_id,a.team_id,m.season_id,m.match_id,m.local_date,a.minutes_played,mp.started,mp.minute_on FROM player_match_statistics a JOIN matches m USING(match_id) JOIN match_players mp ON mp.match_id=a.match_id AND mp.team_id=a.team_id AND mp.player_id=a.player_id WHERE m.status='played' AND (a.team_id=m.home_team_id OR a.team_id=m.away_team_id) AND a.minutes_played>0 AND (mp.started=1 OR mp.minute_on IS NOT NULL OR a.came_on=1)'''):
 sid=row[0]
 if sid not in proof11:continue
 k=(sid,row[1],row[2]); valid11.setdefault(k,tuple(row[3:]))
season_id={(r['name'],r['code']):r['season_id'] for r in c.execute('SELECT s.name,co.code,s.season_id FROM seasons s JOIN competitions co USING(competition_id)')}
for sid,(pid,tid,dob) in proof11.items():
 for e in by11[sid]:
  eng=e['country'] in ('England','Wales'); group='11footy '+e['league']; stats[group]['candidateSeasonRows']+=1
  # For global transfer paths only accept exact canonical recognized club and do not collapse different team IDs.
  k=ck(e['club'],eng); season=season_id.get((e['season'],e['code'])); match=valid11.get((sid,e['team_id'],season))
  if not match or not age_ok(dob,match[1]) or len(teams11[(norm(e['club']),e['country'])])!=1 or not e['country']:
   review.append({'source':'11footy','playerId':sid,'fmId':pid,'club':e['club'],'season':e['season'],'reason':'no unambiguous positive match proof or club identity'});continue
  # Unmapped names needing a club alias are held unless English league club itself is known.
  if k not in allclubs and k not in known[pid]:
   review.append({'source':'11footy','playerId':sid,'fmId':pid,'club':e['club'],'season':e['season'],'reason':'club not unambiguously mapped in FM'});continue
  if not eng and k not in known[pid] and not any(t[1]==k or t[2]==k for t in trans.get(tid,[])):
   review.append({'source':'11footy','playerId':sid,'fmId':pid,'club':e['club'],'season':e['season'],'reason':'foreign new club needs corroborating club identity'});continue
  stats[group]['verifiedSeasonRows']+=1
  ev={'source':source11,'competition':e['league'],'season':e['season'],'sourcePlayerId':sid,'teamId':e['team_id'],'tmId':tid,'birthDate':dob,'sourceClub':e['club'],'seasonAppearances':e['appearances'],'matchId':match[0],'matchDate':match[1],'matchMinutes':match[2]}
  flag(pid,e['club'],ev,group,eng)
print('11footy flags',len(changes),flush=True)
# Historical EFL goals: full scorer name, own goals excluded, age + transfer spell or same identified 11footy season-club. No name-only joins.
# Pre-2010 historic reformed teams explicitly held where name ambiguity cannot be resolved.
# Group by name/club/season, retain first valid goal witness and verify time-compatible identity at the match date.
goal_groups=C.defaultdict(list); distinct_names=set(); all_source_clubs=set(); goals_by_league=C.Counter(); rejected=C.Counter()
for row in csv.DictReader(open(elvidge,encoding='utf-8-sig')):
 tier=row['Tier']; group=f"{row['Division']} (tier {tier})"; season=row['Season'];season_stats['Elvidge '+group][season]+=1
 if row['Expunged']=='1':rejected['expunged']+=1;continue
 for side,field in [('Home','hScorer'),('Away','aScorer')]:
  club=row[side+'Team']; all_source_clubs.add(club)
  for n in row[field].split(';'):
   n=n.strip(); nn=pname(n)
   if not n or n=='-':continue
   if re.search(r'\b(?:og|own goal)\b',nn) or re.search(r'\(.*\)',n):rejected['own goal or annotation']+=1;continue
   goals_by_league[group]+=1; distinct_names.add(nn); investigated['Elvidge '+group].add(nn)
   if len(nn.split())<2 or any(len(x.strip('.'))<2 for x in nn.split()) or '.' in nn:rejected['incomplete name']+=1;continue
   goal_groups[(nn,club,season,group)].append((row['Date'],n,row['HomeTeam'],row['AwayTeam'],row['Score']))
# Lookup already corroborated source identity by exact name/club/season in 11footy.
proof_lookup=C.defaultdict(set)
for sid,(pid,tid,dob) in proof11.items():
 for e in by11[sid]:
  if e['code'] not in ('PL','ELC'):continue
  if (sid,e['team_id'],season_id.get((e['season'],e['code']))) in valid11:
   proof_lookup[(pname(p11[sid]['name']),ck(e['club'],True),e['season'][:4])].add(tid)
print('historical groups',len(goal_groups),'scorer names',len(distinct_names),flush=True)
for (nn,club,season,group),goals in goal_groups.items():
 tag='Elvidge '+group; stats[tag]['eligibleScorerClubSeasonGroups']+=1; k=ck(club,True)
 # old clubs with name collisions are never inferred from generic aliases.
 if club in {'Accrington F.C.','Accrington Stanley','Gateshead','Maidstone United','Merthyr Town','South Shields','Newport County','Aldershot','Halifax Town','Scarborough','Darlington','Macclesfield Town','Chester'} and season[:4]<'1990':
  review.append({'source':'Elvidge','name':goals[0][1],'club':club,'season':season,'reason':'historic predecessor identity needs club-ID confirmation'});continue
 if k not in allclubs:
  review.append({'source':'Elvidge','name':goals[0][1],'club':club,'season':season,'reason':'club not mapped'});continue
 tids={t for t in tm_by_name.get(nn,[]) if t in tm_to_fm and tm[t]['date_of_birth']}
 valid=[]
 for tid in tids:
  pid=tm_to_fm[tid]; p=players[pid]
  if nn not in {pname(p['name']),*(pname(n) for n in p.get('aliases',[]))}:continue
  dob=tm[tid]['date_of_birth'][:10]
  for date,n,home,away,score in sorted(goals):
   if not age_ok(dob,date):continue
   spell=at_club(tid,k,date)
   via11=tid in proof_lookup.get((nn,k,season[:4]),set())
   if spell or via11:
    valid.append((tid,pid,dob,date,n,home,away,score,spell,via11));break
 if len(valid)!=1:
  review.append({'source':'Elvidge','name':goals[0][1],'club':club,'season':season,'reason':'no unique time-compatible TM transfer/11footy identity proof','candidates':sorted(tids),'validCandidates':[v[0] for v in valid]});continue
 tid,pid,dob,date,n,home,away,score,spell,via11=valid[0]
 # If source shares same player name with a different TM identity of plausible age without spell evidence, require the transfer or independent appearance proof as above.
 stats[tag]['verifiedScorerClubSeasonGroups']+=1
 observed_ids['Elvidge'].add(pid)
 flag(pid,club,{'source':sourceE,'competition':group,'season':season,'sourceScorer':n,'club':club,'date':date,'home':home,'away':away,'score':score,'tmId':tid,'birthDate':dob,'transferIdentity':spell,'elevenCorroboration':via11},tag,True)
print('historical flags',len(changes),flush=True)
# FA Cup: direct TM player ID and appearance minutes plus actual team ID in lineup and eligible game.
clubs_tm={r['club_id']:r for r in rows('clubs')}; games={r['game_id']:r for r in rows('games') if r['competition_id']=='FAC'}
fa_candidates={}; fa_seen=set(); fac_stats=C.Counter()
for r in rows('appearances'):
 if r['game_id'] not in games:continue
 tid=r['player_id'];fac_stats['sourceRows']+=1; investigated['FA Cup'].add(tid);g=games[r['game_id']]
 if not r['minutes_played'].isdigit() or int(r['minutes_played'])<=0 or tid not in tm_to_fm:continue
 pid=tm_to_fm[tid];profile=tm.get(tid,{});p=players[pid]
 if pname(profile.get('name','')) not in {pname(p['name']),*(pname(n) for n in p.get('aliases',[]))}:continue
 clubid=r['player_club_id'];cname=clubs_tm.get(clubid,{}).get('name')
 if clubid not in (g['home_club_id'],g['away_club_id']) or not cname:
  fac_stats['invalidOrMissingTeam']+=1;continue
 # Only source club known by canonical or unambiguous manually matched English name.
 k=ck(cname,True)
 if k not in allclubs and k not in known[pid]:
  fac_stats['unmappedClub']+=1;continue
 if not age_ok(profile.get('date_of_birth',''),g['date']):continue
 fa_candidates[(r['game_id'],tid,clubid)]=(pid,cname,r,g)
season_stats['FA Cup'].update(g['season'] for g in games.values()); print('FA Cup positive candidates',len(fa_candidates),flush=True)
lineup_ids=set(); wrong=set()
for r in rows('game_lineups'):
 k=(r['game_id'],r['player_id'],r['club_id'])
 if k in fa_candidates:lineup_ids.add(k)
 elif (r['game_id'] in games and r['player_id'] in tm_to_fm):wrong.add((r['game_id'],r['player_id']))
for k,(pid,cname,r,g) in fa_candidates.items():
 if k not in lineup_ids or (k[0],k[1]) in wrong:
  fac_stats['lineupMissingOrConflict']+=1;continue
 fac_stats['verifiedMatchRows']+=1;tid=k[1]
 flag(pid,cname,{'source':sourceTM,'gameURL':g['url'],'competition':'FA Cup','season':g['season'],'gameId':k[0],'sourcePlayerId':tid,'sourceClubId':k[2],'sourceClub':cname,'date':g['date'],'minutes':int(r['minutes_played']),'lineupClubConfirmed':True},'FA Cup',True)
print('FA Cup flags',len(changes),flush=True)
# Output only derived evidence and changes, not original dataset.
records=[]; detail=[]; added=0; flags=0
for pid,d in sorted(changes.items()):
 entries=list(d['clubs'].values()); added+=sum(e['newClub'] for e in entries);flags+=len(entries)
 sources=sorted({ev['source'] for ent in entries for ev in ent['evidence']})
 if any(ev.get('tmId') or ev.get('sourcePlayerId') for ent in entries for ev in ent['evidence']):sources=sorted(set(sources+[sourceTM]))
 record={'id':pid,'name':d['name'],'clubs':[e['club'] for e in entries if e['newClub']],'firstTeamClubs':[e['club'] for e in entries],'sources':sources}
 records.append(record);detail.append({'id':pid,'name':d['name'],'changes':entries})
summary={'baselinePlayers':len(players),'11footyEnglishSourceIds':len(english11),'11footyIdentityMatched':len(proof11),'historicalScorerNameKeys':len(distinct_names),'historicalEligibleGroups':len(goal_groups),'historicalMatchesWithGoalsByDivision':dict(goals_by_league),'historicalSourceClubs':len(all_source_clubs),'historicalRejected':dict(rejected),'FA_Cup':dict(fac_stats),'matchedUniqueFMPlayers':len(set().union(*matched.values())),'matchedIds':sorted(set().union(*matched.values())),'changedPlayers':len(records),'newClubLinks':added,'firstTeamFlags':flags,'confirmedDistinctPlayerClubs':len(set().union(*confirmed.values())),'newPlayers':0,'reviewEntries':len(review),'bySource':{k:{**dict(stats[k]),'sourceIdentityKeys':len(investigated[k]),'matchedFMPlayers':len(matched[k]),'confirmedPlayerClubs':len(confirmed[k]),'seasons':dict(sorted(season_stats[k].items()))} for k in sorted(set(stats)|set(matched)|set(investigated)|set(season_stats))}}
write('records.json',records);write('evidence.json',detail);write('review.json',review);write('summary.json',summary);print({k:v for k,v in summary.items() if not isinstance(v,(dict,list))},flush=True)
