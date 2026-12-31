#!/usr/bin/env python3
"""Final review of candidate changes: deduplicate reviewed literal club aliases, and hold ambiguous historic identities."""
import json,re,sys,unicodedata,collections as C
from pathlib import Path
base,work=map(Path,sys.argv[1:]);d=json.loads(base.read_text());P={x['id']:x for x in d['players']}
def norm(s):return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn')).strip()
def key(s):return d['clueAliases'].get(norm(s),norm(s))
# Literal alternate spellings of the same contemporary senior club; no successor mergers.
G={
'Feyenoord':['Feyenoord Rotterdam'],'Vitesse':['Vitesse Arnhem'],'Telstar':['SC Telstar'],'De Graafschap':['De Graafschap Doetinchem'],
'Benfica':['SL Benfica'],'Spezia Calcio':['Spezia'],'1. FC Köln':['1.FC Köln'],'1.FC Nuremberg':['1. FC Nürnberg'],
'Pescara':['Delfino Pescara 1936'],'Genoa':['Genoa CFC'],'FC Empoli':['Empoli'],'Crotone':['FC Crotone'],
'Celtic':['Celtic FC'],'Aberdeen FC':['Aberdeen'],'Club Brugge':['Club Brugge KV'],'TSG Hoffenheim':['TSG 1899 Hoffenheim'],
'Fiorentina':['ACF Fiorentina'],'FC Basel':['FC Basel 1893'],'Palermo':['Palermo FC']
}
# Palermo has a 2019 insolvency/reformation; do not conclude historical identity from the alias alone.
# For exact alternate naming after 2019 only; otherwise preserve the original source's distinct existing label.
G.pop('Palermo')
aliases={key(v):k for k,vs in G.items() for v in [k,*vs]}
def physical(s):return key(aliases.get(key(s),s))
held=json.loads((work/'held.json').read_text())
raw=json.loads((work/'evidence.json').read_text())
final=[];changes=[];variantlinks=0
for r in raw:
 p=P[r['id']];old={key(a) for a in p['clubs']};oldp={physical(a) for a in p['clubs']};oldf={key(a) for a in p['firstTeamClubs']};ck={};fk={};proof=[];actualnew=set();variants=set()
 for w in r['clubMatches']:
  target=w['target'];k=key(target)
  if k in {'b sad','sk beveren'} or 'palermo' in k:
   held.append(dict(id=r['id'],name=r['name'],reason='historical/successor club identity requires separate review',club=target,source=w['source'],matchId=w.get('matchId',w.get('gameId'))));continue
  # Preserve source's verified known clue if no mapping needed; otherwise use established common clue.
  target=aliases.get(k,target);k=key(target);ph=physical(target)
  if k not in old:
   ck[k]=target
   if ph not in oldp:actualnew.add(ph)
   else:variants.add(ph)
  if k not in oldf:fk[k]=target
  if k not in old or k not in oldf:proof.append({**w,'target':target})
 # A club-name variant itself is not a new football club; repeated season witnesses are retained for audit only.
 ch=dict(r['change'],clubs=sorted(ck.values()),firstTeamClubs=sorted(fk.values()))
 if not(ch['clubs'] or ch['firstTeamClubs'] or ch['internationalTeams']):continue
 r.update(change=ch,clubMatches=proof,newPhysicalClubCount=len(actualnew),clubNameVariantLinks=len(variants))
 final.append(r);changes.append(ch);variantlinks+=len(variants)
summary=json.loads((work/'summary.json').read_text());summary.update(improved=len(changes),countries=sum(bool(x['internationalTeams']) for x in changes),newClubs=sum(x['newPhysicalClubCount'] for x in final),clubNameVariantLinks=variantlinks,newClueLinks=sum(len(x['clubs']) for x in changes),firstTeamClubs=sum(len(x['firstTeamClubs']) for x in changes),firstTeamPhysicalPairs=sum(len({physical(a) for a in x['firstTeamClubs']} - {physical(a) for a in P[x['id']]['firstTeamClubs']}) for x in changes),matchWitnesses=sum(len(x['clubMatches'])+len(x['nationalMatches']) for x in final),heldRecords=len(held),heldProfiles=len({x['id'] for x in held}),paniniImproved=sum(any('FM-PANINI-' in s for s in P[x['id']]['sourceIds']) for x in changes))
for n,v in [('final-changes',changes),('final-evidence',final),('final-held',held),('final-summary',summary)]: (work/(n+'.json')).write_text(json.dumps(v,ensure_ascii=False,separators=(',',':'))+'\n')
print(json.dumps(summary,indent=2))
