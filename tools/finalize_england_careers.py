#!/usr/bin/env python3
"""Consolidate reviewed English evidence and independently recover safe German report rows.
Inputs: rebuilt baseline, bulk result directory, 11footy DB, TM zip, German report, Wikidata JSON, output directory.
Does not alter existing records; outputs correction append records and an audit trail.
"""
import collections as C, csv, gzip, hashlib, io, json, re, sqlite3, sys, unicodedata, zipfile
from pathlib import Path
base,bulk,eleven,tmzip,german,wd,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
def norm(s):return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFD',str(s).lower()) if unicodedata.category(c)!='Mn')).strip()
def pn(s):return norm(s).replace('’',"'")
def write(path,obj): (out/path).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n')
db=json.load(open(base));players={p['id']:p for p in db['players']};aliases=db['clueAliases'];
def key(s):return aliases.get(norm(s),norm(s))
# Equivalences only for this individually proven player's record, NOT global aliases.
# Generic short names are not globally merged because of possible distinct/successor clubs.
groups={
'Manchester United':['Man Utd','Manchester Utd','Manchester United FC'], 'Manchester City':['Man City','Manchester City FC'],
'Liverpool':['Liverpool FC'],'Arsenal':['Arsenal FC'],'Chelsea':['Chelsea FC'],'Aston Villa':['Aston Villa FC'],
'Everton':['Everton FC'], 'Southampton':['Southampton FC'],'Fulham':['Fulham FC'],'Burnley':['Burnley FC'],'Watford':['Watford FC'],
'Brentford':['Brentford FC'],'Reading':['Reading FC'],'Middlesbrough':['Middlesbrough FC'],'Sunderland':['Sunderland AFC'],
'West Bromwich Albion':['West Brom','West Bromwich','West Bromwich Albion FC','WBA'],
'Leicester City':['Leicester','Leicester City FC'],'Norwich City':['Norwich','Norwich City FC'],'Wolverhampton Wanderers':['Wolves','Wolverhampton','Wolverhampton Wanderers FC'],
'AFC Bournemouth':['Bournemouth','AFC Bournemouth FC'],'Swansea City':['Swansea','Swansea City AFC'],'Sheffield United':['Sheff Utd','Sheffield Utd.','Sheffield Utd','Sheffield United FC'],
'Sheffield Wednesday':['Sheff Wed','Sheffield Weds','Sheffield Weds.','Sheffield Wednesday FC'],'Cardiff City':['Cardiff','Cardiff City FC'],'Wigan Athletic':['Wigan','Wigan Athletic FC'],
'Nottingham Forest':['Forest','Nottm Forest','Nottingham','Nottingham Forest FC'],'Leeds United':['Leeds','Leeds United FC'],'Queens Park Rangers':['QPR','Queens Park Rangers FC'],
'Huddersfield Town':['Huddersfield','Huddersfield Town AFC'],'Bolton Wanderers':['Bolton','Bolton Wanderers FC'],'Birmingham City':['Birmingham','Birmingham City FC'],
'Blackburn Rovers':['Blackburn','Blackburn Rovers FC'],'Ipswich Town':['Ipswich','Ipswich Town FC'],'Luton Town':['Luton','Luton Town FC'],
'Charlton Athletic':['Charlton','Charlton Athletic FC'],'Hull City':['Hull','Hull City AFC'],'Newcastle United':['Newcastle','Newcastle United FC'],
'West Ham United':['West Ham','West Ham United FC'],'Derby County':['Derby','Derby County FC'],'Stoke City':['Stoke','Stoke City FC'],'Coventry City':['Coventry','Coventry City FC'],
'Bristol City':['Bristol City FC'],'Bristol Rovers':['Bristol Rovers FC'],'Preston North End':['Preston','Preston North End FC'],
'Millwall':['Millwall FC'],'Plymouth Argyle':['Plymouth','Plymouth Argyle FC'],'Oxford United':['Oxford Utd','Oxford Utd.','Oxford United FC'],
'Brighton & Hove Albion':['Brighton','Brighton and Hove Albion'],'Crystal Palace':['Crystal Palace FC'],'Tottenham Hotspur':['Tottenham','Spurs','Tottenham Hotspur FC'],
'Barnet':['Barnet FC'],'Barnsley':['Barnsley FC'],'Blackpool':['Blackpool FC'],'Bradford City':['Bradford City FC'],
'Cambridge United':['Cambridge Utd.','Cambridge Utd','Cambridge United FC'],'Colchester United':['Colchester Utd.','Colchester Utd','Colchester United FC'],
'Crewe Alexandra':['Crewe','Crewe Alexandra FC'],'Tranmere Rovers':['Tranmere','Tranmere Rovers FC'],'Grimsby Town':['Grimsby','Grimsby Town FC'],
'Lincoln City':['Lincoln','Lincoln City FC'],'Mansfield Town':['Mansfield','Mansfield Town FC'],'Swindon Town':['Swindon','Swindon Town FC'],
'Leyton Orient':['Leyton Orient FC'],'Chesterfield':['Chesterfield FC'],'Carlisle United':['Carlisle Utd.','Carlisle','Carlisle United FC'],
'Burton Albion':['Burton','Burton Albion FC'],'Barrow':['Barrow AFC'],'Bury':['Bury FC'],'Southend United':['Southend','Southend United FC'],'York City':['York','York City FC'],
'Wrexham':['Wrexham AFC'],'Newport County':['Newport Co','Newport County AFC'],'Notts County':['Notts Co','Notts County FC'],
'Port Vale':['Port Vale FC'],'Portsmouth':['Portsmouth FC'],'Rochdale':['Rochdale AFC'],'Yeovil Town':['Yeovil','Yeovil Town FC'],'Walsall':['Walsall FC'],
'Gillingham':['Gillingham FC'],'Exeter City':['Exeter','Exeter City FC'],'Harrogate Town':['Harrogate','Harrogate Town AFC'],'Crawley Town':['Crawley','Crawley Town FC'],
'Boreham Wood':['Boreham W','Boreham Wood FC'],'Boston United':['Boston Utd','Boston Utd.','Boston United FC'],
'Maidenhead United':['Maidenhead Utd.','Maidenhead Utd','Maidenhead United FC'], 'Bradford (Park Avenue)':['Bradford PA','Bradford Park Avenue','Bradford (Park Avenue) AFC'],
'Braintree Town':['Braintree','Braintree Town FC'],'Forest Green Rovers':['Forest Green','Forest Green Rovers FC'],'Gainsborough Trinity':['Gainsborough','Gainsborough Trinity FC'],
'AFC Fylde':['Fylde'],'Dartford':['Dartford FC'],'Stockport County':['Stockport','Stockport County FC'],'Macclesfield Town':['Macclesfield'],
'FC Halifax Town':['FC Halifax Town FC'],'Tamworth':['Tamworth FC'],'Gateshead':['Gateshead FC'],'Darlington':['Darlington FC','Darlington 1883'],
'Lille OSC':['Lille','LOSC Lille'],'Athletic Bilbao':['Athletic Club','Athletic Club Bilbao'],'SC Braga':['Braga','Sporting Braga'],'BSC Young Boys':['Young Boys'],
}
# Source spellings whose canonical answer should be the full target, for this evidenced record only.
canon={norm(t):t for t in groups}
for t,vs in groups.items():
 for v in vs:canon[norm(v)]=t
