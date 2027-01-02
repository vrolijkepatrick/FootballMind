"""Resolve frozen foreign backlog records via unique Reep identifiers + exact DOB/name + played match evidence."""
import json,gzip,collections as C,pathlib as P,hashlib,unicodedata,re,sqlite3,csv,datetime
root=P.Path('FootballMind');data=root/'data/carrierecontrole'
B=json.load(open('round5/baseline-game.json')); players={p['id']:p for p in B['players']}
def j(p):return json.load(gzip.open(p,'rt') if str(p).endswith('.gz') else open(p))
def un(s):return re.sub(r'\\u([0-9a-fA-F]{4})',lambda m:chr(int(m[1],16)),str(s or ''))
def norm(s):return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFKD',un(s).casefold().translate(str.maketrans({'ı':'i','ø':'o','ł':'l','ð':'d','đ':'d','æ':'ae','œ':'oe'}))) if not unicodedata.combining(c))).strip()
def pn(s):return re.sub(r'[^a-z0-9]+',' ',norm(s)).strip()
def key(s):return B['clueAliases'].get(norm(s),norm(s))
def digest(r):return hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()[:20]
def date(s):return str(s or '')[:10]
def ageok(b,d):
 try:return 14<=(datetime.date.fromisoformat(d)-datetime.date.fromisoformat(b)).days/365.25<53
 except:return False
srcmap=C.defaultdict(set);names={}; labels=C.defaultdict(C.Counter)
for id,p in players.items():
 names[id]={pn(x) for x in [p['name'],*p['aliases']] if pn(x)}
 for s in p['sourceIds']:srcmap[s].add(id)
 for cl in p['clubs']:labels[key(cl)][cl]+=1
def srctm(t):return srcmap.get('TM'+str(t),set())
# Retain exact prior resolutions, including prior landcontrole. Never reopen them.
resolved_before=set()
for f in data.glob('achterstand-*-opgelost.json.gz'):
 for r in j(f):resolved_before.add((r['file'],str(r['index']),r['rowHash'],r['land']))
Q=[];qbyid=C.defaultdict(set);qbysid=C.defaultdict(set);qbyname=C.defaultdict(set);qbytm=C.defaultdict(set)
landnames={'England':'Engeland','France':'Frankrijk','Spain':'Spanje'}
files=[(land,fn) for land,fn in [('Engeland','engeland-openstaand.json.gz'),('Frankrijk','frankrijk-openstaand.json.gz'),('Spanje','spanje-openstaand.json.gz'),('Engeland','engeland-nonleague-wikidata-openstaand.json.gz'),('Frankrijk','frankrijk-wikidata-openstaand.json.gz'),('Spanje','spanje-wikidata-openstaand.json.gz'),('Spanje','spanje-tm-openstaand.json.gz')]]
def addq(land,fn,i,row,r):
 h=digest(row)
 if (fn,str(i),h,land) in resolved_before:return
 sid=r.get('sourcePlayerId',r.get('playerId')) if r.get('source')=='11footy' else None
 tids=set(str(t) for t in [r.get('TM'),r.get('tm'),r.get('tmId')]+r.get('tmCandidates',[])+r.get('candidateTMIds',[]) if t and str(t).isdigit())
 if fn=='spanje-tm-openstaand.json.gz':tids.add(str(r['sourcePlayerId']))
 fid=r.get('fmId') or r.get('id'); nm=r.get('name') or r.get('personLabel') or (players.get(fid) or {}).get('name')
 club=r.get('clubName') or r.get('clubLabel') or r.get('club')
 if club and club.startswith('http'):club=None
 period=r.get('season') or ([r.get('start'),r.get('end')] if r.get('start') or r.get('end') else None)
 z=dict(file=fn,index=i,rowHash=h,land=land,sid=sid,tids=sorted(tids),fid=fid,name=nm,club=club,period=period,birth=date(r.get('birthDate') or r.get('dob')),reason=r.get('reason') or r.get('status'),source=r.get('source') or ('Wikidata' if 'wikidata' in fn else 'TM'))
 k=len(Q);Q.append(z)
 if sid is not None:qbysid[int(sid)].add(k)
 if fid:qbyid[fid].add(k)
 if nm:qbyname[pn(nm)].add(k)
 for t in tids:qbytm[t].add(k)
