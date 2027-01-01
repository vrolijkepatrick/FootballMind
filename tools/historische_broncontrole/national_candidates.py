import json,csv,sqlite3,collections as C,re,unicodedata
P={x['id']:x for x in json.load(open('baseline-game.json'))['players']};rc=json.load(open('sources/reep-candidates.json'))
def norm(s):return re.sub(r'[^a-z0-9]+',' ',''.join(c for c in unicodedata.normalize('NFKD',str(s or '').lower()) if not unicodedata.combining(c))).strip()
c=sqlite3.connect('sources/nations.db');c.row_factory=sqlite3.Row;c.execute("ATTACH DATABASE 'sources/players.db' AS master")
names=C.defaultdict(list)
for r in c.execute('SELECT player_id,name,birth_date FROM master.players WHERE birth_date is not null'):
 names[(norm(r['name']),r['birth_date'])].append(dict(r))
candidates=C.defaultdict(list)
for pid,ls in rc.items():
 if len(ls)!=1:continue
 r=ls[0];p=P[pid]
 if norm(r['name'])!=norm(p['name']):continue
 es=names.get((norm(r['name']),r['date_of_birth']),[])
 if len(es)!=1:continue
 # Reep/TM IDs cannot belong to another existing named profile.
 tm=r['key_transfermarkt'];current={s[2:] for s in p['sourceIds'] if re.fullmatch('TM[0-9]+',s)}
 if current and tm not in current:continue
 candidates[es[0]['player_id']].append({'id':pid,'name':r['name'],'birthDate':r['date_of_birth'],'stableTM':bool(tm and tm in current),'qid':r['key_wikidata'],'reepId':r['reep_id'],'tmId':tm})
candidates={sid:ls[0] for sid,ls in candidates.items() if len(ls)==1}
c.execute('CREATE TEMP TABLE candidates(id INTEGER PRIMARY KEY)')
c.executemany('INSERT INTO candidates VALUES (?)',[(sid,) for sid in candidates])
q="""SELECT mp.player_id,mp.team_id,m.season_id,m.match_id,m.local_date,COALESCE(mp.minutes_played,a.minutes_played) AS mins,mp.started,mp.minute_on,a.minutes_played AS stats_minutes,a.came_on,s.name AS season,m.competition_name,m.competition_code,t.name,t.country,t.kind FROM match_players mp JOIN candidates cp ON mp.player_id=cp.id JOIN matches m USING(match_id) JOIN seasons s USING(season_id) JOIN teams t ON t.team_id=mp.team_id LEFT JOIN player_match_statistics a ON a.match_id=mp.match_id AND a.team_id=mp.team_id AND a.player_id=mp.player_id WHERE m.status='played' AND (mp.team_id=m.home_team_id OR mp.team_id=m.away_team_id) AND COALESCE(mp.minutes_played,a.minutes_played)>0 AND NOT EXISTS(SELECT 1 FROM match_players x WHERE x.match_id=mp.match_id AND x.player_id=mp.player_id AND x.team_id<>mp.team_id) AND (mp.started=1 OR mp.minute_on IS NOT NULL OR a.came_on=1)"""
natcodes={'FRIENDLY','WC','WCQ','EURO','EUROQ','UNL','COPA','CONFED','AFCON','AFCONQ','ASIAN','ASIANQ','GOLD','CNL','OCEANIA_NATIONS_CUP'}
W=C.defaultdict(dict)
for r in c.execute(q):
 sid=r['player_id'];x=candidates[sid]
 if r['kind']!='nation' or r['competition_code'] not in natcodes or r['name']!=r['country'] or (r['stats_minutes'] is not None and r['stats_minutes']<=0):continue
 if r['local_date']<x['birthDate'] or not 15<=int(r['local_date'][:4])-int(x['birthDate'][:4])<=46:continue
 W[sid].setdefault((r['team_id'],r['season_id']),{**dict(r),'source':'https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10'})
rows=[]
for sid,x in candidates.items():
 if W[sid]:rows.append({**x,'sourcePlayerId':sid,'witnesses':list(W[sid].values())})
panrows=[x for x in rows if any(s.startswith('FM-PANINI-') for s in P[x['id']]['sourceIds'])]
print('full identity candidates',len(candidates),'with national match',len(rows),'Panini',len(panrows),'stable TM',sum(x['stableTM'] for x in rows))
print('Panini candidates',[(x['name'],x['birthDate'],sorted({v['name'] for v in x['witnesses']})) for x in panrows])
json.dump(rows,open('sources/national-candidates.json','w'),ensure_ascii=False)