def canonical_evidence(s):return canon.get(norm(s),s)
def alias_key(s):return key(canonical_evidence(s))
raw=json.load(open(bulk/'evidence.json')); bulk_summary=json.load(open(bulk/'summary.json')); pending=[]; consolidated={}; known_name_repairs=set(); new_players=[]
# Keep data per source club; use a single canonical answer spelling without changing any prior aliases globally.
def add(pid,name,club,evidence,origin):
 c=canonical_evidence(club); k=key(c); p=players.get(pid)
 if p:
  old={key(x) for x in p['clubs']}; senior={key(x) for x in p['firstTeamClubs']}; alt={alias_key(x) for x in p['clubs']}
  if k in senior:return
  new=k not in old; kind='newCareerClub' if new and k not in alt else 'answerNameRepair' if new else 'seniorOnly'
 else:kind='newPlayerClub';new=True
 obj=consolidated.setdefault(pid,{'id':pid,'name':name,'clubs':{}})
 entry=obj['clubs'].setdefault(k,{'club':c,'kind':kind,'newClub':new,'evidence':[],'origins':[]})
 if origin not in entry['origins']:entry['origins'].append(origin)
 for e in evidence:
  if e not in entry['evidence'] and (len(entry['evidence'])<5 or origin=='Germany independent verification'):entry['evidence'].append(e)
