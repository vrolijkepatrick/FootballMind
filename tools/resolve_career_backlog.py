#!/usr/bin/env python3
"""Resolve retained review queues against dated played-match witnesses, not transfers alone.
Usage: python tools/resolve_career_backlog.py BASE_GAME TM_ZIP ELEVEN_DB OUT
Run from repo root. Preserve source queues; output row-index/hash ledger + source-specific evidence.
"""
import ast,difflib,collections as C,csv,gzip,hashlib,io,json,re,sqlite3,sys,unicodedata,zipfile
from pathlib import Path
from functools import lru_cache
base,tmzip,elev,out=map(Path,sys.argv[1:5]);out.mkdir(parents=True,exist_ok=True)
QUEUE_ONLY=len(sys.argv)>5 and sys.argv[5]=='--queue-only'
HIST=Path(sys.argv[5]) if len(sys.argv)>5 and not QUEUE_ONLY else None
DATA=Path('data/carrierecontrole')
C11='https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10'
CTM='https://github.com/dcaribou/transfermarkt-datasets'
WD='https://www.wikidata.org/'
@lru_cache(maxsize=200000)
def norm(s):
 return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFKD',str(s or '').casefold().translate(str.maketrans({'ı':'i','ø':'o','ł':'l','ð':'d','đ':'d','æ':'ae','œ':'oe'}))) if not unicodedata.combining(c))).strip()
@lru_cache(maxsize=200000)
def pn(s):return re.sub(r'\s+',' ',re.sub(r'[^\w]+',' ',norm(re.sub(r'\s*\(\d+\)$','',str(s or ''))))).strip()
@lru_cache(maxsize=200000)
def compact(s):return pn(s).replace(' ','')
@lru_cache(maxsize=200000)
def tokens(s):return tuple(sorted(pn(s).split()))
def clean(s):return str(s or '').strip()
def jsonread(p):return json.load((gzip.open if str(p).endswith('.gz') else open)(p,'rt'))
def write(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,separators=(',',':'))+'\n')
def hashrow(r):return hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()[:20]
def dob(s):return str(s or '')[:10]
def ageok(b,d):
 try:return 14<=int(d[:4])-int(b[:4])<=46 and d>=b
 except:return False
@lru_cache(maxsize=200000)
def reserve(s):
 return bool(re.search(r'\b(?:u\s*\d{1,2}|under\s*\d{1,2}|youth|reserves?|reserve team|academy|jugend|primavera|ii|iii|jong|juvenil|cantera|amateur|amateurs|sub\s*\d{1,2}|espoirs|jeugd)\b|\s+[Bb]$|\s+2$|castilla|fortuna|bar[çc]a atl[eèé]tic|sevilla atl[eèé]tico|next gen|young boys ii',norm(s),re.I))
@lru_cache(maxsize=200000)
def suspect(s):
 return bool(re.search(r'\b(?:wimbledon|macclesfield|chester(?: city)?|darlington|halifax|hereford|molenbeek|belenenses|evian|thonon|reus|xerez|extremadura|logrones|salamanca|ourense|lleida|lorca|badalona|ceuta|karpaty|dnipro|metalist|chornomorets|arsenal kyiv|nistru|tavriya|anji|an[sz]hi|dnepr|dnipro|fc moscow|fakel|rostov|krasnodar 2)\b',norm(s)))
@lru_cache(maxsize=200000)
def affix(s):
 t=pn(s).split(); aff={'fc','cf','sc','ac','afc','fk','sk','sv','tsv','vfb','vfl','spvgg','ks','rc','cd','ud','as','us','af','kv','ce','ue','ad','if','bk','ik','sad','s','a','d'}
 while len(t)>1 and t[0] in aff:t=t[1:]
 while len(t)>1 and t[-1] in aff:t=t[:-1]
 return ' '.join(t)
db=jsonread(base);P={p['id']:p for p in db['players']};aliases=db['clueAliases']
@lru_cache(maxsize=200000)
def key(s):
 def engine_norm(x):return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFD',str(x or '')) if not ('\u0300'<=c<='\u036f')).lower()).strip()
 k=engine_norm(s);seen=set()
 while k in aliases and k not in seen:seen.add(k);k=engine_norm(aliases[k])
 return k
def extract(file,var):
 tree=ast.parse(Path(file).read_text());return next(ast.literal_eval(a.value) for a in tree.body if isinstance(a,ast.Assign) and any(isinstance(t,ast.Name) and t.id==var for t in a.targets))
groups={}
for country,file,var in [('France','tools/verify_france_careers.py','G'),('Spain','tools/verify_spain_careers.py','G'),('England','tools/finalize_england_careers.py','groups')]:
 try:
  g=extract(file,var);groups[country]={norm(v):k for k,vs in g.items() for v in [k,*vs]}
 except Exception:groups[country]={}
# Reviewed full aliases, scoped to the source country. Never map reserved/successor clubs.
@lru_cache(maxsize=200000)
def clubkey(s,country=''):
 return key(groups.get(country,{}).get(norm(s),s))
@lru_cache(maxsize=200000)
def eqvariants(s,country=''):
 return {key(s),clubkey(s,country)}
@lru_cache(maxsize=200000)
def eq(a,b,country=''):
 return bool(eqvariants(a,country)&eqvariants(b,country))
