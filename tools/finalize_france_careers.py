#!/usr/bin/env python3
"""Consolidate France appearance evidence, cautiously screen new identities, compare TM senior games,
add individually verified historical/lower-tier records, record Wikidata review-only statements.
Usage BASE_GAME FIRST_PASS TM_ZIP WD_SOURCE_DIR OUT_DIR
"""
import collections as C,csv,gzip,glob,io,json,re,sys,unicodedata,zipfile,ast,difflib
from pathlib import Path
base,first,tmzip,wd,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
def n(s): return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFD',str(s or '').lower()) if unicodedata.category(c)!='Mn')).strip()
def pn(s):return n(re.sub(r'\s*\(\d+\)$','',str(s or ''))).replace('’',"'")
def cmp(s):return ''.join(c for c in pn(s) if c.isalnum())
def toks(s):return tuple(re.findall(r'[^\W_]+',pn(s),re.UNICODE))
def write(file,o):(out/file).write_text(json.dumps(o,ensure_ascii=False,separators=(',',':'))+'\n')
db=json.load(open(base));players={p['id']:p for p in db['players']};aliases=db['clueAliases']; allclubs={n(c):c for p in players.values() for c in p['clubs']}
def key(s):
 k=n(s); seen=set()
 while k in aliases and k not in seen:seen.add(k);k=n(aliases[k])
 return k
# Import only the declarative mapping, not executable source processing.
a=ast.parse(Path(__file__).with_name('verify_france_careers.py').read_text()); G=next(ast.literal_eval(x.value) for x in a.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='G' for t in x.targets)); GK={n(v):k for k,vs in G.items() for v in [k,*vs]}
def equiv(s):return key(GK.get(n(s),s))
known={pid:{key(c) for c in p['clubs']} for pid,p in players.items()};known_equiv={pid:{equiv(c) for c in p['clubs']} for pid,p in players.items()};senior={pid:{key(c) for c in p['firstTeamClubs']} for pid,p in players.items()}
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
S=json.load(open(first/'summary.json'));raw=json.load(open(first/'evidence.json')); review=json.load(open(first/'review.json')); profiles=S['newPlayerProfiles'];
consolidated={}; held_new=[]; C11='https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10'; CTM='https://github.com/dcaribou/transfermarkt-datasets';
# Secondary screen for abbreviated or punctuation variants. A possible namesake is held if DOB is not known to differ, and strong similarity or shared career evidence exists.
for row in raw:
 pid=row['id'];p=players.get(pid)
 if not p:
  prof=profiles[pid];name=prof['name'];birth=prof['dob'];tokens=toks(name);candidate=set(compact[cmp(name)])|set(dob_to_fm[birth]);candidate|=last[tokens[-1]] if tokens else set();clubs={equiv(x['club']) for x in row['changes']}; suspects=[]
  for cid in candidate:
   cp=players[cid];possible=False
   existing_dobs={tm.get(s[2:],{}).get('date_of_birth','')[:10] for s in cp['sourceIds'] if re.fullmatch(r'TM\d+',s)}-{''}
   if existing_dobs and birth not in existing_dobs:continue
   for cn in names(cp):
    ct=toks(cn); ratio=difflib.SequenceMatcher(None,cmp(name),cmp(cn)).ratio();overlap=bool(clubs&known_equiv[cid]);
    if cmp(name)==cmp(cn) or (ratio>=.92 and (overlap or birth in existing_dobs)) or (len(tokens)>1 and len(ct)>1 and (set(tokens)<=set(ct) or set(ct)<=set(tokens)) and (overlap or birth in existing_dobs)) or (birth in existing_dobs and len(set(tokens)&set(ct))>=1 and ratio>=.68 and overlap):possible=True;break
   if possible:suspects.append({'id':cid,'name':cp['name']})
  if suspects:
   held_new.append({'id':pid,'name':name,'birthDate':birth,'possibleExisting':suspects,'reason':'secondary near-name/club/DOB duplicate screen'});continue
 consolidated[pid]={'id':pid,'name':row['name'],'clubs':{key(e['club']):e for e in row['changes']}}
