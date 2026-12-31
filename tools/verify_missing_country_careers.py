#!/usr/bin/env python3
"""Conservative legacy-profile audit. Run from repository root with baseline game, TM zip, 11footy SQLite and output directory.
Exact full names, known stable source IDs or independent career/date concordance; only played matches prove clubs.
"""
import ast, csv, collections as C, gzip, io, json, re, sqlite3, sys, zipfile, unicodedata, hashlib
from pathlib import Path
from functools import lru_cache
base,tmzip,elev,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
C11='https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10'
CTM='https://github.com/dcaribou/transfermarkt-datasets'
# Reuse the reviewed, country-scoped club mappings and normalizers, without executing the queue resolver.
src=Path('tools/resolve_career_backlog.py').read_text()
exec(src[src.index('@lru_cache(maxsize=200000)'):src.index('# The frozen original records')])
scope={pid:p for pid,p in P.items() if not p['internationalTeams'] or any('FM-PANINI-' in s for s in p['sourceIds'])}
def full(n):return len(pn(n).split())>=2
scope_names={pn(p['name']):pid for pid,p in scope.items() if full(p['name']) and len(f_names[pn(p['name'])])==1}
# Independent season evidence from already-reviewed match archives and albums; the latter identify a player, not an appearance.
dates=C.defaultdict(list)
for f in Path('data').glob('nl-*/verified.csv'):
 for r in csv.DictReader(f.open()):
  if r['game_id'] in scope and str(r['wedstrijden']).isdigit() and int(r['wedstrijden'])>0:
   dates[r['game_id']].append((r['club'],int(r['seizoen'][:4]),r['bron'],True))
for pid,p in scope.items():
 if not any('FM-PANINI-' in x for x in p['sourceIds']):continue
 # Album sources can only date a single listed club; do not infer which club multiple-club albums refer to.
 if len(p['clubs'])!=1:continue
 for url in p['sources']:
  a=re.search(r'voetbal[-_](\d\d)(?:\.html|\b)',url)
  if a:
   y=int(a[1]); y+=(1900 if y>50 else 2000)
   dates[pid].append((p['clubs'][0],y-1,url,False))
wd=C.defaultdict(set)
for f in Path('data/carrierecontrole').glob('achterstand-*-historische-identiteiten.json.gz'):
 for r in jsonread(f):wd[(pn(r['name']),r['birthDate'])].add(r['source'])
# One-to-one primary names; stable IDs can independently resolve single-name profiles.
T=C.defaultdict(set)
for tid,r in tm.items():
 pids=tmfm.get(tid,set())
 if len(pids)==1 and next(iter(pids)) in scope and any(pn(r['name'])==pn(n) for n in [P[next(iter(pids))]['name'],*P[next(iter(pids))]['aliases']]):
  T[next(iter(pids))].add(tid)
 n=pn(r['name'])
 if n in scope_names and dob(r['date_of_birth']):T[scope_names[n]].add(tid)
c=sqlite3.connect(elev);c.row_factory=sqlite3.Row
E=C.defaultdict(set);EP={}
for r in c.execute('SELECT player_id,name,birth_date FROM players WHERE birth_date IS NOT NULL'):
 n=pn(r['name'])
 if n in scope_names:
  E[scope_names[n]].add(r['player_id']);EP[r['player_id']]=dict(r)
print('Scope',len(scope),'TM candidates',len(T),'11footy candidates',len(E),flush=True)
tids={t for ts in T.values() for t in ts};sids={s for ss in E.values() for s in ss}
# Actual TM matches, positive minutes, dated, same side with real score.
seniorcomp=lambda r:r.get('type') in ('domestic_league','domestic_cup','international_cup') and not re.search(r'\b(?:u\s*\d{1,2}|under\s*\d{1,2}|youth|junior|reserve|amateur)\b',norm(r.get('name','')))
games={}
for r in rows('games'):
 if r['home_club_goals'].isdigit() and r['away_club_goals'].isdigit() and seniorcomp(co.get(r['competition_id'],{})):
  games[r['game_id']]=(r['home_club_id'],r['away_club_id'],r['date'],r['season'],r['url'],r['competition_id'],r['home_club_name'],r['away_club_name'])
