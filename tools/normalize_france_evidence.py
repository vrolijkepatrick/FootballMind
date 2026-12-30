#!/usr/bin/env python3
"""Final player-specific club-label reconciliation; do not merge global club aliases.
Resolve confirmed date-sensitive historical club naming; defer ambiguous successor identities.
Usage BASE_GAME FINAL_DIR. Idempotent for a fresh finalize result.
"""
import collections as C,json,re,sys,unicodedata
from pathlib import Path
base,out=map(Path,sys.argv[1:]);d=json.load(open(base));players={p['id']:p for p in d['players']};aliases=d['clueAliases'];summary=json.load(open(out/'summary.json'));evidence=json.load(open(out/'evidence.json'));records=json.load(open(out/'records.json'));prev={r['id']:r for r in records}
def n(s):return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFD',str(s).lower()) if unicodedata.category(c)!='Mn')).strip()
def key(s):
 k=n(s);seen=set()
 while k in aliases and k not in seen:seen.add(k);k=n(aliases[k])
 return k
# Only used to classify already independently verified player-club answers; not to create global aliases.
G={'Sevilla':['Sevilla FC','FC Sevilla'],'Genoa':['Genoa CFC'],'Everton':['Everton FC'],'Fulham':['Fulham FC'],'Southampton':['Southampton FC'],'Antwerp':['Royal Antwerp FC','Royal Antwerp','Antwerp FC'],'Fiorentina':['ACF Fiorentina'],'Young Boys':['BSC Young Boys'],'Atlético Madrid':['Atlético de Madrid','Atletico Madrid'],'Espanyol':['RCD Espanyol Barcelona','RCD Espanyol'],'Boavista':['Boavista FC'],'Basaksehir':['Basaksehir FK','Istanbul Basaksehir'],'Napoli':['SSC Napoli'],'Real Betis':['Real Betis Balompié','Betis'],'Torino':['Torino FC'],'Sunderland':['Sunderland AFC'],'Rizespor':['Caykur Rizespor'],'Watford':['Watford FC'],'Cagliari':['Cagliari Calcio'],'Udinese':['Udinese Calcio'],'Sint-Truiden':['Sint-Truidense VV','St. Truiden'],'Salernitana':['US Salernitana 1919'],'Ankaragücü':['MKE Ankaragücü'],'Getafe':['Getafe CF'],'Celtic':['Celtic FC'],'Famalicão':['FC Famalicão'],'Waasland-Beveren':['SK Beveren'],'Karagümrük':['Fatih Karagümrük'],'Estoril':['GD Estoril Praia'],'Levante':['Levante UD'],'Belenenses':['CF Os Belenenses'],'Vit. Guimarães':['Vitória Guimarães SC','Vitória Guimarães'],'Vitesse':['Vitesse Arnhem'],'Feyenoord':['Feyenoord Rotterdam'],'SC Braga':['Braga','Sporting Braga'],'Rio Ave':['Rio Ave FC'],'Sassuolo':['US Sassuolo'],'Sampdoria':['UC Sampdoria'],'Lecce':['US Lecce'],'Real Valladolid':['Real Valladolid CF'],'Crotone':['FC Crotone'],'Middlesbrough':['Middlesbrough FC'],'Burnley':['Burnley FC'],'Union SG':['Union Saint-Gilloise','Royale Union Saint-Gilloise'],'TSG Hoffenheim':['TSG 1899 Hoffenheim'],'Erzurumspor':['Erzurumspor FK'],'Union Berlin':['1.FC Union Berlin','1. FC Union Berlin'],'Nacional':['CD Nacional'],'Benevento':['Benevento Calcio'],'Tondela':['CD Tondela'],'Arouca':['FC Arouca'],'Vitória Setúbal':['Vitória Setúbal FC'],'OH Leuven':['Oud-Heverlee Leuven'],'FC Basel':['FC Basel 1893'],'Dep. La Coruña':['Deportivo de La Coruña','Deportivo La Coruna'],'Girona':['Girona FC'],'Brentford':['Brentford FC'],'Venezia':['Venezia FC'],'Nordsjaelland':['FC Nordsjaelland','FC Nordsjælland'],'Alavés':['Deportivo Alavés'],'F. Düsseldorf':['Fortuna Düsseldorf'],'Pescara':['Delfino Pescara 1936'],'Veria':['Veria NPS'],'FC St. Gallen':['FC St. Gallen 1879'],'Paços Ferreira':['FC Paços de Ferreira'],'Frosinone':['Frosinone Calcio'],'Marítimo':['CS Marítimo'],'Kallithea':['Athens Kallithea'],'Monza':['AC Monza'],'Sparta Prague':['AC Sparta Prague'],'Gil Vicente':['Gil Vicente FC'],'Hajduk Split':['HNK Hajduk Split'],'Académica Clince':['Académica Coimbra'],'PAS Lamia':['PAS Lamia 1964'],'Vejle':['Vejle Boldklub'],'Carpi':['AC Carpi'],'Dinamo Zagreb':['GNK Dinamo Zagreb'],'Portimonense':['Portimonense SC'],'St. Mirren':['St. Mirren FC'],'Hearts':['Heart of Midlothian FC'],'Moreirense':['Moreirense FC'],'Chaves':['GD Chaves'],'Partizan':['FK Partizan Belgrade','Partizan Belgrade'],'Athletic Bilbao':['Athletic Club','Athletic'],'Amiens SC':['SC Amiens'],'AS Nancy':['AS Nancy-Lorraine','AS Nancy Lorraine','Nancy'],'Bordeaux':['G. Bordeaux','Girondins de Bordeaux','Girondins Bordeaux','FC Girondins Bordeaux'],'Rennes':['Stade Rennais','Stade Rennais FC'],'Nantes':['FC Nantes'],'Auxerre':['AJ Auxerre'],'Lens':['RC Lens'],'Lille OSC':['LOSC Lille','Lille'],'Le Mans':['Le Mans FC','Le Mans UC 72'],'Guingamp':['EA Guingamp'],'RC Strasbourg Alsace':['RC Strasbourg','R. Strasbourg'],'Stade Reims':['Stade de Reims'],'US Créteil-Lusitanos':['US Créteil-L'],'Toulouse':['FC Toulouse','Toulouse FC'],'Grenoble Foot 38':['Grenoble','FC Grenoble D.'],'Troyes':['ESTAC Troyes'],'Stade Brestois':['Stade Brestois 29','Brest Armorique'],'Valencia':['Valencia CF'],'Cannes':['AS Cannes'],'Pau FC':['Pau'],'Clermont Foot':['Clermont Foot 63'],'GFC Ajaccio':['G. Ajaccio','GFCO Ajaccio'],'USL Dunkerque':['Dunkerque'],'Red Star FC':['Red Star FC 93','AS Red Star 93'],'Olympique Lyon':['Olympique Lyonnais'],'Olympique Marseille':['Olympique de Marseille'],'Nîmes Olympique':['Nimes'],'CS Sedan':['CS Sedan-Ardennes'],'SC Bastia':['Bastia'],'FC Sochaux':['FC Sochaux-Montbéliard'],'AS Monaco':['Monaco'],'OGC Nice':['Nice'],'Saint-Étienne':['AS Saint-Étienne'],'Borgo':['Bastia-Borgo','FC Borgo']}
GK={n(v):key(k) for k,vs in G.items() for v in [k,*vs]}
def classkey(s):return GK.get(n(s),key(s))
def bare(s):
 v=n(s); v=re.sub(r'[^a-z0-9 ]',' ',v);ts=v.split(); er={'fc','cf','ac','afc','sc','sv','ssc','cfc','as','rcd','rc','fk','sk','us','uc','cd','gd','ks','kv','vv'}
 while len(ts)>1 and ts[0] in er:ts.pop(0)
 while len(ts)>1 and ts[-1] in er:ts.pop()
 return ' '.join(ts)