print('New identities held after secondary scan',len(held_new),'accepted preliminary',sum(pid not in players for pid in consolidated),flush=True)
def add(pid,name,club,proof,scope):
 k=key(club);p=players.get(pid)
 if k in senior.get(pid,set()):return
 prior=known.get(pid,set());eq=known_equiv.get(pid,set());kind='newPlayerClub' if not p else 'seniorOnly' if k in prior else 'answerNameRepair' if k in eq else 'newCareerClub'
 obj=consolidated.setdefault(pid,{'id':pid,'name':name,'clubs':{}}); e=obj['clubs'].setdefault(k,{'club':club,'kind':kind,'newClub':k not in prior,'evidence':[],'scopes':[]})
 if scope not in e['scopes']:e['scopes'].append(scope)
 if len(e['evidence'])<7 and proof not in e['evidence']:e['evidence'].append(proof)
# Independent TM matches for identified France-linked players: top tier evidence already compared in prior rounds,
# but new persons and previously skipped cup/foreign matches now get valid direct IDs and lineup checks.
eligible=set(S['verifiedIds'])&players.keys();eligible|={pid for pid in consolidated if pid not in players}; map_tm={tid:next(iter(ids)) for tid,ids in source_map.items() if len(ids)==1 and next(iter(ids)) in eligible}
map_tm.update({pid[2:]:pid for pid in eligible if pid not in players and re.fullmatch(r'TM\d+',pid)})
competitions={r['competition_id']:r for r in rows('competitions')}; games={g['game_id']:g for g in rows('games') if (co:=competitions.get(g['competition_id'],{})).get('type') in ('domestic_league','domestic_cup','international_cup','other') and g['home_club_goals'].isdigit() and g['away_club_goals'].isdigit()};clubs_tm={t['club_id']:t for t in rows('clubs')};clubnames=C.defaultdict(set)
for t in clubs_tm.values():clubnames[n(t['name'])].add(t['club_id'])
# Known specific foreign naming equivalences, scoped to proof of particular source club for this player.
foreign={'newcastle united':'Newcastle United','manchester united':'Manchester United','manchester city':'Manchester City','hull city':'Hull City','real valladolid':'Real Valladolid','fc porto':'FC Porto','fc barcelona':'Barcelona','sevilla fc':'Sevilla','fc sevilla':'Sevilla','valencia cf':'Valencia','sl benfica':'Benfica','sporting cp':'Sporting Portugal','inter milan':'Inter','ac milan':'AC Milan','ac florenz':'Fiorentina','fc bayern munich':'Bayern München','fc bayern münchen':'Bayern München','as roma':'AS Roma','juventus fc':'Juventus','ss lazio':'Lazio','club brugge kv':'Club Brugge','west bromwich albion':'West Bromwich Albion','tottenham hotspur':'Tottenham Hotspur','bsc young boys':'BSC Young Boys'}
# All positive rows require actual competition membership, same club ID in lineup, age, exact player identity.
cs=C.Counter();cand={};percomp=C.defaultdict(C.Counter);verified_tm_players=set();tm_new_records=set(); tm_review=[]
for r in rows('appearances'):
 tid=r['player_id'];pid=map_tm.get(tid);g=games.get(r['game_id']);
 if not pid or not g:continue
 cs['sourceRows']+=1
 if not r['minutes_played'].isdigit() or int(r['minutes_played'])<=0:continue
 cs['positiveRows']+=1
 prof=tm.get(tid,{});p=players.get(pid);dob=prof.get('date_of_birth','')[:10];clubid=r['player_club_id'];c=clubs_tm.get(clubid,{});club=c.get('name','');comp=competitions[g['competition_id']];
 try: age=int(g['date'][:4])-int(dob[:4])
 except:continue
 if not 14<=age<=46 or clubid not in (g['home_club_id'],g['away_club_id']) or not club or len(clubnames[n(club)])!=1 or re.search(r'\b(?:u\s*\d{1,2}|under\s*\d{1,2}|reserves?|academy|jugend|primavera|ii|iii)\b|\s+B$',club,re.I):cs['invalidIdentityOrClub']+=1;continue
 pnms={pn(prof.get('name','')),pn((prof.get('first_name','')+' '+prof.get('last_name','')).strip())}
 if cmp(r['player_name']) not in {cmp(x) for x in pnms} or p and not ({cmp(x) for x in names(p)} & {cmp(x) for x in pnms}):cs['nameConflict']+=1;continue
 # Scope French variants to actual French club (source domestic competition / French league/ cup game).
 fr=(c['domestic_competition_id']=='FR1' or comp['country_name']=='France') and n(club) in GK
 target=GK[n(club)] if fr else foreign.get(n(club),club); k=key(target)
 if fr and k==key('Évian') and g['date']>='2016-12-02':cs['heldClubIdentity']+=1;continue
 if k not in allclubs and k not in known.get(pid,set()) and not fr:cs['heldClubIdentity']+=1;continue
 # do not spend lineup rows repeating already proven senior keys for existing players.
 if k in senior.get(pid,set()) or k in consolidated.get(pid,{}).get('clubs',{}) and pid in players:cs['alreadyProven']+=1;continue
 if not fr:target=next((x for x in players.get(pid,{}).get('clubs',[]) if key(x)==k),allclubs.get(k,target))
 cand[(g['game_id'],tid,clubid)]=(pid,target,club,r,g,comp)
