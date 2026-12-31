"""Apply the audited Spain round, including individually sourced identity corrections.
Run after finalize_spain_careers.py from the repository root.
"""
import json,sys,collections
from pathlib import Path
base,out,manualpath=map(Path,sys.argv[1:4])
def read(p):return json.loads(Path(p).read_text())
def write(p,v,indent=None):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=indent,separators=None if indent else (',',':'))+'\n')
def union(*xs):return list(dict.fromkeys(x for z in xs for x in z))
b={p['id']:p for p in read(base)['players']}
records={p['id']:p for p in read(out/'records.json')}
ev={p['id']:p for p in read(out/'evidence.json')}
s=read(out/'summary.json'); m=read(manualpath)
held=read(out/'historical_held.json')
# A conflicting historical statement is excluded rather than promoted into the game.
p='LEGEND-LASZLO-KUBALA'; club='Pro Patria'
case=next(x for x in m['cases'] if x['id']==p and x['club']==club)
case['contradictingSources']=['https://sport.sky.it/calcio/2014/06/01/matti_da_lega_pro_amarcord_pro_patria','https://tempofradi.hu/kubala-laszlo-2']
held.append({**case,'reason':'Only friendlies/training; official match evidence contradicted, not added.'})
m['cases'].remove(case)
for field in ('clubs','firstTeamClubs'):records[p][field].remove(club)
ev[p]['changes']=[x for x in ev[p]['changes'] if x['club']!=club]
# Replace uncertain numeric/season details with specific, corroborated evidence.
for e in m['cases']:
 if e['id']==p and e['club']=='Ganz TE':
  e.update(season='1944/45',competition='Hadibajnokság',appearanceEvidence='Scored in the official wartime championship, Ganz TE - Szentlőrinci AC, 25 October 1944.')
  e['sources'].append('https://www.magyarfutball.hu/en/merkozes/91480')
 if e['id']=='LEGEND-CESAR-RODRIGUEZ' and e['club']=='CE Sabadell FC':
  e.update(season='1950s',appearanceEvidence='Career record lists official senior appearances at CE Sabadell; exact season not asserted.')
 for change in ev[e['id']]['changes']:
  if change['club']==e['club']:
   for w in change['evidence']:
    if w.get('proofType')=='actual senior appearance from official club/federation or independent season record':
     w.update(e);w['source']=e['sources'][-1]
   records[e['id']]['sources']=union(records[e['id']]['sources'],e['sources'])
u='https://www.uefa.com/news-media/news/0292-1c27056169a7-bc88d1fdba43-1000--ballon-d-or-laureates-who-has-won-football-s-most-prestig/'
z='https://www.realzaragoza.com/noticias/el-real-zaragoza-llega-a-un-acuerdo-con-el-watford-por-la-cesion-de-luis-suarez'
t='https://www.transfermarkt.com/granada-make-suarez-their-record-signing-watford-keep-parts-of-the-rights/view/news/371893'
rm='https://www.realmadrid.com/es-ES/el-club/historia/leyendas-futbol/raul-gonzalez-blanco/'
inter='https://www.inter.it/en/archivio_giocatore/G0621/luis-suarez'
cl='Champions League winnaar'
repairs=[
 {'id':'TM424784','identity':'Luis Javier Suárez Charris','dob':'1997-12-02','remove':{'clubs':['Watford','Ajax','FC Groningen','Liverpool','Barcelona','Atlético Madrid'],'internationalTeams':['Uruguay'],'awards':["Ballon d'Or",cl],'competitions':['Championship','Premier League','Eredivisie']},'sources':[t,z,'https://backoffice.sporting.pt/pt/futebol/equipa-principal/plantel/luis-javier-suarez-charris',u],'reason':'Colombian international, not the Uruguayan namesake. Watford owned his contract but he never made a first-team appearance; distinct career and official club profiles.'},
 {'id':'TM44352','identity':'Luis Alberto Suárez Díaz','dob':'1987-01-24','remove':{'awards':["Ballon d'Or"]},'addAwards':[cl],'sources':[u,'https://www.uefa.com/uefachampionsleague/match/2015227--juventus-vs-barcelona/'],'reason':'Uruguayan Luis Suárez won Champions League, not Ballon d’Or; UEFA winners list distinguishes the Spanish namesake.'},
 {'id':'LEGEND-LUIS-SUAREZ-SPANJE','identity':'Luis Suárez Miramontes','remove':{},'addAwards':[cl,"Ballon d'Or"],'sources':[u,inter],'reason':'Spanish Luis Suárez was the 1960 Ballon d’Or winner and European Cup winner with Inter.'},
 {'id':'TM1174407','identity':'Raúl Baptista Filipe','dob':'2004-06-16','remove':{'clubs':['Real Madrid'],'internationalTeams':['Spanje'],'awards':[cl],'competitions':['La Liga']},'sources':['https://www.transfermarkt.com/raul/profil/spieler/1174407','https://goskyhawks.com/sports/mens-soccer/roster/raul-baptista-filipe/10412',rm],'reason':'Portuguese college player, not the Real Madrid Spanish international.'},
 {'id':'TM520093','identity':'Raul Jonas Steffens','dob':'1997-07-28','remove':{'clubs':['Real Madrid'],'internationalTeams':['Spanje'],'awards':[cl],'competitions':['La Liga']},'sources':['https://botafogo.com.br/noticias/oportunidade-merecida','https://www.transfermarkt.com/raul/profil/spieler/520093',rm],'reason':'Brazilian goalkeeper; same name is not same identity.'},
 {'id':'TM479587','identity':'Raul Lô Gonçalves','dob':'1996-07-11','remove':{'clubs':['Real Madrid'],'internationalTeams':['Spanje'],'awards':[cl],'competitions':['La Liga']},'sources':['https://www.cuiabaesporteclube.com.br/noticia/324/cuiaba-anuncia-o-meia-raul-para-a-sequencia-da-temporada/','https://www.transfermarkt.nl/raul/profil/spieler/479587',rm],'reason':'Brazilian midfielder; DOB and four distinctive career-club overlaps support identity.'},
 {'id':'TM7349','identity':'Raúl González Blanco','dob':'1977-06-27','remove':{},'addAwards':[cl],'sources':[rm],'reason':'Correct Spanish international and Real Madrid European Cup winner; award attached to his ID rather than all players named Raúl.'},
]
def addrecord(pid):
 return records.setdefault(pid,{'id':pid,'name':b[pid]['name'],'clubs':[],'firstTeamClubs':[],'sources':[]})