tw=C.defaultdict(dict);cand={};conflicts=set()
for r in rows('appearances'):
 tid=r['player_id'];gid=r['game_id'];cid=r['player_club_id']
 if tid not in tids or gid not in games or not r['minutes_played'].isdigit() or int(r['minutes_played'])<=0:continue
 g=games[gid];club=clubs.get(cid,{}).get('name');ct=country_of(cid)
 if not club or not ct or reserve(club) or suspect(club) or cid not in g[:2] or g[0]==g[1] or r['date']!=g[2] or not ageok(dob(tm[tid]['date_of_birth']),g[2]):continue
 if not eq(club,g[6] if cid==g[0] else g[7],ct):continue
 if pn(r['player_name'])!=pn(tm[tid]['name']):continue
 k=(gid,tid,cid)
 if k in cand:conflicts.add(k);continue
 cand[k]=dict(source=CTM,sourcePlayerId=tid,teamId=cid,club=club,country=ct,season=g[3],date=g[2],gameId=gid,url=g[4],minutes=int(r['minutes_played']),competition=g[5],sameSideLineup=True)
# Require the appearance to agree with the separate starting/substitute lineup source.
lineups=set();other_sides=set();pairs={k[:2] for k in cand}
for r in rows('game_lineups'):
 p=(r['game_id'],r['player_id'])
 if p not in pairs:continue
 k=(*p,r['club_id'])
 if k in cand:lineups.add(k)
 else:other_sides.add(p)
for k in sorted(lineups):
 if k in conflicts or k[:2] in other_sides:continue
 w=cand[k];tw[k[1]].setdefault((k[2],w['season']),w)
print('TM witnessed lineups',len(lineups),'opposite side conflicts',len(other_sides),flush=True)
print('TM witnesses',sum(map(len,tw.values())),flush=True)
# Dated arrival/departure history, used only to corroborate identity with independent actual appearances.
tr=C.defaultdict(list)
for r in rows('transfers'):
 if r['player_id'] not in tids or not re.match(r'^\d{4}-\d\d-\d\d$',r['transfer_date']):continue
 if not ageok(dob(tm[r['player_id']]['date_of_birth']),r['transfer_date']):continue
 for x in ['from','to']:
  nm=r[x+'_club_name'];cid=r[x+'_club_id']
  if nm and not reserve(nm) and not suspect(nm):tr[r['player_id']].append((nm,int(r['transfer_date'][:4]),cid,x,r['transfer_date']))
print('TM dated transfers',sum(map(len,tr.values())),flush=True)
c.execute('CREATE TEMP TABLE candidates(id INTEGER PRIMARY KEY)')
c.executemany('INSERT INTO candidates VALUES (?)',[(sid,) for sid in sids])
ew=C.defaultdict(dict)
teamnames=C.defaultdict(set)
for row in c.execute("SELECT team_id,name,country FROM teams WHERE kind='club'"):
 teamnames[(clubkey(row['name'],row['country']),row['country'])].add(row['team_id'])
# 11footy actual match witness, non-contradictory positive minutes, senior national team or senior club competitions.
q="""SELECT mp.player_id,mp.team_id,m.season_id,m.match_id,m.local_date,COALESCE(mp.minutes_played,a.minutes_played) AS mins,mp.started,mp.minute_on,a.minutes_played AS stats_minutes,a.came_on,s.name AS season,m.competition_name,m.competition_code,t.name,t.country,t.kind FROM match_players mp JOIN candidates cp ON mp.player_id=cp.id JOIN matches m USING(match_id) JOIN seasons s USING(season_id) JOIN teams t ON t.team_id=mp.team_id LEFT JOIN player_match_statistics a ON a.match_id=mp.match_id AND a.team_id=mp.team_id AND a.player_id=mp.player_id WHERE m.status='played' AND (mp.team_id=m.home_team_id OR mp.team_id=m.away_team_id) AND COALESCE(mp.minutes_played,a.minutes_played)>0 AND NOT EXISTS(SELECT 1 FROM match_players x WHERE x.match_id=mp.match_id AND x.player_id=mp.player_id AND x.team_id<>mp.team_id) AND (mp.started=1 OR mp.minute_on IS NOT NULL OR a.came_on=1)"""
clubcodes={'PL','ELC','LL','LL2','BL','BL2','L1','L2','SA','SB','CL','CLQ','EL','ELQ','ECL','ECLQ','USC'}
natcodes={'FRIENDLY','WC','WCQ','EURO','EUROQ','UNL','COPA','CONFED','AFCON','AFCONQ','ASIAN','ASIANQ','GOLD','CNL','OCEANIA_NATIONS_CUP'}
for r in c.execute(q):
 sid=r['player_id'];nm=r['name'];ct=r['country']
 if not ct or not ageok(EP[sid]['birth_date'],r['local_date']) or (r['stats_minutes'] is not None and r['stats_minutes']<=0):continue
 if r['kind']=='club':
  if r['competition_code'] not in clubcodes or reserve(nm) or suspect(nm) or len(teamnames[(clubkey(nm,ct),ct)])!=1:continue
 elif r['kind']=='nation':
  if r['competition_code'] not in natcodes or reserve(nm) or key(nm)!=key(ct):continue
 else:continue
 k=(r['team_id'],r['season_id']);ew[sid].setdefault(k,dict(source=C11,sourcePlayerId=sid,teamId=r['team_id'],club=nm,country=ct,kind=r['kind'],season=r['season'],date=r['local_date'],matchId=r['match_id'],minutes=r['mins'],competition=r['competition_code']))