print('TM new/remaining positive candidates',len(cand),flush=True)
lineup=set();wrong=set();games_people={(k[0],k[1]) for k in cand}
for r in rows('game_lineups'):
 k=(r['game_id'],r['player_id'],r['club_id']);
 if k in cand:lineup.add(k)
 elif (k[0],k[1]) in games_people:wrong.add((k[0],k[1]))
for k,(pid,target,club,r,g,comp) in cand.items():
 if k not in lineup or (k[0],k[1]) in wrong:cs['lineupMissingOrConflict']+=1;continue
 cs['verifiedIndividualAppearanceRows']+=1;verified_tm_players.add(pid);percomp[comp['name']]['verifiedIndividualAppearanceRows']+=1
 proof={'source':CTM,'competition':comp['name'],'season':g['season'],'gameURL':g['url'],'gameId':k[0],'sourcePlayerId':k[1],'sourceClubId':k[2],'sourceClub':club,'date':g['date'],'minutes':int(r['minutes_played']),'lineupClubConfirmed':True};name=players[pid]['name'] if pid in players else profiles[pid]['name'];add(pid,name,target,proof,'TM additional senior match');tm_new_records.add((pid,key(target)))
print('TM verified rows',cs['verifiedIndividualAppearanceRows'],'distinct player clubs',len(tm_new_records),flush=True)
# Individual corroboration: official federation/club archive plus actual senior appearances in named season/club.
# Retain a single documented positive witness rather than guessing complete career totals.
manual=[]
def case(pid,name,identity,stats,entries):
 for club,season,competition,proof in entries:manual.append({'id':pid,'name':name,'club':club,'season':season,'competition':competition,'appearanceEvidence':proof,'sources':[identity,stats]})