held=[];history=[];new=[];recout=[];counts=C.Counter();scope=C.Counter(); fff='https://media.fff.fr/uploads/document/be176ca8e4816fad663955d58fd09f53.pdf'
for row in evidence:
 pid=row['id'];p=players.get(pid);old={key(c) for c in p['clubs']} if p else set();senior={key(c) for c in p['firstTeamClubs']} if p else set();oldclass={classkey(c) for c in p['clubs']} if p else set();oldbare={bare(c) for c in p['clubs']} if p else set();merged={}
 for e in row['changes']:
  club=e['club'];ev=e['evidence']; dates=[v.get('date') or v.get('matchDate') for v in ev if v.get('date') or v.get('matchDate')];
  if n(club)=='thonon evian grand geneve fc':
   # Source retroactively uses successor name for pre-liquidation games. Correct only actual old Ligue 1 matches.
   eligible=[v for v in ev if (v.get('date') or v.get('matchDate') or '') < '2016-12-02' and v.get('sourceClubId')=='14171' and (v.get('competition')=='ligue-1' or v.get('competition')=='Ligue 1')]
   if not eligible:
    held.append({'id':pid,'name':row['name'],'club':club,'reason':'successor cannot be inferred from prior club identity','evidence':ev});continue
   club='Évian';ev=[{**v,'historicalIdentitySource':fff,'historicalClubName':'Évian Thonon Gaillard FC, original affiliation 553251'} for v in eligible];history.append({'id':pid,'name':row['name'],'sourceLabel':e['club'],'correctedLabel':club,'reason':'FFF liquidation decision distinguishes historical club and successor','source':fff})
  if n(club) in ('cf os belenenses','belenenses sad','b sad') and any(x>='2018-07-01' for x in dates):
   held.append({'id':pid,'name':row['name'],'club':club,'reason':'post-2018 club/SAD split; hold precise entity identity','evidence':ev});continue
  if n(club)=='rwd molenbeek':
   held.append({'id':pid,'name':row['name'],'club':club,'reason':'historical/current clubs share RWD Molenbeek name; precise game-label identity not verified','evidence':ev});continue
  k=key(club)
  if k in senior:continue
  kind='newPlayerClub' if not p else 'seniorOnly' if k in old else 'answerNameRepair' if classkey(club) in oldclass or bare(club) in oldbare else 'newCareerClub'
  z=merged.setdefault(k,{'club':club,'kind':kind,'newClub':k not in old,'evidence':[],'scopes':[]})
  for v in ev:
   if v not in z['evidence'] and len(z['evidence'])<7:z['evidence'].append(v)
  for sc in e['scopes']:
   if sc not in z['scopes']:z['scopes'].append(sc)
 if not merged:continue
 ee=list(merged.values());counts.update(x['kind'] for x in ee);scope.update(sc for e in ee for sc in e['scopes']);pre=prev[pid];origsrc=set(pre.get('sources',[]));
 if any('historicalIdentitySource' in v for e in ee for v in e['evidence']):origsrc.add(fff)
 recout.append({**pre,'clubs':[x['club'] for x in ee if x['newClub']],'firstTeamClubs':[x['club'] for x in ee],'sources':sorted(origsrc)})
 new.append({'id':pid,'name':row['name'],'changes':ee})