print('11footy witnesses',sum(map(len,ew.values())),flush=True)
country_names={key(n):n for p in P.values() for n in p['internationalTeams'] if n and key(n) not in ('n/a','unknown','onbekend')}
def country(n):return country_names.get(key(n))
def tmids(pid):return {s[2:] for s in P[pid]['sourceIds'] if re.fullmatch(r'TM\d+',s)}
def in_clubs(pid,w):
 return {key(a) for a in P[pid]['clubs'] if eq(a,w['club'],w['country']) and not reserve(a) and not suspect(a)}
def dated(pid,w):
 y=int(w['date'][:4]);ss=w['season'];m=re.match(r'(\d{4})',str(ss))
 season=int(m[1]) if m else y
 return [dict(club=a,season=yr,source=url,appearance=actual) for a,yr,url,actual in dates[pid] if eq(a,w['club'],w['country']) and (yr==season or yr==y or yr+1==y)]
def corroboration(pid,tid):
 result=[]
 for a,yr,url,actual in dates[pid]:
  if not actual:continue
  # A transfer within one calendar year of independently recorded match season.
  for nm,y,clubid,direction,d in tr[tid]:
   if abs(yr-y)<=1 and eq(a,nm,country_of(clubid)) and not suspect(a):result.append(dict(club=a,season=yr,source=url,transferClubId=clubid,transferDate=d,direction=direction))
 return result