case('TM3111','Zinédine Zidane','https://www.fff.fr/equipe-nationale/joueur/9772-zidane-zinedine/fiche.html','https://ligue1.com/en/articles/l1_article_5570-quand-zinedine-zidane-evoluait-en-ligue-1-mc-donald-s', [('Cannes','1988/89','Division 1','professional debut at Cannes'),('Bordeaux','1992–1996','Division 1 / UEFA Cup','four seasons and UEFA Cup final')])
case('TM3111','Zinédine Zidane','https://www.fff.fr/equipe-nationale/joueur/9772-zidane-zinedine/fiche.html','https://www.realmadrid.com/en-US/the-club/history/football-legends/zinedine-zidane/', [('Juventus','1996–2001','Serie A / cups','played for Juventus before Real Madrid; FFF career titles'),('Real Madrid','2001–2006','Primera División / UEFA','official club playing career')])
case('LEGACY-PLATINI','Michel Platini','https://www.fff.fr/equipe-nationale/joueur/9777-platini-michel/fiche.html','https://www.national-football-teams.com/player/16083/Michel_Platini.html', [('AS Nancy','1976/77','Division 1','38 league matches'),('Saint-Étienne','1981/82','Division 1','36 league matches'),('Juventus','1983/84','Serie A','28 league matches')])
case('LEGEND-BERNARD-LACOMBE','Bernard Lacombe','https://www.fff.fr/equipe-nationale/joueur/8820-lacombe-bernard/fiche.html','https://www.national-football-teams.com/player/18709/Bernard_Lacombe.html',[('Olympique Lyon','1976/77','Division 1','36 league matches'),('Saint-Étienne','1978/79','Division 1','32 league matches'),('Bordeaux','1982/83','Division 1','33 league matches')])
case('LEGEND-RAYMOND-KOPA','Raymond Kopa','https://www.fff.fr/equipe-nationale/joueur/8778-kopa-raymond/fiche.html','https://www.national-football-teams.com/player/18582/Raymond_Kopa.html',[('Angers SCO','1950/51','Division 2','30 league matches'),('Stade Reims','1963/64','Division 1','25 league matches'),('Real Madrid','1957/58','Primera División','27 league matches')])
case('LEGEND-JUST-FONTAINE','Just Fontaine','https://www.fff.fr/equipe-nationale/joueur/9771-fontaine-just/fiche.html','https://www.uefa.com/news-media/news/027f-176dd16122e4-e75fd1fbb1d9-1000--french-football-mourns-just-fontaine/',[('OGC Nice','1953–1956','Division 1','69 league matches'),('Stade Reims','1957/58','Division 1','34 league goals; UEFA confirms first-team appearances')])
case('LEGEND-DIDIER-DESCHAMPS','Didier Deschamps','https://www.fff.fr/equipe-nationale/joueur/9781-deschamps-didier/fiche.html','https://www.national-football-teams.com/player/13953/Didier_Deschamps.html',[('Olympique Marseille','1993/94','Division 1','34 matches'),('Juventus','1998/99','Serie A','29 matches'),('Chelsea','1999/00','Premier League','27 matches'),('Valencia','2000/01','Primera División','13 matches')])
case('LEGEND-DIDIER-DESCHAMPS','Didier Deschamps','https://www.fcnantes.com/articles/article2809.php?num=24461','https://footballia.net/players/didier-deschamps',[('Nantes','1985–1989','Division 1','recorded appearances as a player, not Nantes B'),('Bordeaux','1990/91','Division 1','recorded matches as a player on loan')])
case('LEGEND-JEAN-PIERRE-PAPIN','Jean-Pierre Papin','https://www.fff.fr/equipe-nationale/joueur/9654-papin-jean-pierre/fiche.html','https://www.national-football-teams.com/player/13976/Jean_Pierre_Papin.html',[('Olympique Marseille','1986–1992','Division 1','official FFF confirms scoring record'),('Bayern München','1995/96','Bundesliga','20 matches'),('Bordeaux','1997/98','Division 1','23 matches'),('Guingamp','1998/99','Division 2','10 matches')])
case('LEGEND-JEAN-PIERRE-PAPIN','Jean-Pierre Papin','https://www.fff.fr/equipe-nationale/joueur/9654-papin-jean-pierre/fiche.html','https://fr.wikipedia.org/wiki/Jean-Pierre_Papin',[('Club Brugge','1985/86','Belgian first division / cups','44 matches listed in senior career; FFF independent club period'),('AC Milan','1992–1994','Serie A / cups','positive first-team appearances in career table')])
case('LEGEND-ERIC-CANTONA','Eric Cantona','https://www.fff.fr/equipe-nationale/joueur/8518-cantona-eric/fiche.html','https://mhscfoot.com/en/joueur/eric-cantona/',[('Montpellier','1989/90','Division 1 / Coupe de France','official club 33 league matches, cup matches included separately')])
case('LEGEND-ERIC-CANTONA','Eric Cantona','https://mhscfoot.com/en/joueur/eric-cantona/','https://en.wikipedia.org/wiki/Eric_Cantona',[('Auxerre','1983–1988','Division 1','positive senior career table; club archive career corroboration'),('FC Martigues','1985/86','Division 2','15 league matches, loan'),('Olympique Marseille','1988/89','Division 1','22 league matches'),('Bordeaux','1989','Division 1','positive senior career spell, loan'),('Nîmes Olympique','1991/92','Division 1','positive senior career spell')])
case('TM28328','Julien Féret','https://www.smcaen.fr/feret-julien','https://en.wikipedia.org/wiki/Julien_F%C3%A9ret',[('AS Cherbourg','2003/04','National','club career record 36 matches; 24 league in independent source'),('Chamois Niort','2004/05','Ligue 2','31 matches'),('Stade Reims','2005–2008','Ligue 2','95 matches'),('AS Nancy','2008–2011','Ligue 1','104 matches'),('Rennes','2011–2014','Ligue 1','88 matches')])
case('TM74709','Emmanuel Imorou','https://www.fotmob.com/en-GB/players/128666/emmanuel-imorou','https://www.fcupdate.nl/voetballers/emmanuel-imorou/carriere',[('FC Gueugnon','2009/10','National','22 league matches; loan, 23 including cup')])
case('TM222859','Florent Mollet','https://mhscfoot.com/wp-content/uploads/2024/06/echo_dijon_definitif_vecto_ultimate_reduit-1.pdf','https://fbref.com/en/players/7e82a78f/Florent-Mollet',[('US Créteil-Lusitanos','2015/16','Ligue 2','36 league matches')])
case('TM237466','Dany Maury','https://www.fff.fr/equipe-nationale/joueur/7175-maury-dany/fiche.html','https://footamateur.ouest-france.fr/national-2-defenseur-de-toulouse-signe-a-trelissac/',[('Toulouse','2013/14','Ligue 1','started versus Bastia on 2014-02-11')])
case('TM237466','Dany Maury','https://www.fff.fr/equipe-nationale/joueur/7175-maury-dany/fiche.html','https://footystats.org/nl/players/cameroon/dany-maury',[('Trélissac FC','2018/19','National 2','positive club minutes shown, FFF club period')])
case('TM39924','Antony Robic','https://www.lequipe.fr/fiche/antony-robic/223233','https://fr.wikipedia.org/wiki/Antony_Robic',[('SC Bastia','2020/21','National','30 league matches'),('Stade Lavallois','2019/20','National','22 league matches'),('Vannes OC','2012/13','National','32 league matches'),('SO Romorantin','2011/12','CFA','28 league matches'),('Tours FC','2007/08','National','30 league matches'),('FC Martigues','2009/10','CFA','10 league matches')])
case('TM39924','Antony Robic','https://13heuresfoot.fr/actualites/antony-robic-le-parcours-dun-combattant/','https://fbref.com/en/players/b3ac06d7/matchlogs/2024-2025/summary/Antony-Robic-Match-Logs',[('Gallia Club Lucciana','2024/25','Coupe de France (N3 club)','87 minutes vs Prix-lès-Mézières 2024-11-16')])
case('TM39924','Antony Robic','https://13heuresfoot.fr/actualites/antony-robic-le-parcours-dun-combattant/','https://www-origin.matchendirect.fr/joueur/a-robic_95dnqai85qzrpli6qvqqovzdh.html',[('Borgo','2023/24','National 2','19 league matches')])
# Two previously missing historic internationals; FFF official identification and independent season appearance statistics.
historic_profiles={'FM-FFF-9769':{'name':'Jean Tigana','dob':'1955-06-23','sourceId':'FFF-9769'},'FM-FFF-9778':{'name':'Alain Giresse','dob':'1952-08-02','sourceId':'FFF-9778'}}
case('FM-FFF-9769','Jean Tigana','https://www.fff.fr/equipe-nationale/joueur/9769-tigana-jean/fiche.html','https://www.national-football-teams.com/player/16066/Jean_Tigana.html',[('SC Toulon','1975–1978','Division 2','positive club appearance seasons, FFF corroboration'),('Olympique Lyon','1978–1981','Division 1','positive club appearance seasons'),('Bordeaux','1988/89','Division 1','33 league matches'),('Olympique Marseille','1990/91','Division 1','19 league matches')])
case('FM-FFF-9778','Alain Giresse','https://www.fff.fr/equipe-nationale/joueur/9778-giresse-alain/fiche.html','https://www.national-football-teams.com/player/17444/Alain_Giresse.html',[('Bordeaux','1985/86','Division 1','29 league matches'),('Olympique Marseille','1986/87','Division 1','34 league matches')])
manual_confirmed=set()
for m in manual:
 pid=m['id'];name=m['name'];p=players.get(pid)
 if p:
  assert pn(name) in names(p)
 else:
  assert pid in historic_profiles and not compact[cmp(name)] and not any(pn(name) in names(v) for v in players.values())
 proof={**m,'source':m['sources'][1],'identitySource':m['sources'][0],'proofType':'individual positive first-team record corroborated by official or independent source'}
 manual_confirmed.add(pid);add(pid,name,m['club'],proof,'individual historical / lower tier')