for r in raw:
 for e in r['changes']:add(r['id'],r['name'],e['club'],e['evidence'],'England bulk')
# A source with no actual appearance reference is review-only. A small subset of independently
# checked club archives and soccerbase rows is explicitly recorded here (not inferred from P54).
# IDs for existing records confirmed with TM & Wikidata DOB/name. New IDs uniquely assigned from Soccerbase.
manual=[
('TM131758','Jesse Joronen','Maidenhead United','2012/13','Conference South (N/S in source)',8,'https://fck.dk/en/player/jesse-joronen','official club career statistics, league appearances'),
('TM131758','Jesse Joronen','Stevenage','2015/16','League Two / cups',11,'https://www.stevenagefootballarchive.co.uk/player.php?id=399','club archive total'),
('TM131758','Jesse Joronen','Accrington Stanley','2014/15','League Two',4,'https://fck.dk/en/player/jesse-joronen','official club career statistics'),
('TM690210','Alex Hurst','Bradford (Park Avenue)','2018/19, 2019/20','National League North (N/S in source)',57,'https://www.livesoccertv.com/player/a-hurst/380408/','25 and 32 league appearances'),
('TM690210','Alex Hurst','York City','2022/23','National League',33,'https://www.livesoccertv.com/player/a-hurst/380408/','league appearances'),
('TM690210','Alex Hurst','Port Vale','2020/21','League Two',20,'https://www.livesoccertv.com/player/a-hurst/380408/','league appearances'),
('TM362347','Akil Wright','AFC Fylde','2015/16','National League North',3,'https://www.rosscountyfootballclub.co.uk/u/general/SA-December-2024-1_compressed.pdf','official club profile positive apps, loan'),
('TM362347','Akil Wright','Barrow','2016/17','National League',24,'https://www.soccerbase.com/players/player.sd?player_id=82229','12 starting + 12 substitute league appearances'),
('TM362347','Akil Wright','Wrexham','2017–2020','National League',88,'https://www.soccerbase.com/players/player.sd?player_id=82229','67 starting + 21 substitute league appearances'),
('TM362347','Akil Wright','Stockport County','2022–2024','EFL League Two',64,'https://www.soccerbase.com/players/player.sd?player_id=82229','50 starting + 14 substitute league appearances'),
('TM646766','Sam Sanders','Boston United','2022/23','National League North',1,'https://www.fotmob.com/en-GB/matches/bradford-pa-vs-boston-united/1uefs3','2023-03-18 starting lineup; one verified match'),
('TM292139','Sammie Szmodics','Braintree Town','2015/16','National League',3,'https://www.coludata.co.uk/player/sammiszmodics','club archive loan appearances'),
('TM38083','Gavin Gunning','Forest Green Rovers','2017/18, 2018/19','League Two',63,'https://fbref.com/en/players/815ee2b3/','positive league appearances in two seasons'),
('TM242632','Glen Kamara','Southend United','2015/16','League One',6,'https://www.sufcdb.net/players/1019','club archive loan appearances'),
('TM242632','Glen Kamara','Arsenal','2015/16','League Cup',1,'https://www.11v11.com/players/glen-kamara-248267/','League Cup first-team debut'),
('TM242632','Glen Kamara','Colchester United','2016/17','League Two',4,'https://www.11v11.com/players/glen-kamara-248267/','league appearances'),
('TM251912','Semi Ajayi','Dartford','2012/13','Conference National',1,'https://www.londonbaggies.com/wp-content/uploads/baggie-shorts-issue-17.pdf','professional debut on loan'),
('TM624944','Anthony Greaves','Gainsborough Trinity','2020/21','Northern Premier League',1,'https://t.gainsboroughtrinity.com/news/match-reports/435-gainsborough-trinity-2-hyde-united-0','AJ Greaves started, official club match report'),
]
# Three distinct IDs are not inferred from a name alone: the official club profile
# and Soccerbase profile share name and birth date. Add only known positive appearances.
# No youth team inferred from the biography.
new=[('FM-SOCCERBASE-55921','Scott Barrow','1988-10-19','https://www.soccerbase.com/players/player.sd?player_id=55921','https://darlingtonfc.co.uk/player/scott-barrow',[
('Port Talbot Town','before 2010','Welsh Premier League',100),('Tamworth','2010–2013','Conference',10),('Macclesfield Town','2014/15','Conference',38),('Newport County','2015/16','League Two',34),('Gateshead','2017–2020','National League / North',68),('York City','2020–2024','National League North',1),('Darlington','2023/24–2025/26','National League North',110)]),
('FM-SOCCERBASE-59899','Adriano Moke','1990-01-11','https://www.soccerbase.com/players/player.sd?player_id=59899','https://darlingtonfc.co.uk/player/adriano-moke',[
('Darlington','2022–2024','National League North',3),('York City','2016–2020','National League',31),('Boreham Wood','2016','National League',9),('Macclesfield Town','2013–2015','Conference',39),('Tamworth','2012','Conference',9),('Cambridge United','2012/13','Conference',12)])]
for pid,name,dob,s1,s2,clubs in new:
 assert pid not in players and not any(pn(name)==pn(x) for p in players.values() for x in [p['name'],*p.get('aliases',[])])
 new_players.append(pid)
 for club,season,competition,apps in clubs:add(pid,name,club,[{'source':s1,'corroboratingSource':s2,'birthDate':dob,'season':season,'competition':competition,'positiveAppearances':apps,'note':'reported club/league appearances; not necessarily career total'}],'Nonleague individually verified')