for land,fn in files:
 d=j(data/fn)
 arr=d if isinstance(d,list) else d['rows']
 for i,row in enumerate(arr):addq(land,fn,i,row,row if isinstance(row,dict) else dict(zip(d['columns'],row)))
# Additional previous bulk queues still open; use exact source rows and original country-specific ledger key.
def country_league(v):
 v=norm(v);return next((l for pre,l in [('eng-','Engeland'),('fra-','Frankrijk'),('esp-','Spanje')] if v.startswith(pre)),{'premier league':'Engeland','efl championship':'Engeland','efl league one':'Engeland','efl league two':'Engeland','national league':'Engeland','ligue 1':'Frankrijk','ligue 2':'Frankrijk','la liga':'Spanje','spanish segunda division':'Spanje'}.get(v))
# Only process legacy rows whose recorded scope can be established exactly. 
for group in ('review','unmatchedSourcePlayers'):
 fn='bulk1-openstaand.json';d=j(data/fn)
 for i,r in enumerate(d.get(group,[])):
  if len(r.get('candidates',[]))!=1 or r['candidates'][0] not in players:continue
  # Only individually scoped club records, not broad rows with multiple clubs.
  if len(r.get('clubs',[]))!=1:continue
  addq('Engeland',fn,f'{group}:{i}',r,{'name':r.get('name'),'fmId':r['candidates'][0],'club':r['clubs'][0],'season':r.get('season'),'reason':r.get('reason'),'source':'legacy bulk1'})
# Read player registry and known ID crosswalk. Scope by exact name/date and stable ID rather than fuzzy names.
c=sqlite3.connect('sources/players.db'); c.row_factory=sqlite3.Row
elev={r['player_id']:dict(r) for r in c.execute('SELECT player_id,name,birth_date FROM players')}
bynd=C.defaultdict(set)
for sid,r in elev.items():
 if r['birth_date'] and r['name']:bynd[(pn(r['name']),r['birth_date'])].add(sid)
reep_wy=C.defaultdict(list);reep_nd=C.defaultdict(list)
# Register aliases for Reep candidate profiles only; name-only aliases never sufficient.
reepfile='sources/reep/data/people.csv'
for r in csv.DictReader(open(reepfile)):
 b=r['date_of_birth']
 if r['type']!='player' or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',b):continue
 ids=set()
 for k,pre in [('key_transfermarkt','TM'),('key_fotmob','FM-FOTMOB-')]:
  if r[k]:ids.update(srcmap.get(pre+r[k],set()))
 if len(ids)!=1:continue
 fid=next(iter(ids)); ns={pn(r['name']),pn(r['full_name'])}-{''}
 # Require canonical name exact to a registry name; do not silently link conflicting names.
 if not ns&names[fid]:continue
 rr={'id':fid,'reep_id':r['reep_id'],'qid':r['key_wikidata'],'tmId':r['key_transfermarkt'],'fotmobId':r['key_fotmob'],'wyscoutId':r['key_wyscout'],'birthDate':b,'names':sorted(ns),'source':'https://github.com/withqwerty/reep/tree/6cda9c0b89ecc1a314a032ab96749e9a039b9fcd'}
 if r['key_wyscout']:reep_wy[r['key_wyscout']].append(rr)
 for n in ns:reep_nd[(n,b)].append(rr)