known={pid:{key(c):c for c in p['clubs']} for pid,p in P.items()}
senior={pid:{key(c):c for c in p['firstTeamClubs']} for pid,p in P.items()}
known_aff={pid:{affix(c) for c in p['clubs'] if not suspect(c) and not reserve(c)} for pid,p in P.items()}
allclubs={key(c):c for p in P.values() for c in p['clubs']}
tmfm=C.defaultdict(set);f_names=C.defaultdict(set);f_comp=C.defaultdict(set);f_tokens=C.defaultdict(set)
for pid,p in P.items():
 for sid in p['sourceIds']:
  if re.fullmatch(r'TM\d+',sid):tmfm[sid[2:]].add(pid)
 for a in [p['name'],*p.get('aliases',[])]:
  f_names[pn(a)].add(pid);f_comp[compact(a)].add(pid);f_tokens[tokens(a)].add(pid)
f_last=C.defaultdict(set)
for n in f_names:
 if n:f_last[(n.split()[-1],n[0])].add(n)
def fmatch(n):
 return f_names[pn(n)]|f_comp[compact(n)]|f_tokens[tokens(n)]
z=zipfile.ZipFile(tmzip)
def rows(n):return csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=z.open(n+'.csv.gz')),encoding='utf-8'))
tm={r['player_id']:r for r in rows('players')};co={r['competition_id']:r for r in rows('competitions')};clubs={r['club_id']:r for r in rows('clubs')}
tm_names=C.defaultdict(set);tm_dob=C.defaultdict(set)
for tid,r in tm.items():
 for n in {pn(r['name']),pn(' '.join([r['first_name'],r['last_name']]))}:
  if n:tm_names[n].add(tid);tm_dob[(n,dob(r['date_of_birth']))].add(tid)
  if n:tm_dob[(compact(n),dob(r['date_of_birth']))].add(tid)
COUNTRIES={'Netherlands','Germany','England','Wales','France','Spain'}
CN={'Netherlands':'Nederland','Germany':'Duitsland','England':'Engeland','Wales':'Engeland','France':'Frankrijk','Spain':'Spanje'}
def codecountry(code):return co.get(code,{}).get('country_name','')
def country_of(clubid):return codecountry(clubs.get(clubid,{}).get('domestic_competition_id',''))
def country_league(name):
 s=norm(name)
 prefixes={'eng-':'Engeland','ger-':'Duitsland','deu-':'Duitsland','fra-':'Frankrijk','esp-':'Spanje','ned-':'Nederland','nld-':'Nederland'}
 for prefix,c in prefixes.items():
  if s.startswith(prefix):return c
 exact={'premier league':'Engeland','efl championship':'Engeland','efl league one':'Engeland','efl league two':'Engeland','national league':'Engeland','eredivisie':'Nederland','eerste divisie':'Nederland','bundesliga':'Duitsland','2. bundesliga':'Duitsland','german bundesliga':'Duitsland','german 2. bundesliga':'Duitsland','ligue 1':'Frankrijk','ligue 2':'Frankrijk','la liga':'Spanje','spanish segunda división':'Spanje','spanish segunda division':'Spanje'}
 return exact.get(s)
# The frozen original records remain in GitHub; every resolution carries path + row index + digest.
completed=set()
for old in DATA.glob('achterstand-*-opgelost.json.gz'):
 for x in jsonread(old): completed.add((x['file'],str(x['index']),x['rowHash'],x['land']))
Q=[];files=C.Counter();scope_ids=C.defaultdict(set);source_ids=C.defaultdict(set);source_tid=C.defaultdict(set);source_name=C.defaultdict(set)
def qadd(file,index,row,land,**k):
 if not land:return
 q={'file':file,'index':index,'rowHash':hashrow(row),'land':land,**k}
 if (file,str(index),q['rowHash'],land) in completed:return
 Q.append(q);files[(land,file)]+=1
 for pid in k.get('pids',[]):
  if pid in P:scope_ids[pid].add(land)
 for sid in k.get('sids',[]):source_ids[int(sid)].add(land)
 for tid in k.get('tids',[]):source_tid[str(tid)].add(land)
 if k.get('name'):source_name[pn(k['name'])].add(land)
def file(n):return jsonread(DATA/n)
for land,n in [('Engeland','engeland-openstaand.json.gz'),('Frankrijk','frankrijk-openstaand.json.gz'),('Spanje','spanje-openstaand.json.gz')]:
 for i,r in enumerate(file(n)):
  ids=[r['fmId']] if r.get('fmId') else []
  sid=r.get('sourcePlayerId',r.get('playerId'))
  tids=[str(x) for x in ([r['tmId']] if r.get('tmId') else r.get('tmCandidates',r.get('candidateTMIds',r.get('candidates',[])))) if str(x).isdigit()]
  qadd(n,i,r,land,pids=ids,sids=[sid] if sid else [],tids=tids,name=r.get('name'),club=r.get('club'),period=r.get('season'),reason=r.get('reason'),birth=r.get('birthDate'))
n='engeland-duitsland-hercontrole.json'
for i,r in enumerate(file(n)):
 if r['status'].startswith('held'):qadd(n,i,r,'Duitsland',pids=[r['id']],name=r['name'],club=r['club'],reason=r['status'])
n='spanje-tm-openstaand.json.gz'
for i,r in enumerate(file(n)):
 qadd(n,i,r,'Spanje',pids=[r['id']],tids=[r['sourcePlayerId']],club=r['club'],clubID=r['clubId'],reason=r['reason'])