# Additional Wrexham club archive independently proves Moke first-team appearances.
add('FM-SOCCERBASE-59899','Adriano Moke','Wrexham',[{'source':'https://www.wrexhamafcarchive.co.uk/player.php?id=157','season':'2015/16','competition':'National League','positiveAppearances':34,'note':'28 starts + 6 substitutions, Wrexham club archive'}],'Nonleague individually verified')
for pid,name,club,season,competition,apps,source,note in manual:
 if pid not in players or pn(players[pid]['name'])!=pn(name):pending.append({'type':'manualIdentity','id':pid,'name':name});continue
 add(pid,name,club,[{'source':source,'season':season,'competition':competition,'positiveAppearances':apps,'note':note}],'Nonleague individually verified')
# Previously unmerged German evidence report: never trust Team in the German goals CSV
# without independent source validation. The report actually proposed opponents as clubs.
# Require exact TM id, name and birth date against 11footy, then an actual match for exact club.
z=zipfile.ZipFile(tmzip); tm={r['player_id']:r for r in csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=z.open('players.csv.gz')),encoding='utf-8'))};
c=sqlite3.connect(eleven);c.row_factory=sqlite3.Row
p11=C.defaultdict(list)
for r in c.execute('SELECT player_id,name,birth_date FROM players'):
 if r['birth_date']:p11[(pn(r['name']),r['birth_date'])].append(r['player_id'])