# Map exact source team names, with conservative manually established unique club aliases in the named country.
# These keys are only evidence mapping; global game aliases remain untouched.
alias={
 'France':{
 'lille':'LOSC Lille','lille osc':'LOSC Lille','olympique lyonnais':'Olympique Lyon','lyon':'Olympique Lyon','nice':'OGC Nice','marseille':'Olympique Marseille','olympique marseille':'Olympique Marseille','psg':'Paris Saint-Germain','monaco':'AS Monaco','rennes':'Stade Rennais','stade rennais':'Stade Rennais','metz':'FC Metz','strasbourg':'RC Strasbourg Alsace','caen':'SM Caen','bordeaux':'Bordeaux','nantes':'FC Nantes','toulouse':'Toulouse','saint etienne':'Saint-Étienne','lens':'RC Lens','brest':'Stade Brestois 29','lorient':'FC Lorient','sochaux':'FC Sochaux','angers':'Angers SCO','amiens sc':'Amiens SC','sc amiens':'Amiens SC','nimes':'Nîmes Olympique','dijon fco':'Dijon FCO','dijon':'Dijon FCO','grenoble':'Grenoble Foot 38','sedan':'CS Sedan Ardennes','arles':'AC Arles-Avignon','evian thonon gaillard':'Évian Thonon Gaillard','bastia':'SC Bastia','valenciennes':'Valenciennes FC','montpellier':'Montpellier HSC','guingamp':'Guingamp','troyes':'Troyes','le mans':'Le Mans FC','boulogne':'US Boulogne','pau':'Pau FC','annecy':'FC Annecy','dunkerque':'USL Dunkerque'},
 'Spain':{'athletic club':'Athletic Bilbao','deportivo':'Deportivo La Coruña','deportivo la coruna':'Deportivo La Coruña','malaga':'Málaga CF','celta vigo':'Celta de Vigo','alaves':'Deportivo Alavés','deportivo alaves':'Deportivo Alavés','las palmas':'UD Las Palmas','leganes':'CD Leganés','eibar':'SD Eibar','hercules':'Hércules CF','cordoba':'Córdoba CF','ceuta':'AD Ceuta FC','burgos':'Burgos CF','castellon':'CD Castellón','xerez':'Xerez CD','numancia':'CD Numancia','mallorca':'RCD Mallorca','tarragona':'Gimnàstic de Tarragona','almeria':'UD Almería','cadiz':'Cádiz CF','tenerife':'CD Tenerife','elche':'Elche CF','huesca':'SD Huesca','mirandes':'CD Mirandés'},
 'England':{},'Wales':{},'Andorra':{}
}
# A source alias must resolve to an actually present canonical label. Additional ambiguous predecessor club names held.
blocked={'arles','evian thonon gaillard','ceuta','burgos','xerez','le mans','real sociedad ii','rc celta fortuna','bilbao athletic'}
def physical(s,country):
 n=pn(s)
 if country=='Wales':country='England'
 return key(alias.get(country,{}).get(n,s))
def variants(s,country):
 if pn(s) in blocked:return []
 t=physical(s,country);k=key(s);hits=[]
 for x in [t,k]:
  if x in labels and x not in hits:hits.append(x)
 # return labels for exact explicit mapped identity; keep separate labels distinct from physical additions.
 return [labels[x].most_common(1)[0][0] for x in hits]
def clubmatch(a,b,ct):
 return bool(a and b and pn(a) not in blocked and pn(b) not in blocked and (key(a)==key(b) or physical(a,ct)==physical(b,ct) or pn(a)==pn(b)))
def canonical(w,p):
 vs=variants(w['sourceClub'],w['country'])
 if not vs:return []
 # Existing synonyms from source club, using explicit alias mapping and exact key only.
 return [c for c in vs if not re.search(r'(?:\bunder\b|\breserv|\bjong\b|\bu\s?\d{2}\b|\bii\b|\bjuvenil\b|\bacadem)',norm(c))]