n='spanje-nieuwe-identiteiten-openstaand.json'
for i,r in enumerate(file(n)):qadd(n,i,r,'Spanje',pids=[r['id']],tids=[r['id'][2:]],name=r['name'],reason=r['reason'])
# Historical contradictory Pro Patria is left untouched, explicitly already rejected, not a new unresolved candidate.
W=[];wdbirth=C.defaultdict(set)
for land,n in [('Engeland','engeland-nonleague-wikidata-openstaand.json.gz'),('Frankrijk','frankrijk-wikidata-openstaand.json.gz'),('Spanje','spanje-wikidata-openstaand.json.gz')]:
 raw=file(n)
 if isinstance(raw,dict):arr=[dict(zip(raw['columns'],r)) for r in raw['rows']];orig=raw['rows']
 else:arr=raw;orig=raw
 for i,r in enumerate(arr):
  tid=str(r.get('TM',r.get('tm','')));nm=r.get('name',r.get('personLabel',''));birth=dob(r.get('dob'));club=r.get('clubName',r.get('clubLabel'));qid=r.get('personQid') or r.get('person','').rsplit('/',1)[-1] or r.get('statementId','').split('-')[0].upper()
  if not tid.isdigit():continue
  if birth and nm:wdbirth[(pn(nm),birth)].add(tid);wdbirth[(compact(nm),birth)].add(tid)
  pids=list(tmfm.get(tid,[]))
  qadd(n,i,orig[i],land,pids=pids,tids=[tid],name=nm,club=club,period=[r.get('start'),r.get('end')],reason=r.get('status'),birth=birth,qid=qid,statement=r.get('stmt',r.get('statementId')))

# Optional second round: newly queried historical date/ID corroboration; no TM match rescan.
historical_ids={}
if HIST:
 for rr in jsonread(HIST):
  tid=rr['tmId'];birth=rr['birthDate'];nm=rr['name']
  historical_ids[tid]=rr;wdbirth[(pn(nm),birth)].add(tid);wdbirth[(compact(nm),birth)].add(tid)
# Prior broad review queues: only five target countries.
n='bulk1-openstaand.json';d=file(n)
for group in ('review','unmatchedSourcePlayers'):
 for i,r in enumerate(d.get(group,[])):qadd(n,f'{group}:{i}',r,'Engeland',pids=[x for x in r.get('candidates',[]) if x in P],name=r.get('name'),birth=r.get('birth'),clubs=r.get('clubs',[]),reason=r.get('reason'))
n='bulk2-openstaand.json'
for i,r in enumerate(file(n)):
 lands={country_league(l) for l in r.get('leagues',[])}-{None}
 if not lands and r.get('league'):lands={country_league(r['league'])}-{None}
 for land in lands:qadd(n,i,r,land,pids=[x for x in r.get('candidates',[]) if x in P],name=r.get('name'),clubs=r.get('clubs',[]) or ([r.get('team')] if r.get('team') else []),reason=r.get('reason'),born=r.get('born'))
n='bulk4-openstaand.json';d=file(n)
for i,r0 in enumerate(d['rows']):
 r=dict(zip(d['columns'],r0));land=country_league(r['league'])
 qadd(n,i,r0,land,pids=r['candidateIds'],name=r['name'],club=r['team'],period='2024/25',reason=r['reason'])
n='bulk3-openstaand.json';d=file(n)
for i,r0 in enumerate(d['heldClubLinks']['rows']):
 r=dict(zip(d['heldClubLinks']['columns'],r0));land=CN.get(codecountry(r['competition'])) or CN.get(country_of(r['tmClubId']))
 if not land:
  existing=scope_ids.get(r['id'],set())
  # Foreign cases only if already in one of the target identity queues.
  if existing:land=sorted(existing)[0]
 qadd(n,f'heldClubLinks:{i}',r0,land,pids=[r['id']],tids=[r['tmPlayerId']],club=r['club'],clubID=r['tmClubId'],period=r['seasons'],reason=r['reason'])
# Also retain source group IDs from the old lineup review, when their player is in selected queues.
# Cross-match source IDs and player names. An ID is proposed, not accepted until match/career corroboration.
for tid,lands in source_tid.items():
 for pid in tmfm.get(tid,[]):scope_ids[pid].update(lands)
for n,lands in source_name.items():
 for pid in f_names.get(n,[]):scope_ids[pid].update(lands)
print('Queue records (source rows, overlapping)',len(Q),'FM candidate IDs',len(scope_ids),'source IDs',len(source_ids),'TM candidate IDs',len(source_tid),flush=True)
if QUEUE_ONLY:
 write(out/'queue.json',Q);write(out/'scope.json',{'pids':{k:sorted(v) for k,v in scope_ids.items()},'sids':{k:sorted(v) for k,v in source_ids.items()},'tids':{k:sorted(v) for k,v in source_tid.items()},'names':{k:sorted(v) for k,v in source_name.items()},'counts':[{'land':l,'file':f,'before':v} for (l,f),v in sorted(files.items())]})
 sys.exit(0)