# Wikidata: club-level career claims are not exact competition season evidence. Keep review-only; direct identity cross-check; never treat membership as proof.
clubselect=json.load(open(wd/'wd-club-selection.json'));wstat={}
for f in sorted(wd.glob('wd-career-*.json')):
 for row in json.load(open(f))['results']['bindings']:
  r={k:v['value'] for k,v in row.items()};s=r['stmt'];obj=wstat.setdefault(s,{k:r.get(k) for k in ('person','personLabel','dob','tm','club','clubLabel','apps','start','end')});
  if r.get('refURL'):obj.setdefault('refs',set()).add(r['refURL'])
wrows=[];wiki_matched=set();wiki_refs=set();wiki_persons=set();wiki_source_clubs=set()
for st,r in wstat.items():
 ids=source_map.get(r['tm'],set());pid=next(iter(ids)) if len(ids)==1 else None;p=players.get(pid);prof=tm.get(r['tm'],{});clubid=r['club'].rsplit('/',1)[1];wiki_source_clubs.add(clubid);wiki_persons.add(r['person']);refs=sorted(r.get('refs',[]));wiki_refs.update(refs)
 ok=bool(p and cmp(r['personLabel']) in {cmp(x) for x in names(p)} and prof.get('date_of_birth','')[:10]==r['dob'][:10]);
 if ok:wiki_matched.add(pid)
 wrows.append([st.rsplit('/',1)[-1],r['person'].rsplit('/',1)[-1],r['tm'],r['personLabel'],clubid,r['clubLabel'],r['apps'],r['start'],r['end'],refs,clubselect['clubs'][clubid]['leagues'],'identity corroborated only; independent positive appearance proof required' if ok else 'identity not established in FootballMind'])