# Wyscout independently proves stable ID, DOB, exact full names and on-ball match for one side.
wyfacts=C.defaultdict(list);wyheld=C.Counter();wyscope=set()
for r in j('round5/wyscout/positive.json'):
 p=r['player'];wid=str(p['wyId']);birth=p['birthDate'];full={pn(' '.join([un(p['firstName']),un(p['lastName'])])),pn(' '.join([un(p['firstName']),un(p.get('middleName','')),un(p['lastName'])]))}-{''}
 rs=[x for x in reep_wy.get(wid,[]) if x['birthDate']==birth and set(x['names'])&full]
 if len({x['id'] for x in rs})!=1 or len(rs)!=1:wyheld['no unique corroborated Reep stable ID/DOB/name']+=1;continue
 x=rs[0];id=x['id'];w=r['witness'];a=w['first'];z=w['last']
 if not ageok(birth,a['matchDate']):continue
 proof={'kind':'wyscout','source':a['source'],'sourcePlayerId':int(wid),'birthDate':birth,'sourceClub':un(a['club']),'officialClub':un(a['officialClub']),'country':a['country'],'clubId':a['teamId'],'season':'2017/18','matchDate':a['matchDate'],'matchId':a['matchId'],'eventId':a['eventId'],'eventName':a['eventName'],'eventPeriod':a['eventPeriod'],'eventSecond':a['eventSecond'],'positiveMatchRows':w['count'],'lastWitness':{k:z[k] for k in ('matchId','matchDate','eventId','eventName','eventPeriod','eventSecond','source')},'identity':x,'profileName':sorted(full),'license':'CC BY 4.0','sourcePublication':'https://doi.org/10.1038/s41597-019-0247-7'}
 if canonical(proof,players[id]):wyfacts[id].append(proof)
# Candidates for 11footy are exact match of unique name and DOB, mapped to one explicit canonical source ID via Reep.
m11={};matchheld=C.Counter()
for sid,r in elev.items():
 b=r['birth_date'];nm=pn(r['name'])
 if not nm or not b:continue
 rs=reep_nd.get((nm,b),[])
 if len(rs)!=1:continue
 x=rs[0];id=x['id']
 if len(bynd[(nm,b)])!=1:matchheld['duplicate source exact name+date']+=1;continue
 scope=qbysid.get(sid,set())|qbyid.get(id,set())|qbytm.get(x['tmId'],set())|qbyname.get(nm,set())
 if not scope:continue
 m11[sid]=x