# 11footy identities via independent exact normalized name + DOB to TM, or stored WD name/DOB/TM ID.
# Candidate scope includes actual targeted league seasons for players already in review queues.
c=sqlite3.connect(elev);c.row_factory=sqlite3.Row
eleven={r['player_id']:dict(r) for r in c.execute('SELECT player_id,name,birth_date FROM players')}
teams={r['team_id']:dict(r) for r in c.execute("SELECT team_id,name,country,kind FROM teams WHERE kind='club'")}
eleven_names=C.defaultdict(set)
for sid,r in eleven.items():
 if r['name'] and r['birth_date']:eleven_names[(pn(r['name']),r['birth_date'])].add(sid)
s11=C.defaultdict(list)
query="""SELECT p.player_id,p.team_id,p.season_id,p.appearances,p.minutes,t.name AS club,t.country,s.name AS season,co.name AS league,co.code FROM player_season_totals p JOIN teams t USING(team_id) JOIN seasons s USING(season_id) JOIN competitions co USING(competition_id) WHERE t.kind='club' AND p.appearances>0 AND co.code IN ('PL','ELC','LL','LL2','BL','BL2','L1','L2','SA','SB','CL','CLQ','EL','ELQ','ECL','ECLQ','USC')"""
for r in c.execute(query):
 e=dict(r);s11[e['player_id']].append(e)
code11={'PL':'Engeland','ELC':'Engeland','LL':'Spanje','LL2':'Spanje','BL':'Duitsland','BL2':'Duitsland','L1':'Frankrijk','L2':'Frankrijk'}
source11map={}; provisional={}; ambiguous11=[];new_prof={};ids_by_tid=C.defaultdict(set)
for sid,es in s11.items():
 p=eleven[sid];name=p['name'];b=p['birth_date']
 if not name or not b:continue
 lands={code11[e['code']] for e in es if e['code'] in code11}
 candidates=tm_dob.get((pn(name),b),set())|tm_dob.get((compact(name),b),set())
 wik=candidates or (wdbirth.get((pn(name),b),set())|wdbirth.get((compact(name),b),set()))
 if len(wik)!=1:continue
 tid=next(iter(wik));pidlist=tmfm.get(tid,set())
 if HIST and (tid not in historical_ids or tid in tm):continue
 # Require selected source/ID/names, or targeted league identity in a queue.
 qlands=source_ids.get(sid,set())|source_tid.get(tid,set())|source_name.get(pn(name),set())
 if not qlands and not any(pid in scope_ids for pid in pidlist):continue
 if not (lands or qlands):continue
 if len(eleven_names[(pn(name),b)])!=1:continue
 profile=tm.get(tid)
 if profile and dob(profile['date_of_birth'])!=b:continue
 knownnames={pn(name)}
 if profile:knownnames|={pn(profile['name']),pn(' '.join([profile['first_name'],profile['last_name']]))}
 if len(pidlist)==1:
  pid=next(iter(pidlist));f=P[pid]
  if not knownnames&{pn(a) for a in [f['name'],*f.get('aliases',[])]}:continue
  overlap={key(known[pid][key(v)]) for e in es for v in [e['club']] if key(v) in known[pid]}
  overlap|={key(cn) for e in es for cn in f['clubs'] if clubkey(e['club'],e['country'])==clubkey(cn,e['country']) and not suspect(cn) and not reserve(cn)}
  if not overlap:continue
 elif len(pidlist)==0:
  # For non-TM stable legacy records require exact full name, no other TM ID, and two distinctive overlapping career clubs.
  fm={p for n in knownnames for p in f_names.get(n,set())}; full=len(pn(name).split())>=2
  if len(fm)==1 and full:
   pid=next(iter(fm));f=P[pid]
   if any(re.fullmatch(r'TM\d+',x) for x in f['sourceIds']):continue
   overlaps={key(cn) for e in es for cn in f['clubs'] if eq(e['club'],cn,e['country']) and not suspect(cn) and not reserve(cn)}
   if len(overlaps)<2:continue
   provisional[pid]={'tid':tid,'sid':sid,'overlaps':sorted(overlaps),'name':name,'dob':b}
  elif full and not fm and profile and lands and not any(fmatch(n) for n in knownnames):
   # New profile: exact independent source DOB/name, no plausible existing alias, and positive targeted league witness later.
   surname=pn(name).split()[-1];initial=pn(name)[0]
   # Reject any close existing full-name form, even with missing/middle names.
   # Search indexed names sharing the final token and initial, but only where given token or exact surname matches.
   if any(pn(n).split()[-1]==surname and pn(n).startswith(initial) and (len(pn(n).split())==1 or (set(pn(n).split())&set(pn(name).split())-{surname}) or difflib.SequenceMatcher(None,pn(n),pn(name)).ratio()>=0.84) for n in f_last[(surname,initial)] if n):continue
   pid='TM'+tid;new_prof[pid]={'id':pid,'name':profile['name'],'dob':b,'tmId':tid,'sourcePlayerId':sid,'lands':sorted(lands)}
  else:continue
 else:continue
 source11map[sid]=(pid,tid,b,'TM and 11footy exact name/DOB' if profile else 'Wikidata TM ID and 11footy exact name/DOB',lands|qlands)
 ids_by_tid[tid].add(sid);scope_ids[pid].update(lands|qlands)
# Two different 11footy source profiles for same TM ID are held rather than merged.
for tid,ids in ids_by_tid.items():
 if len(ids)>1:
  for sid in ids:
   pid=source11map.pop(sid)[0];new_prof.pop(pid,None);provisional.pop(pid,None);ambiguous11.append({'tid':tid,'sid':sid,'reason':'multiple 11footy identities'})