german_data=json.load(open(german));g_candidates={}; g_report=[]
for r in german_data['changes']:
 pid=r['id'];p=players.get(pid); tids=[s[2:] for s in p['sourceIds'] if re.fullmatch(r'TM\d+',s)] if p else []
 tid=tids[0] if len(tids)==1 else None; prof=tm.get(tid,{}); dob=prof.get('date_of_birth','')[:10]; ss=p11.get((pn(prof.get('name','')),dob),[])
 # exact source identity, not merely a name shared by a different report player.
 if len(ss)==1 and p and pn(prof['name']) in {pn(p['name']),*(pn(n) for n in p.get('aliases',[]))}:
  g_candidates[ss[0]]=(pid,tid,r)
 else:
  for v in r['changes']:g_report.append({'id':pid,'name':r['name'],'club':v['club'],'status':'held; no independent ID+DOB match','newClub':v['newClub']})
print('German identities eligible',len(g_candidates),flush=True)
valid={};q='''SELECT a.player_id,t.name AS club,t.team_id,m.match_id,m.local_date,a.minutes_played,m.competition_name FROM player_match_statistics a JOIN matches m USING(match_id) JOIN match_players mp ON mp.match_id=a.match_id AND mp.team_id=a.team_id AND mp.player_id=a.player_id JOIN teams t ON a.team_id=t.team_id WHERE t.country='Germany' AND t.kind='club' AND m.status='played' AND (a.team_id=m.home_team_id OR a.team_id=m.away_team_id) AND a.minutes_played>0 AND (mp.started=1 OR mp.minute_on IS NOT NULL OR a.came_on=1)'''
# specific variants, no ambiguous successor clubs.
gmap={'bayern munich':'bayern munchen','borussia monchengladbach':'borussia monchengladbach','fc cologne':'1. fc koln','fc koln':'1. fc koln','mainz 05':'1.fsv mainz 05','kaiserslautern':'1. fc kaiserslautern','nurnberg':'1.fc nuremberg','nuremberg':'1.fc nuremberg','fcn':'1.fc nuremberg','greuther furth':'spvgg greuther furth','dusseldorf':'fortuna dusseldorf','augsburg':'fc augsburg','frankfurt':'eintracht frankfurt','freiburg':'sc freiburg','hamburg':'hamburger sv','stuttgart':'vfb stuttgart','bochum':'vfl bochum','darmstadt':'sv darmstadt 98','wolfsburg':'vfl wolfsburg','hoffenheim':'tsg hoffenheim','paderborn':'sc paderborn 07'}
def gkey(x):return gmap.get(key(x),key(x))
for r in c.execute(q):
 if r['player_id'] in g_candidates:valid.setdefault((r['player_id'],gkey(r['club'])),dict(r))
for sid,(pid,tid,r) in g_candidates.items():
 for v in r['changes']:
  w=valid.get((sid,gkey(v['club'])))
  if not w:g_report.append({'id':pid,'name':r['name'],'club':v['club'],'status':'held; no independent positive match for this club','newClub':v['newClub']});continue
  e={'source':'https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10','tmId':tid,'sourcePlayerId':sid,'sourceClub':w['club'],'teamId':w['team_id'],'matchId':w['match_id'],'matchDate':w['local_date'],'matchMinutes':w['minutes_played'],'competition':w['competition_name'],'previousGermanReport':'https://github.com/vrolijkepatrick/FootballMind/blob/b8e8ca926b4f5b380934099bb574dedcf7f85340/data/carrierecontrole/duitsland-2026-12-30.json'}
  add(pid,r['name'],v['club'],[e],'Germany independent verification');g_report.append({'id':pid,'name':r['name'],'club':v['club'],'status':'independently verified','newClub':v['newClub'],'matchId':w['match_id']})