print('Queue records',len(Q), '11footy candidate IDs',len(m11),'Wyscout mapped unique',len(wyfacts), 'Wyscout held pairs',dict(wyheld),flush=True)
# scan six league databases once for all candidates. True played positive minutes and same-side match eligibility.
proofs=C.defaultdict(list);counts=C.Counter();coverage=[]
for f in sorted(P.Path('round5/11footy').glob('*.db')):
 c=sqlite3.connect(f);c.row_factory=sqlite3.Row;meta=c.execute('select * from format_version').fetchone();code=meta['scope'];country={'PL':'England','ELC':'England','L1':'France','L2':'France','LL':'Spain','LL2':'Spain'}[code]
 cov=c.execute("select min(local_date),max(local_date),count(*) from matches where status='played'").fetchone()
 coverage.append(dict(file=f.name,competitionCode=code,firstDate=cov[0],lastDate=cov[1],playedMatches=cov[2],dbSHA256=hashlib.sha256(f.read_bytes()).hexdigest()))
 teams={r['team_id']:dict(r) for r in c.execute("select team_id,name,country,kind from teams where kind='club'")}
 c.execute('CREATE TEMP TABLE candidate_players(player_id INTEGER PRIMARY KEY)')
 c.executemany('INSERT INTO candidate_players VALUES (?)',[(sid,) for sid in m11])
 q="""SELECT mp.player_id,mp.team_id,m.season_id,m.match_id,m.local_date,COALESCE(mp.minutes_played,a.minutes_played) AS minutes_played,mp.started,mp.minute_on,a.minutes_played AS stats_minutes,a.came_on,s.name AS season,m.competition_name,m.competition_code
 FROM match_players mp JOIN candidate_players cp ON mp.player_id=cp.player_id JOIN matches m USING(match_id) JOIN seasons s USING(season_id)
 LEFT JOIN player_match_statistics a ON a.match_id=mp.match_id AND a.team_id=mp.team_id AND a.player_id=mp.player_id
 WHERE m.status='played' AND (mp.team_id=m.home_team_id OR mp.team_id=m.away_team_id) AND COALESCE(mp.minutes_played,a.minutes_played)>0 AND NOT EXISTS(SELECT 1 FROM match_players x WHERE x.match_id=mp.match_id AND x.player_id=mp.player_id AND x.team_id<>mp.team_id)
 AND (mp.started=1 OR mp.minute_on IS NOT NULL OR a.came_on=1) AND m.competition_code=?"""
 groups={}
 for r in c.execute(q,(code,)):
  sid,ti=r['player_id'],r['team_id'];x=m11[sid];id=x['id'];m=teams.get(ti);b=x['birthDate'];ct=m['country'] if m else None
  if not m or not ct or (ct!=country and not (country=='England' and ct=='Wales') and not (country=='Spain' and ct=='Andorra')) or (r['stats_minutes'] is not None and r['stats_minutes']<=0) or not ageok(b,r['local_date']):continue
  w={'kind':'11footy','source':'https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10','sourcePlayerId':sid,'birthDate':b,'sourceClub':m['name'],'clubId':ti,'country':ct,'competition':r['competition_name'],'competitionCode':code,'season':r['season'],'matchDate':r['local_date'],'matchId':r['match_id'],'matchMinutes':r['minutes_played'],'started':bool(r['started']),'minuteOn':r['minute_on'],'cameOn':r['came_on'],'sameSideLineup':True,'identity':x,'license':'CC BY-NC 4.0'}
  if not canonical(w,players[id]):counts['unmapped/reserve/ambiguous match rows']+=1;continue
  sk=(id,sid,ti,r['season_id']);g=groups.setdefault(sk,{'first':w,'last':w,'count':0});g['count']+=1
  if w['matchDate']<g['first']['matchDate']:g['first']=w
  if w['matchDate']>g['last']['matchDate']:g['last']=w
  counts['positive 11footy match rows']+=1
 for g in groups.values():
  w=g['first'];w['positiveMatchRows']=g['count'];w['lastWitness']={k:g['last'][k] for k in ['matchDate','matchId','matchMinutes','started','minuteOn','cameOn']};proofs[w['identity']['id']].append(w)
 print(f.name,'unique player/team/season witnesses',len(groups),'match rows',sum(g['count'] for g in groups.values()),flush=True)
# Combine independent identity evidence from Wyscout and 11footy. Require a known career-club overlap; no solely name-match additions.
for id,ws in wyfacts.items():proofs[id].extend(ws)
verified={};holds=[]
for id,ws in proofs.items():
 p=players[id]
 anchor=[w for w in ws if any(clubmatch(w['sourceClub'],c,w['country']) for c in p['clubs'])]
 if not anchor:holds.append({'id':id,'name':p['name'],'reason':'no independently played existing club overlap','sourcePlayerIds':sorted({str(w['sourcePlayerId']) for w in ws})});continue
 # if Reep people IDs disagree within a canonical record, hold.
 if len({w['identity']['reep_id'] for w in ws})!=1:holds.append({'id':id,'name':p['name'],'reason':'multiple Reep people linked to canonical ID'});continue
 verified[id]={'witnesses':ws,'anchor':anchor[0]}
def compatible(z,w):
 per=z['period'];d=w['matchDate']
 if per is None:return True
 if isinstance(per,list):
  st,end=per
  if st and re.fullmatch(r'\d{4}-01-01.*',str(st)):st=str(st)[:4]+'-01-01'
  if end and re.fullmatch(r'\d{4}-01-01.*',str(end)):end=str(end)[:4]+'-12-31'
  return (not st or d>=date(st)) and (not end or d<=date(end))
 m=re.fullmatch(r'(\d{4})[-/](\d{2}|\d{4})',str(per))
 if m:
  y=int(m[1]);return f'{y}-07-01'<=d<=f'{y+1}-06-30'
 if re.fullmatch(r'\d{4}',str(per)):return d[:4]==str(per)
 return False