print('11footy proposed',len(source11map),'potential new',len(new_prof),'legacy candidates',len(provisional),flush=True)
# Direct TM IDs with exact corroborating name—actual known-club match proof will still be required.
tmap={}
for tid,r in tm.items():
 pids=tmfm.get(tid,set())
 if len(pids)!=1:continue
 pid=next(iter(pids))
 if pid not in scope_ids:continue
 names={pn(r['name']),pn(' '.join([r['first_name'],r['last_name']]))}
 if not dob(r['date_of_birth']) or not names&{pn(p) for p in [P[pid]['name'],*P[pid].get('aliases',[])]}:continue
 tmap[tid]=(pid,dob(r['date_of_birth']))
for sid,(pid,tid,b,reason,lands) in source11map.items():
 if tid in tm and tid not in tmap:tmap[tid]=(pid,b)
if HIST:tmap={}
print('TM candidate IDs',len(tmap),flush=True)
# Club identity: stable club metadata, unique source canonical key, same-side played match and no reserve/ambiguous successor.
tmnames=C.defaultdict(set)
for cid,m in clubs.items():
 nm=m['name'];ct=country_of(cid)
 if ct:tmnames[(clubkey(nm,ct),ct)].add(cid)
teamnames=C.defaultdict(set)
for ti,m in teams.items():
 if m['country']:teamnames[(clubkey(m['name'],m['country']),m['country'])].add(ti)
transfer=C.defaultdict(lambda:C.defaultdict(set))
for r in rows('transfers') if not HIST else []:
 if r['player_id'] not in tmap:continue
 for cid,cn in [(r['from_club_id'],r['from_club_name']),(r['to_club_id'],r['to_club_name'])]:
  if cid and cn:transfer[r['player_id']][cid].add(cn)
# Map actual source club to an exact game clue or a previously reviewed country-specific form. No global alias edits.
@lru_cache(maxsize=200000)
def target(pid,nm,ct,allow_new=False):
 if not nm or not ct or reserve(nm) or suspect(nm):return None
 k=clubkey(nm,ct);p=P.get(pid)
 # Existing canonical key takes precedence. Player-local equivalent labels are preserved.
 if k in known.get(pid,{}):return known[pid][k]
 if k in allclubs:return allclubs[k]
 if key(nm) in known.get(pid,{}):return known[pid][key(nm)]
 if key(nm) in allclubs:return allclubs[key(nm)]
 if p:
  same=[x for x in p['clubs'] if eq(nm,x,ct) and not suspect(x) and not reserve(x)]
  if len({key(x) for x in same})==1:return same[0]
 if allow_new:
  return groups.get(ct,{}).get(norm(nm),nm)
 return None
# First-team appearance candidates, with verified witness retained per distinct season-club.
witness=C.defaultdict(dict); witness_count=C.Counter();known_play=C.defaultdict(set);unknown_11=[]
def addw(pid,club,proof):
 k=key(club);scope=(proof['source'],proof['season'],proof.get('teamId',proof.get('clubId')),proof.get('competition'))
 ph=witness[pid].setdefault(k,{'club':club,'evidence':{}})
 if scope not in ph['evidence']:ph['evidence'][scope]=proof
 for old in known.get(pid,{}).values():
  if eq(club,old,proof.get('country','')) and not suspect(old) and not reserve(old):known_play[pid].add(key(old))
 witness_count[proof['source']]+=1
# One scan; explicit actual started/subbed match minutes from lineups; require valid played match, same team, and no contradictory stats.
c.execute('CREATE TEMP TABLE candidate_players(player_id INTEGER PRIMARY KEY)')
c.executemany('INSERT INTO candidate_players VALUES (?)',[(sid,) for sid in source11map])
q="""SELECT mp.player_id,mp.team_id,m.season_id,m.match_id,m.local_date,COALESCE(mp.minutes_played,a.minutes_played) AS minutes_played,mp.started,mp.minute_on,a.minutes_played AS stats_minutes,a.came_on,s.name AS season,m.competition_name,m.competition_code
 FROM match_players mp JOIN candidate_players cp ON mp.player_id=cp.player_id JOIN matches m USING(match_id) JOIN seasons s USING(season_id)
 LEFT JOIN player_match_statistics a ON a.match_id=mp.match_id AND a.team_id=mp.team_id AND a.player_id=mp.player_id
 WHERE m.status='played' AND (mp.team_id=m.home_team_id OR mp.team_id=m.away_team_id) AND COALESCE(mp.minutes_played,a.minutes_played)>0 AND NOT EXISTS(SELECT 1 FROM match_players x WHERE x.match_id=mp.match_id AND x.player_id=mp.player_id AND x.team_id<>mp.team_id)
 AND (mp.started=1 OR mp.minute_on IS NOT NULL OR a.came_on=1) AND m.competition_code IN ('PL','ELC','LL','LL2','BL','BL2','L1','L2','SA','SB','CL','CLQ','EL','ELQ','ECL','ECLQ','USC')"""
