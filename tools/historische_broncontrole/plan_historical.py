import json,csv,glob,re,unicodedata,collections as C
from pathlib import Path
P={x['id']:x for x in json.load(open('baseline-game.json'))['players']}
pan={pid:p for pid,p in P.items() if not p['internationalTeams'] and any(s.startswith('FM-PANINI-') for s in p['sourceIds'])}
raw={k:v for f in glob.glob('sources/wd/batch-*.json') for k,v in json.load(open(f))['entities'].items()}
cand={p['id']:p['reep'] for p in json.load(open('sources/panini-wd-candidates.json'))}
def norm(s):return re.sub(r'[^a-z0-9]+',' ',''.join(c for c in unicodedata.normalize('NFKD',str(s or '').lower()) if not unicodedata.combining(c))).strip()
# Exact club QIDs, using team register and established FootballMind spellings; exclude historically ambiguous predecessors.
qids={'Q24904':'ADO Den Haag','Q292618':'AGOVV Apeldoorn','Q191264':'AZ','Q81888':'Ajax','Q221927':'De Graafschap','Q370712':'Excelsior','Q875169':'FC Den Bosch','Q1045811':'FC Dordrecht','Q876699':'FC Eindhoven','Q1061627':'FC Emmen','Q24711':'FC Groningen','Q19603':'FC Twente','Q24680':'FC Utrecht','Q738060':'FC Volendam','Q516795':'FC Wageningen','Q134241':'Feyenoord','Q854167':'Fortuna Sittard','Q749589':'Go Ahead Eagles','Q854141':'HFC Haarlem','Q636315':'Helmond Sport','Q11961':'Heracles Almelo','Q876568':'MVV Maastricht','Q332642':'NAC Breda','Q318348':'NEC','Q269151':'PEC Zwolle','Q11938':'PSV','Q1053450':'RBC Roosendaal','Q24699':'RKC Waalwijk','Q24719':'Roda JC','Q875120':'SC Cambuur','Q200321':'SC Heerenveen','Q648382':'SC Veendam','Q209895':'Sparta Rotterdam','Q1149034':'TOP Oss','Q1071713':'Telstar','Q24689':'VVV-Venlo','Q219233':'Vitesse','Q332664':'Willem II'}
print('club QIDs',len(qids))
def val(s):return s.get('datavalue',{}).get('value',{})
def y(s):
 try:return int(val(s)['time'][1:5])
 except:return None
def years(p):
 ys=set()
 for u in p['sources']:
  a=re.search(r'voetbal[l]?[-_](\d\d)(?:\.html|\b)',u)
  if a:
   yr=int(a[1]);yr+=(1900 if yr>=80 else 2000)
   if 1985<=yr-1<=1999:ys.add(yr-1)
  a=re.search(r'(?<!\d)(19\d{2})[-_/](19\d{2}|2000)(?!\d)',u)
  if a:
   yy=int(a[1]);zz=int(a[2])
   if 1985<=yy<=1999 and zz==yy+1:ys.add(yy)
 return ys
pairs=C.defaultdict(dict);identity={}
for pid,p in pan.items():
 yr=years(p);r=cand.get(pid);pcs=set(p['clubs'])
 if not yr:continue
 if r:
  b=r['date_of_birth'];q=r['key_wikidata'];e=raw.get(q,{})
  if not (16<=max(yr)-int(b[:4])<=46 and 14<=min(yr)-int(b[:4])<=45):continue
  if norm(r['name'])!=norm(p['name']):continue
  hits=[]
  for s in e.get('claims',{}).get('P54',[]):
   if s['rank']=='deprecated':continue
   club=qids.get(val(s['mainsnak']).get('id'));a=s.get('qualifiers',{})
   lo=next((v for x in a.get('P580',[]) if (v:=y(x)) is not None),None);hi=next((v for x in a.get('P582',[]) if (v:=y(x)) is not None),None)
   apps=[]
   for sn in a.get('P1350',[]):
    try:apps.append(float(val(sn)['amount']))
    except:pass
   if club not in pcs or not lo or not hi or lo>hi:continue
   valid=sorted(yy for yy in yr if lo-1<=yy<=hi and 15<=yy-int(b[:4])<=46)
   if valid:
    for yy in valid:pairs[(club,yy)][pid]={'name':p['name'],'id':pid,'dob':b,'qid':q,'basis':'Panini album + dated Wikidata club membership for candidate identity; actual appearances independently required','wdClubStatement':s['id'],'wdStart':lo,'wdEnd':hi,'wdApps':max(apps,default=None)}
    hits.append({'club':club,'start':lo,'end':hi,'appearances':max(apps,default=None),'years':valid,'statement':s['id']})
  identity[pid]={'qid':q,'hits':hits,'albumYears':sorted(yr),'firstTeamClubOverlap':[c for c in p['firstTeamClubs'] if any(a['club']==c for a in hits)]}
 # Single-club album allows independently matching exact club and season without using P54.
 if len(pcs)==1 and next(iter(pcs)) in qids.values():
  club=next(iter(pcs))
  for yy in yr:
   if not r or 15<=yy-int(r['date_of_birth'][:4])<=46:
    pairs[(club,yy)].setdefault(pid,{'name':p['name'],'id':pid,'dob':r['date_of_birth'] if r else None,'qid':r['key_wikidata'] if r else None,'basis':'Single-club Panini album, exact club and source season'})
# Candidate ranking includes actual gaps only; exclude ones with already proven first team from greedy unless missing country (all).
plan=[{'club':c,'year':yy,'players':list(xs.values()),'potential':len(xs),'newSeniorPotential':sum(c not in P[pid]['firstTeamClubs'] for pid in xs)} for (c,yy),xs in pairs.items()]
plan.sort(key=lambda x:(-x['newSeniorPotential'],-x['potential'],x['year'],x['club']))
print('candidate club-season pairs',len(plan),'candidate players',len({z['id'] for p in plan for z in p['players']}))
# Greedy maximum coverage, prioritize unproven senior club relationships and rare candidate profiles.
seen=set();pids=set();order=[]
while plan:
 def score(x):return sum((0 if (z['id'],x['club']) in seen else (2 if x['club'] not in P[z['id']]['firstTeamClubs'] else .5))+(1 if z['id'] not in pids else 0) for z in x['players'])
 plan.sort(key=lambda x:(score(x),x['potential']),reverse=True)
 x=plan.pop(0);x['marginalPriority']=score(x)
 if not x['marginalPriority']:break
 order.append(x);seen|={(z['id'],x['club']) for z in x['players']};pids|={z['id'] for z in x['players']}
print('top 25',[(x['club'],x['year'],x['potential'],x['newSeniorPotential'],x['marginalPriority']) for x in order[:25]])
json.dump(order,open('sources/statscrew-plan.json','w'),ensure_ascii=False)
json.dump(identity,open('sources/wd-identity-overlap.json','w'),ensure_ascii=False)