# Save Wikidata statement queue compactly; P54+P1350 is not accepted unless independently verified.
wrows=json.load(open(wd))['results']['bindings']; wstat={}
for r in wrows:
 vals={k:v['value'] for k,v in r.items()};sid=vals['stmt']; obj=wstat.setdefault(sid,{k:vals.get(k) for k in ('person','personLabel','dob','tm','club','clubLabel','apps','start','end')});
 if vals.get('refURL'):obj.setdefault('refs',[]).append(vals['refURL'])
manualkeys={(p,alias_key(club)) for p,_,club,*_ in manual};wreview=[];wmatch=set()
for sid,r in wstat.items():
 pid='TM'+r['tm'];p=players.get(pid);namecheck=bool(p and pn(r['personLabel']) in {pn(p['name']),*(pn(n) for n in p.get('aliases',[]))});prof=tm.get(r['tm'],{});dobcheck=bool(prof and prof.get('date_of_birth','')[:10]==r['dob'][:10]);
 if namecheck and dobcheck:wmatch.add(pid)
 wreview.append([sid.rsplit('/',1)[-1],r['tm'],r['personLabel'],r['club'].rsplit('/',1)[-1],r['clubLabel'],r['apps'],r['start'],r['end'],r.get('refs',[]),'identity corroborated; independent match evidence needed' if namecheck and dobcheck else 'identity not established in FootballMind'])
# Consolidate into existing correction schema. No overwrite of old source fields.
records=[];detail=[];counts=C.Counter();scope=C.defaultdict(C.Counter)
for pid,d in sorted(consolidated.items()):
 es=list(d['clubs'].values()); clubs=[e['club'] for e in es if e['newClub']];sen=[e['club'] for e in es];sources=sorted({v for e in es for ev in e['evidence'] for v in [ev['source'],ev.get('corroboratingSource')] if v})
 rec={'id':pid,'name':d['name'],'clubs':clubs,'firstTeamClubs':sen,'sources':sources}
 if pid in new_players:rec.update({'verifiedSeparateIdentity':True,'identityKey':pid,'aliases':[],'internationalTeams':[],'awards':[],'competitions':[]})
 records.append(rec);detail.append({'id':pid,'name':d['name'],'changes':es})
 for e in es:
  counts[e['kind']]+=1
  for o in e['origins']:scope[o][e['kind']]+=1
summary={'before':len(players),'expectedAfter':len(players)+len(new_players),'changedExistingPlayers':sum(p not in new_players for p in consolidated),'newPlayers':len(new_players),'newPlayerIds':new_players,'records':len(records),'newAnswerLinks':counts['newCareerClub']+counts['answerNameRepair']+counts['newPlayerClub'],'trulyNewCareerClubLinksExistingPlayers':counts['newCareerClub'],'answerNameRepairs':counts['answerNameRepair'],'newPlayerClubLinks':counts['newPlayerClub'],'seniorOnly':counts['seniorOnly'],'firstTeamFlags':sum(counts.values()),'scopes':{k:dict(v) for k,v in scope.items()},'germanReview':dict(C.Counter(x['status'] for x in g_report)),'germanVerifiedNewReportLinks':sum(r['newClub'] and r['status']=='independently verified' for r in g_report),'wikidataSourceStatements':len(wstat),'wikidataSourceUniquePersons':len({r['person'] for r in wstat.values()}),'wikidataUniqueIdentityMatches':len(wmatch),'wikidataReferenceURLs':sum(bool(r.get('refs')) for r in wstat.values()),'individualManualCases':len(manual),'pendingManualIdentity':pending,'changedIds':sorted(consolidated),'bulk':{k:v for k,v in bulk_summary.items() if k!='matchedIds'}}
write('records.json',records);write('evidence.json',detail);write('germany-review.json',g_report);write('wikidata-review.json',{'columns':['statementId','TM','name','clubQid','clubName','appearances','start','end','referenceURLs','status'],'rows':wreview});write('summary.json',summary);print({k:v for k,v in summary.items() if k not in ('changedIds','bulk')},flush=True)