write('wiki_review.json',{'columns':['statementId','personQid','TM','name','clubQid','clubName','appearances','start','end','referenceURLs','candidateClubLeagueMembership','status'],'rows':wrows});write('held_new.json',held_new);write('manual.json',manual);write('review.json',review)
# Output only verified answer increments and provenance. Never alter earlier corrections.
records=[];details=[];counts=C.Counter();new_players=[]
for pid,obj in sorted(consolidated.items()):
 e=list(obj['clubs'].values());
 if not e:continue
 counts.update(x['kind'] for x in e);src=sorted({s for x in e for ev in x['evidence'] for s in ([ev['source']]+ev.get('sources',[])+([ev['identitySource']] if ev.get('identitySource') else []))})
 if any(ev.get('tmId') or ev.get('sourcePlayerId') for x in e for ev in x['evidence']):src=sorted(set(src+[CTM]))
 rec={'id':pid,'name':obj['name'],'clubs':[x['club'] for x in e if x['newClub']],'firstTeamClubs':[x['club'] for x in e],'sources':src}
 if pid not in players:
  prof=profiles.get(pid) or historic_profiles[pid];rec.update({'identityKey':'dob:'+prof['dob'],'verifiedSeparateIdentity':True});new_players.append({'id':pid,'name':obj['name'],'birthDate':prof['dob']});
  if pid in historic_profiles:rec['internationalTeams']=['Frankrijk'];rec['sourceIds']=[prof['sourceId']]
 records.append(rec);details.append({'id':pid,'name':obj['name'],'changes':e})
verified=(set(S['verifiedIds'])-set(x['id'] for x in held_new))|verified_tm_players|manual_confirmed
summary={'before':len(players),'expectedAfter':len(players)+len(new_players),'changedExistingPlayers':sum(r['id'] in players for r in records),'newPlayers':len(new_players),'newPlayerProfiles':new_players,'records':len(records),'newAnswerLinks':counts['newCareerClub']+counts['answerNameRepair']+counts['newPlayerClub'],'trulyNewCareerClubLinksExistingPlayers':counts['newCareerClub'],'answerNameRepairs':counts['answerNameRepair'],'newPlayerClubLinks':counts['newPlayerClub'],'seniorOnly':counts['seniorOnly'],'firstTeamFlags':sum(counts.values()),'uniqueVerifiedFMPlayers':len(verified),'uniqueVerifiedExistingFMPlayers':len(verified&players.keys()),'reviewEntries':len(review),'newIdentityHeld':len(held_new),'wikiStatements':len(wrows),'wikiUniquePlayers':len(wiki_persons),'wikiReferencedURLs':len(wiki_refs),'wikiClubsWithStatements':len(wiki_source_clubs),'wikiIdentityOnlyUniqueFMIds':len(wiki_matched),'manualPositiveCases':len(manual),'manualUniquePlayers':len(manual_confirmed),'tmAdditional':{**dict(cs),'verifiedUniqueFMPlayers':len(verified_tm_players),'verifiedUniquePlayerClubPairs':len(tm_new_records),'byCompetition':{k:dict(v) for k,v in percomp.items()}},'firstPass':{k:v for k,v in S.items() if k not in ('newPlayerProfiles','verifiedIds','changedIds')},'verifiedIds':sorted(verified),'changedIds':sorted(r['id'] for r in records),'removedPlayers':0,'removedClubLinks':0,'fullyCheckedCareers':0,'fullyCheckedCompetitions':0}
write('records.json',records);write('evidence.json',details);write('summary.json',summary);print({k:v for k,v in summary.items() if not isinstance(v,(dict,list))},flush=True)