def add_manual(pid,club,season,competition,proof,sources):
 p=b[pid];r=addrecord(pid)
 if club in r['firstTeamClubs'] or club in p['firstTeamClubs']:return
 assert club in p['clubs']
 e={'id':pid,'name':p['name'],'club':club,'season':season,'competition':competition,'appearanceEvidence':proof,'sources':sources}
 m['cases'].append(e);r['firstTeamClubs'].append(club);r['sources']=union(r['sources'],sources)
 ev.setdefault(pid,{'id':pid,'name':p['name'],'changes':[]})['changes'].append({'club':club,'kind':'seniorOnly','newClub':False,'evidence':[{**e,'source':sources[-1],'identitySource':sources[0],'proofType':'actual senior appearance from official club/federation or independent season record'}],'scopes':['individual identity repair']})
add_manual('TM424784','Gimnàstic','2018/19','Segunda División','Real Zaragoza official signing describes seven senior goals at Gimnàstic.',[z,t])
add_manual('TM424784','Real Zaragoza','2019/20','Segunda División','38 league appearances, 19 goals; transfer history corroborated by official club.',[z,t])
add_manual('TM44352','Grêmio','2023','Brazil senior competitions','54 senior matches reported by GE.', ['https://ge.globo.com/rs/futebol/times/gremio/noticia/2023/12/07/quantos-gols-luis-suarez-marcou-no-gremio-confira-os-numeros.ghtml'])
cp=Path('data/FootballMind_career_corrections.json');cf=Path('data/FootballMind_club_competitions.json')
c=read(cp);config=read(cf)
for k in ('luis suarez','raul'):del config['playerAwards'][k]
for x in repairs:
 pid=x['id'];p=b[pid];r=addrecord(pid)
 if x['identity']!=p['name']:r['aliases']=union(r.get('aliases',[]),[x['identity']])
 r['sources']=union(r['sources'],x['sources'])
 if x.get('addAwards'):r['awards']=x['addAwards']
 if x['remove']:
  assert pid not in c['identityOverrides']
  override={}
  for f,values in x['remove'].items():
   assert all(v in p[f] for v in values),(pid,f,values,p[f])
   override[f]=[v for v in union(p[f],r.get(f,[])) if v not in values]
  c['identityOverrides'][pid]=override
 ev.setdefault(pid,{'id':pid,'name':p['name'],'changes':[]})['identityRepair']=x
# Existing override for Rui Costa continues to exclude the prior false Italian namesake's clubs.
assert set(c['identityOverrides'])&set(records)=={'TM451858','TM424784','TM44352','TM1174407','TM520093','TM479587'}
# Existing override's source field must not mask the fresh Spanish match references.
c['identityOverrides']['TM451858']['sources']=union(c['identityOverrides']['TM451858']['sources'],records['TM451858']['sources'])
# Bind previously id-less facts to the correct IDs and remove the wrong award at source.
lp=Path('data/FootballMind_legends.json');legends=read(lp)
for r in legends['players']:
 if r.get('identityKey')=='luis-suarez-uruguay':
  r['id']='TM44352';r['awards']=[cl]
 if r.get('identityKey')=='raul' and r['name']=='Raúl':r['id']='TM7349'
for r in c['players']:
 if not r.get('id') and r.get('name')=='Raúl' and 'Schalke 04' in r.get('clubs',[]):r['id']='TM7349'
write(lp,legends,2)
c['players'].extend(records.values())
write(cp,c,2);write(cf,config,2)
write(out/'records.json',list(records.values()));write(out/'evidence.json',list(ev.values()));write(out/'historical_held.json',held);write(manualpath,m,2)
counts=collections.Counter(e['kind'] for row in ev.values() for e in row['changes'])
s.update(changedExistingPlayers=sum(pid in b for pid in records),records=len(records),changedIds=sorted(records),trulyNewCareerClubLinksExistingPlayers=counts['newCareerClub'],answerNameRepairs=counts['answerNameRepair'],newPlayerClubLinks=counts['newPlayerClub'],seniorOnly=counts['seniorOnly'],newAnswerLinks=sum(v for k,v in counts.items() if k!='seniorOnly'),firstTeamFlags=sum(counts.values()),manualPositiveCases=len(m['cases']),manualUniquePlayers=len({e['id'] for e in m['cases']}),historicalOrReserveHeld=len(held),removedClubLinks=sum(len(x['remove'].get('clubs',[])) for x in repairs),identityRepairs=len(repairs),identityRepairIds=[x['id'] for x in repairs])
write(out/'summary.json',s);write('data/carrierecontrole/spanje-identiteitscorrecties.json',repairs,2)
print({k:v for k,v in s.items() if not isinstance(v,(list,dict))})