# Resolve original records with exact source player ID, fixed TM/canonical ID, or exact name + same club within dated Elvidge season.
resolved=[];scopeids=set();byid=C.defaultdict(set);byland=C.defaultdict(set);qclaims=C.defaultdict(dict)
for id,v in verified.items():
 ws=v['witnesses'];x=ws[0]['identity'];nms=names[id]|set(x['names']);scope=qbyid.get(id,set())|qbytm.get(x['tmId'],set())
 for w in ws:
  if w['kind']=='11footy':scope|=qbysid.get(w['sourcePlayerId'],set())
 for n in nms:scope|=qbyname.get(n,set())
 if not scope:continue
 scopeids.add(id)
 for k in scope:
  z=Q[k]
  if z['fid'] and z['fid']!=id:continue
  if z['tids'] and x['tmId'] not in z['tids']:continue
  if z['birth'] and z['birth']!=x['birthDate']:continue
  if z['name'] and pn(z['name']) not in nms:continue
  if z['sid'] is not None:
   # Exact source ID must itself be verified, not a homonymous player.
   mx=m11.get(int(z['sid']))
   if not mx or mx['id']!=id:continue
  elif not z['fid'] and not z['tids']:
   if not (z['name'] and z['club'] and z['period']):continue
  if z['club']:
   mx=[w for w in ws if clubmatch(w['sourceClub'],z['club'],w['country']) and compatible(z,w)]
   if not mx:continue
   w=mx[0];proof=[{'club':canonical(w,players[id])[0],'witnesses':[w]}];kind='clubConfirmed'
  else:
   if z['sid'] is None and not z['fid'] and not z['tids']:continue
   proof=[{'identityOnly':True,'witnesses':[v['anchor']]}];kind='identityConfirmedOnly'
  qclaims[k][id]={'file':z['file'],'index':z['index'],'rowHash':z['rowHash'],'land':z['land'],'id':id,'kind':kind,'proof':proof}
for k,claims in qclaims.items():
 if len(claims)!=1:continue
 r=next(iter(claims.values()));resolved.append(r);byland[r['land']].add(r['id']);byid[r['id']].add(r['land'])
# For each reliably identified player in unresolved scope, enrich all positive evidence from the three countries.
# Require linked exact queue row or stable source-ID queue membership with matching identity.
eligible=set(byid)
for id in scopeids:
 x=verified[id]['witnesses'][0]['identity']
 direct=qbyid.get(id,set())|qbytm.get(x['tmId'],set())
 for w in verified[id]['witnesses']:
  if w['kind']=='11footy':direct|=qbysid.get(w['sourcePlayerId'],set())
 if any((not Q[k]['fid'] or Q[k]['fid']==id) and (not Q[k]['tids'] or x['tmId'] in Q[k]['tids']) and (not Q[k]['name'] or pn(Q[k]['name']) in names[id]|set(x['names'])) and (not Q[k]['birth'] or Q[k]['birth']==x['birthDate']) for k in direct):
  eligible.add(id)
  for k in direct:
   z=Q[k]
   if (not z['fid'] or z['fid']==id) and (not z['tids'] or x['tmId'] in z['tids']) and (not z['name'] or pn(z['name']) in names[id]|set(x['names'])) and (not z['birth'] or z['birth']==x['birthDate']):byid[id].add(z['land'])