# A source can occasionally give 0 statistics minutes vs a positive lineup. Hold contradictions.
seen11=set()
for r in c.execute(q):
 sid,ti=r['player_id'],r['team_id'];pid,tid,b,identity,lands=source11map[sid];m=teams.get(ti)
 if not m or not m['country'] or (r['stats_minutes'] is not None and r['stats_minutes']<=0) or not ageok(b,r['local_date']):continue
 ct=m['country'];nm=m['name'];k=clubkey(nm,ct)
 if len(teamnames[(k,ct)])!=1 or reserve(nm) or suspect(nm):continue
 # New club needs official country-scoped competition/team ID + matching dated transfer club or same exact TM club metadata.
 eqtm=[cid for cid,names in transfer.get(tid,{}).items() if any(eq(nm,v,ct) for v in names) and (not country_of(cid) or country_of(cid)==ct)]
 allow_new=(ct in COUNTRIES and r['competition_code'] in code11 and CN[ct]==code11[r['competition_code']]) or len(eqtm)==1
 club=target(pid,nm,ct,allow_new)
 if not club:continue
 sk=(pid,k,r['season_id']); 
 if sk in seen11:continue
 seen11.add(sk)
 proof={'source':C11,'competition':r['competition_name'],'competitionCode':r['competition_code'],'season':r['season'],'matchId':r['match_id'],'matchDate':r['local_date'],'matchMinutes':r['minutes_played'],'started':bool(r['started']),'minuteOn':r['minute_on'],'sourcePlayerId':sid,'tmId':tid,'birthDate':b,'identity':identity,'teamId':ti,'sourceClub':nm,'country':ct}
 if eqtm:proof['corroboratingTransferClubIds']=sorted(eqtm)
 if HIST:proof['identitySource']=historical_ids[tid]['source'];proof['identityEvidence']='Wikidata exact day-precision DOB and TM ID, matched original queue and 11footy profile; actual club proved by match lineup.'
 addw(pid,club,proof)
print('11footy positive unique season witnesses',len(seen11),'candidate player witnesses',len(witness),flush=True)
# Only eligible club competitions. Reject youth/reserve/NT competitions (including names of youth).
def seniorcomp(r):
 return r.get('type') in ('domestic_league','domestic_cup','international_cup') and not re.search(r'\b(?:u\s*\d{1,2}|under\s*\d{1,2}|youth|junior|reserve|amateur)\b',norm(r.get('name','')))
stats=C.Counter();tm_seen=set()
if not HIST:
 games={}
 for r in rows('games'):
  comp=co.get(r['competition_id'],{})
  if not seniorcomp(comp) or not r.get('date') or not r.get('home_club_name') or not r.get('away_club_name'):continue
  if not r.get('home_club_goals','').isdigit() or not r.get('away_club_goals','').isdigit():continue
  games[r['game_id']]=r
 # Only store appearances with required metadata and plausible actual club-side ID. Capture one or several witnesses per pair.
 cand={};conf=set();stats=C.Counter()
 for r in rows('appearances'):
  tid=r['player_id'];x=tmap.get(tid)
  if not x:continue
  pid,b=x;g=games.get(r['game_id']);cid=r['player_club_id']
  if not g or not ageok(b,r['date']) or r['date']!=g['date'] or not r['minutes_played'].isdigit() or int(r['minutes_played'])<=0:continue
  if pn(r['player_name']) not in {pn(tm[tid]['name']),pn(' '.join([tm[tid]['first_name'],tm[tid]['last_name']]))}:continue
  home=g['home_club_id']==cid;away=g['away_club_id']==cid
  if home==away:continue
  nm=g['home_club_name'] if home else g['away_club_name'];ct=country_of(cid) or codecountry(g['competition_id'])
  if not ct or reserve(nm) or suspect(nm):continue
  cm=clubs.get(cid);trefs=transfer.get(tid,{}).get(cid,set())
  if cm:
   if not eq(nm,cm['name'],ct) or len(tmnames[(clubkey(cm['name'],ct),ct)])!=1:continue
  else:
   # Unknown club ID: match a same-ID transfer record; domestic league/cup only, no guessed country from UEFA.
   if not trefs or not any(eq(nm,tref,ct) for tref in trefs) or co[g['competition_id']]['type'] not in ('domestic_league','domestic_cup'):continue
  # More conservative for entirely new clubs: exact same source club ID and transfer corroboration.
  allow_new=bool(cm and trefs and any(eq(nm,tref,ct) for tref in trefs)) or bool(not cm and trefs)
  club=target(pid,nm,ct,allow_new)
  if not club:continue
  # All existing-source matches for candidate identities, even if already present, to corroborate identity and dates.
  k=(r['game_id'],tid,cid)
  if k in cand:conf.add(k);continue
  cand[k]=(pid,club,nm,ct,b,int(r['minutes_played']))
 print('TM eligible positive rows awaiting lineups',len(cand),flush=True)
 lineup=set();other_sides=set();pairs={(x[0],x[1]) for x in cand}
 for r in rows('game_lineups'):
  p=(r['game_id'],r['player_id'])
  if p not in pairs:continue
  k=(*p,r['club_id'])
  if k in cand:lineup.add(k)
  else:other_sides.add(p)
 print('TM same-side lineup rows',len(lineup),'conflicting',len(other_sides),flush=True)
 # Compress to one witness per actual season-club, but count positive appearance rows.
 tm_seen=set()
 for k in sorted(lineup):
  if k in conf or k[:2] in other_sides:continue
  pid,club,nm,ct,b,mins=cand[k];gid,tid,cid=k;g=games[gid]
  sk=(pid,cid,g['competition_id'],g['season'])
  stats['positiveLineupRows']+=1
  if sk in tm_seen:continue
  tm_seen.add(sk)
  proof={'source':CTM,'competition':co[g['competition_id']]['name'],'competitionCode':g['competition_id'],'season':g['season'],'matchDate':g['date'],'gameId':gid,'gameURL':g['url'],'sourcePlayerId':tid,'birthDate':b,'clubId':cid,'sourceClub':nm,'country':ct,'matchMinutes':mins,'sameSideLineup':True}
  if transfer.get(tid,{}).get(cid):proof['transferClubIdCorroborated']=True
  addw(pid,club,proof)
 print('TM positive lineup records',stats['positiveLineupRows'],'season rows',len(tm_seen),flush=True)