changes=[];held=[];resolved=[];used_ids=C.Counter();scope_matched=set()
for pid in sorted(set(T)|set(E)):
 p=P[pid];ts=T[pid];es=E[pid]
 # Wrong or alternative source identities: don't guess.
 if len(ts)>1 or len(es)>1:
  held.append(dict(id=pid,name=p['name'],reason='multiple source identities',tmIds=sorted(ts),elevenIds=sorted(es)));continue
 tid=next(iter(ts),None);sid=next(iter(es),None)
 t=tm.get(tid);e=EP.get(sid);tb=dob(t['date_of_birth']) if t else None;eb=e['birth_date'] if e else None
 if t and e and tb!=eb:
  held.append(dict(id=pid,name=p['name'],reason='conflicting birth dates',tmDate=tb,elevenDate=eb));continue
 if tid and tmids(pid) and tid not in tmids(pid):continue
 if tid and len(tmfm.get(tid,set())-{pid}):continue
 ww=list(tw[tid].values())+list(ew[sid].values())
 cw=[w for w in ww if w.get('kind')!='nation'];overlap=set().union(*(in_clubs(pid,w) for w in cw))
 ds=[d for w in cw for d in dated(pid,w)]
 dactual=[d for d in ds if d['appearance']]
 tx=corroboration(pid,tid) if tid else []
 xclubs={key(r['club']) for r in tx}
 stable=bool(tid and tid in tmids(pid))
 dual=bool(t and e and tb and tb==eb)
 wds=wd.get((pn(p['name']),tb or eb),set())
 # Exact full name and two separate known clubs with played appearances; or dated independent
 # archive overlap and DOB corroborated by two sources; or dated transfer+appearance archives at 2 different clubs.
 identity=(stable and bool(overlap)) or (len(overlap)>=2 and (dual or wds or dactual)) or (bool(overlap) and bool(dactual) and (dual or wds)) or (bool(overlap|xclubs) and len(overlap|xclubs)>=2 and bool(xclubs) and (dual or bool(dactual))) or (len(xclubs)>=2 and bool(tb)) or (bool(ds) and dual and bool(overlap) and not any(d['appearance'] for d in ds))
 if not identity:
  held.append(dict(id=pid,name=p['name'],reason='insufficient independent dated career identity evidence',tmId=tid,elevenId=sid,matchingClubs=sorted(overlap),datedTransferClubs=sorted(xclubs)));continue
 # Date/club evidence retained for audit. Reject unsupported nations and conflicting nationality evidence.
 scope_matched.add(pid)
 nations={country(w['country']) for w in ww if w.get('kind')=='nation'}-{None}
 citizenship=country(t['country_of_citizenship']) if t else None
 newcountry=set()
 if not p['internationalTeams']:
  if citizenship and (not nations or citizenship in nations):newcountry={citizenship}|nations
  elif nations and not citizenship:newcountry=nations
  elif nations and citizenship and citizenship not in nations:held.append(dict(id=pid,name=p['name'],reason='citizenship vs national representation mismatch',citizenship=citizenship,nations=sorted(nations)))
 # Only established unique club clues, keep literal existing spelling and avoid successor/reserve conflation.
 addclub={};addfirst={};proof=[]
 for w in cw:
  k=clubkey(w['club'],w['country']);old=in_clubs(pid,w)
  if len(old)>1:continue
  if old:
   target=known[pid][next(iter(old))]
  else:
   target=allclubs.get(k) or allclubs.get(key(w['club']))
  if not target or reserve(target) or suspect(target):continue
  tk=key(target)
  if tk not in known[pid]:addclub[tk]=target
  if tk not in senior[pid]:addfirst[tk]=target
  if tk in addfirst or tk in addclub:proof.append({**w,'target':target})
 
 if newcountry or addclub or addfirst:
  sources=sorted({w['source'] for w in proof}|({CTM} if citizenship and newcountry else set())|({C11} if nations and newcountry else set())|{v['source'] for v in ds+tx}|wds)
  changes.append(dict(id=pid,name=p['name'],clubs=sorted(addclub.values()),firstTeamClubs=sorted(addfirst.values()),internationalTeams=sorted(newcountry),sources=sources))
  resolved.append(dict(id=pid,name=p['name'],tmId=tid,elevenId=sid,birthDate=tb or eb,matchingClubs=sorted(overlap),datedArchiveEvidence=ds,transferIdentityEvidence=tx,independentBirthSources=sorted(wds),citizenship=citizenship,citizenshipSource=t['url'] if t and citizenship else None,nationalMatches=[w for w in ww if w.get('kind')=='nation' and country(w['country']) in newcountry],clubMatches=proof,change=changes[-1]))
  if tid:used_ids['TM:'+tid]+=1
  if sid:used_ids['11:'+str(sid)]+=1
assert all(v==1 for v in used_ids.values())
summary=dict(scope=len(scope),panini=sum(any('FM-PANINI-' in s for s in p['sourceIds']) for p in scope.values()),candidateProfiles=len(set(T)|set(E)),identityLinked=len(scope_matched),improved=len(changes),countries=sum(bool(x['internationalTeams']) for x in changes),newClubs=sum(len(x['clubs']) for x in changes),firstTeamClubs=sum(len(x['firstTeamClubs']) for x in changes),matchWitnesses=sum(len(x['clubMatches'])+len(x['nationalMatches']) for x in resolved),held=len(held),noCandidate=len(scope)-len(set(T)|set(E)),paniniImproved=sum(any('FM-PANINI-' in s for s in P[x['id']]['sourceIds']) for x in changes))
for n,v in [('changes',changes),('evidence',resolved),('held',held),('summary',summary),('scope',[{'id':pid,'name':p['name'],'status':'linked' if pid in scope_matched else 'candidate_held' if pid in T or pid in E else 'not_found_in_snapshot'} for pid,p in scope.items()])]:write(out/(n+'.json'),v)
print(json.dumps(summary,indent=2),flush=True)