ids={r['id'] for r in recout};summary.update({'changedExistingPlayers':sum(pid in players for pid in ids),'newPlayers':sum(pid not in players for pid in ids),'expectedAfter':len(players)+sum(pid not in players for pid in ids),'records':len(ids),'newAnswerLinks':counts['newCareerClub']+counts['answerNameRepair']+counts['newPlayerClub'],'trulyNewCareerClubLinksExistingPlayers':counts['newCareerClub'],'answerNameRepairs':counts['answerNameRepair'],'newPlayerClubLinks':counts['newPlayerClub'],'seniorOnly':counts['seniorOnly'],'firstTeamFlags':sum(counts.values()),'changedIds':sorted(ids),'sourceHistoricClubNamesCorrected':len(history),'ambiguousSuccessorClubLinksHeld':len(held),'newPlayerProfiles':[x for x in summary['newPlayerProfiles'] if x['id'] in ids],'classificationNote':'New career club means a previously absent normalized game club key after explicit reviewed equivalence and conservative affix comparison; not an exhaustive canonical worldwide club-ID deduplication. No global aliases changed.'})
for f,v in [('summary.json',summary),('records.json',recout),('evidence.json',new),('historical_identity_review.json',{'resolved':history,'held':held})]:(out/f).write_text(json.dumps(v,ensure_ascii=False,separators=(',',':'))+'\n')
print({k:v for k,v in summary.items() if not isinstance(v,(list,dict))})