# Identity acceptance: direct stable ID and exact name plus an actual existing career club; legacy requires two verified club overlaps;
# new exact two-source identities require their first-team witness in target source league.
accepted={}; verified_new={}
for pid,data in witness.items():
 if pid in new_prof:
  actual=any(v['source']==C11 and v['competitionCode'] in code11 for e in data.values() for v in e['evidence'].values())
  if not actual:continue
  verified_new[pid]=new_prof[pid];accepted[pid]=data
 elif pid in provisional:
  if len(known_play[pid])>=2:accepted[pid]=data
 elif pid in P and known_play[pid]:
  accepted[pid]=data
print('Accepted identities',len(accepted),'new',len(verified_new),flush=True)
# Build indexes on proven witnesses for queue resolution, never on unproved current career lists.
byname=C.defaultdict(set);bytid=C.defaultdict(set);bysid=C.defaultdict(set)
for pid,cs in accepted.items():
 p=P.get(pid,verified_new.get(pid))
 for n in [p['name'],*p.get('aliases',[])]:byname[pn(n)].add(pid)
 for e in cs.values():
  for v in e['evidence'].values():
   if v['source']==C11:bysid[v['sourcePlayerId']].add(pid);bytid[str(v['tmId'])].add(pid)
   else:bytid[str(v['sourcePlayerId'])].add(pid)
def compatible(period,proof):
 if not period:return True
 date=proof.get('matchDate','');year=int(date[:4]) if date[:4].isdigit() else 0
 if isinstance(period,list):
  # Wikidata interval: exact bounded dates when present. An uncertain absent endpoint doesn't establish the season.
  if len(period)==2 and any(str(x or '').find('T')>=0 for x in period):
   a,b=period
   return (not a or date>=str(a)[:10]) and (not b or date<=str(b)[:10])
  return any(compatible(x,proof) for x in period if x)
 years=re.findall(r'(?<!\d)(?:18|19|20)\d\d(?!\d)',str(period))
 if not years:return False
 py=re.search(r'(?:18|19|20)\d\d',str(proof.get('season','')))
 if not py:return False
 return int(py.group())==int(years[0])
def proofs_for(pid,cl,period,clubid=None):
 result=[]
 for e in accepted[pid].values():
  for v in e['evidence'].values():
   if not eq(cl,e['club'],v.get('country','')) and not eq(cl,v['sourceClub'],v.get('country','')):continue
   if suspect(cl) or reserve(cl):continue
   if clubid and (v['source']==CTM and str(v.get('clubId'))!=str(clubid) or v['source']==C11 and str(clubid) not in v.get('corroboratingTransferClubIds',[])):continue
   if compatible(period,v):result.append(v)
 return result
resolved=[];unresolved=C.Counter();landstats=C.defaultdict(C.Counter);resolved_ids=C.defaultdict(set);resolved_byfile=C.Counter();matched_scopes=C.defaultdict(set);needed=set()
for q in Q:
 land=q['land'];landstats[land]['before']+=1
 # Strict ID precedence for explicit source identifiers. Unidentified name-only rows need unique dated club witness.
 candidates=set()
 if q.get('sids'):
  candidates=set().union(*(bysid.get(int(x),set()) for x in q['sids']))
 elif q.get('tids'):
  candidates=set().union(*(bytid.get(str(x),set()) for x in q['tids']))
 elif q.get('pids'):
  candidates=set(q['pids'])&accepted.keys()
 elif q.get('name'):
  candidates=set(byname.get(pn(q['name']),set()))
 if q.get('pids'):
  # Source candidate IDs may include a noncanonical LEGEND; never substitute different ID unless original was absent.
  allowed=set(q['pids'])
  if allowed&accepted.keys():candidates=candidates&allowed
 if q.get('name'):candidates={p for p in candidates if p in byname.get(pn(q['name']),set()) or any(pn(q['name'])==pn(eleven[int(x)]['name']) for x in q.get('sids',[]) if int(x) in eleven)}
 clset=[q['club']] if q.get('club') else q.get('clubs',[])
 goods={}
 for pid in candidates:
  allp=[v for e in accepted[pid].values() for v in e['evidence'].values()]
  if q.get('birth') and all(v.get('birthDate')!=q['birth'] for v in allp):continue
  if q.get('born'):
   years={str(x)[:4] for x in q['born'] if str(x)[:4].isdigit()}
   if years and all(v.get('birthDate','')[:4] not in years for v in allp):continue
  if clset:
   matches=[(cl,proofs_for(pid,cl,q.get('period'),q.get('clubID'))) for cl in clset if cl]
   if not matches or not all(v for cl,v in matches):continue
   goods[pid]=[{'club':cl,'witnesses':v[:2]} for cl,v in matches]
  else:
   if q.get('period'):continue
   # Only identity-only records can be resolved without a specific club; no broad career completion claim.
   goods[pid]=[{'identityOnly':True,'witnesses':allp[:2]}] if allp else []
 if len(goods)!=1:
  unresolved[(land,q['file'])]+=1
  continue
 pid,proofs=next(iter(goods.items()))
 resolved.append({**{k:q[k] for k in ('file','index','rowHash','land')},'id':pid,'kind':'clubConfirmed' if clset else 'identityConfirmedOnly','proof':proofs})
 landstats[land]['resolved']+=1;resolved_ids[land].add(pid);resolved_byfile[(land,q['file'])]+=1;matched_scopes[pid].add(land)
 for proof in proofs:
  if proof.get('club'):needed.add((pid,key(proof['club'])))