rows=[];newphys=0;aliases=0;first=0
for id in sorted(eligible):
 p=players[id];v=verified[id];ws=v['witnesses'];existing=set(map(key,p['clubs']));senior=set(map(key,p['firstTeamClubs']));changes={'clubs':[],'firstTeamClubs':[],'internationalTeams':[],'sources':[]};clubMatches=[]
 # Group source witnesses by distinct physical club, keep at most a first and last for proof plus second distinct source if present.
 groups=C.defaultdict(list)
 for w in ws:groups[(w['country'],physical(w['sourceClub'],w['country']))].append(w)
 for (ct,physicalKey),ww in groups.items():
  w=ww[0];targets=canonical(w,p)
  # If a verified source club is already present under a country-specific equivalent name, keep it confirmed as well.
  targets=list(dict.fromkeys(targets+[cl for cl in p['clubs'] if clubmatch(w['sourceClub'],cl,ct) and not re.search(r'(?:\bunder\b|\breserv|\bjong\b|\bu\s?\d{2}\b|\bii\b|\bjuvenil\b|\bacadem)',norm(cl))]))
  # Existing exact-key club plus explicitly mapped name are allowed. Never create an unmapped new club.
  currentPhysical=any(clubmatch(w['sourceClub'],cl,ct) for cl in p['clubs']+changes['clubs'])
  for cl in targets:
   k=key(cl)
   if k in senior:continue
   if k not in existing:
    changes['clubs'].append(cl);existing.add(k)
    if currentPhysical:aliases+=1
    else:newphys+=1;currentPhysical=True
   changes['firstTeamClubs'].append(cl);senior.add(k);first+=1
   sample=sorted(ww,key=lambda z:z['matchDate'])
   choice=[sample[0]]
   if len(sample)>1 and sample[-1]!=sample[0]:choice.append(sample[-1])
   other=next((x for x in sample if x['kind']!=choice[0]['kind']),None)
   if other and other not in choice:choice.append(other)
   clubMatches.append({'target':cl,'witnesses':choice,'identityAnchor':v['anchor'],'source':w['source'],'birthDate':w['birthDate'],'positiveMatchRows':sum(x['positiveMatchRows'] for x in ww)})
   changes['sources']+=list(dict.fromkeys([x['source'] for x in choice]+[v['anchor']['source'],w['identity']['source']]))
 if changes['clubs'] or changes['firstTeamClubs']:
  changes['sources']=list(dict.fromkeys(changes['sources']))
  rows.append({'id':id,'name':p['name'],'change':changes,'clubMatches':clubMatches,'nationalityEvidence':[],'scopes':sorted(byid[id])})
# Counts exclude previously resolved exact rows, count distinct source rows and unique players separately.
before=C.Counter((r['land'],r['file']) for r in Q);after=C.Counter((r['land'],r['file']) for r in resolved)
summary={'playerCountBefore':B['playerCount'],'playerCountAfter':B['playerCount'],'queueRowsBefore':len(Q),'queueRowsResolved':len(resolved),'queueRowsRemaining':len(Q)-len(resolved),'uniqueResolvedPlayers':len({r['id'] for r in resolved}),'verifiedUnique':len(eligible),'uniqueImproved':len(rows),'newPhysicalCareerClubs':newphys,'answerNameVariants':aliases,'firstTeamLinks':first,'newPlayers':0,'removedLinks':0,'identityOnlyRows':sum(r['kind']=='identityConfirmedOnly' for r in resolved),'clubConfirmedRows':sum(r['kind']=='clubConfirmed' for r in resolved),'source11footyCandidateIds':len(m11),'wyscoutMappedUnique':len(wyfacts),'verifiedBeforeScope':len(verified),'heldIdentityCount':len(holds),'sourceCounts':dict(counts),'coverage':coverage,'byFile':[{'land':l,'file':f,'before':n,'resolved':after[l,f],'after':n-after[l,f]} for (l,f),n in sorted(before.items())],'byCountry':{l:{'before':sum(n for (ll,f),n in before.items() if ll==l),'resolved':sum(n for (ll,f),n in after.items() if ll==l),'remaining':sum(n-after[ll,f] for (ll,f),n in before.items() if ll==l),'uniqueResolved':len(byland[l]),'changedPlayers':sum(l in r['scopes'] for r in rows)} for l in ['Engeland','Frankrijk','Spanje']}}
for f,d in [('applied-evidence',rows),('resolved',resolved),('held',holds),('summary',summary),('eligible',sorted(eligible))]:P.Path('round5/'+f+'.json').write_text(json.dumps(d,ensure_ascii=False))
print(json.dumps({k:v for k,v in summary.items() if k not in ('coverage','byFile')},indent=2,ensure_ascii=False),flush=True)