# Apply whole available world career for accepted target candidates, only where actual positive evidence exists.
# Existing-club verified alias labels are kept; addition count based on actual game key, not approximate comparison.
records=[];details=[];counts=C.Counter();changes_land=C.defaultdict(set)
for pid,cs in sorted(accepted.items()):
 p=P.get(pid,verified_new.get(pid));entries=[]
 for k,e in sorted(cs.items()):
  if k in senior.get(pid,{}):continue
  club=e['club'];vs=list(e['evidence'].values())
  # Keep a sample of distinct source/season proof; ledger holds extra candidate-specific dates.
  evidence=sorted(vs,key=lambda x:(x['source'],x['matchDate']))
  picked=[];seen=set()
  for v in evidence:
   sk=(v['source'],v['season'])
   if sk not in seen:picked.append(v);seen.add(sk)
  if len(picked)>8:picked=picked[:4]+picked[-4:]
  new=k not in known.get(pid,{})
  kind='newPlayerClub' if pid not in P else 'seniorOnly' if not new else 'answerNameRepair' if affix(club) in known_aff.get(pid,set()) or any(eq(club,oc,vs[0].get('country','')) for oc in p['clubs']) else 'newCareerClub'
  entries.append({'club':club,'kind':kind,'newClub':new,'evidence':picked,'scopes':sorted(scope_ids[pid])})
  counts[kind]+=1
 if not entries:continue
 rec={'id':pid,'name':p['name'],'clubs':[e['club'] for e in entries if e['newClub']],'firstTeamClubs':[e['club'] for e in entries],'sources':sorted({v['source'] for e in entries for v in e['evidence']})}
 if pid not in P:rec.update(identityKey='dob:'+p['dob'],verifiedSeparateIdentity=True)
 records.append(rec);details.append({'id':pid,'name':p['name'],'changes':entries})
 for land in scope_ids[pid]:changes_land[land].add(pid)
# Output explicit source-resolution totals per original queue, not unique player totals.
reportfiles=[{'land':l,'file':f,'before':n,'resolved':resolved_byfile[(l,f)],'remaining':n-resolved_byfile[(l,f)]} for (l,f),n in sorted(files.items())]
s={'before':len(P),'expectedAfter':len(P)+sum(r['id'] not in P for r in records),'queueSourceRows':len(Q),'queueResolvedSourceRows':len(resolved),'queueUniqueResolvedFMPlayers':len({r['id'] for r in resolved}),'verifiedUniqueFMPlayers':len(accepted),'verifiedExistingFMPlayers':len(set(accepted)&P.keys()),'changedExistingPlayers':sum(r['id'] in P for r in records),'newPlayers':sum(r['id'] not in P for r in records),'newPlayerProfiles':[verified_new[r['id']] for r in records if r['id'] not in P],'newAnswerLinks':counts['newCareerClub']+counts['answerNameRepair']+counts['newPlayerClub'],'trulyNewCareerClubLinksExistingPlayers':counts['newCareerClub'],'answerNameRepairs':counts['answerNameRepair'],'newPlayerClubLinks':counts['newPlayerClub'],'seniorOnly':counts['seniorOnly'],'firstTeamFlags':sum(counts.values()),'verified11footySeasonWitnesses':len(seen11),'verifiedTMPositiveSameSideAppearanceRows':stats['positiveLineupRows'],'verifiedTMSeasonWitnesses':len(tm_seen),'heldDuplicate11footyIDs':len(ambiguous11),'removedPlayers':0,'removedLinks':0,'fullyCheckedCareers':0,'fullyCheckedCompetitions':0,'byLand':{l:{**dict(v),'remaining':v['before']-v['resolved'],'uniqueResolvedPlayers':len(resolved_ids[l]),'changedPlayerIdsAssociatedWithCountry':len(changes_land[l])} for l,v in sorted(landstats.items())},'byFile':reportfiles,'verifiedIds':sorted(accepted),'changedIds':sorted(r['id'] for r in records),'note':'Queue rows overlap within and across countries. Identity-only resolution is not full career completion. Country associations overlap, do not sum as unique players. Source matches/season witnesses may overlap.'}
write(out/'records.json',records);write(out/'evidence.json',details);write(out/'resolutions.json',resolved);write(out/'summary.json',s);write(out/'ambiguities.json',ambiguous11)
print({k:v for k,v in s.items() if not isinstance(v,(list,dict))},flush=True);print(s['byLand'],flush=True)
