"""Verify retained Panini identity/played matches against limited StatsCrew club-season fact checks."""
import json,re,unicodedata,collections as C,datetime,pathlib
from lxml import html
base=json.load(open('round2/baseline-game.json'));P={p['id']:p for p in base['players']};rc=json.load(open('sources/reep-candidates.json'));pan={pid:p for pid,p in P.items() if not p['internationalTeams'] and any(s.startswith('FM-PANINI-') for s in p['sourceIds'])}
def norm(s):return re.sub(r'[^a-z0-9]+',' ',''.join(c for c in unicodedata.normalize('NFKD',str(s or '').lower()) if not unicodedata.combining(c))).strip()
def key(s):return norm(s)
def cell(c):return ' '.join(c.text_content().split())
def sid(rr):
 a=[v for v in rr.xpath('.//a/@href') if '/worldfootball/stats/p-' in v]
 return re.search(r'/p-([^/?#]+)',a[0])[1] if len(a)==1 else None
def table_rows(path):
 h=html.parse(path)
 for t in h.xpath('//table'):
  tr=t.xpath('.//tr')
  if not tr:continue
  header=[cell(c) for c in tr[0].xpath('./td|./th')]
  for rr in tr[1:]:
   r=[cell(c) for c in rr.xpath('./td|./th')]
   if len(r)!=len(header):continue
   yield dict(zip(header,r)),sid(rr)
def date(s):
 for f in ('%B %d, %Y','%b %d, %Y'):
  try:return datetime.datetime.strptime(s,f).date().isoformat()
  except:pass
 return None
selected=json.load(open('round2/selected.json'))
hits=C.defaultdict(list);held=[];allrows=[]
names=C.defaultdict(set)
for p in P.values():
 for nm in [p['name'],*p['aliases']]:names[norm(nm)].add(p['id'])
for src in selected:
 roster=C.defaultdict(list)
 stat=C.defaultdict(list)
 for r,i in table_rows(src['rosterPath']):
  if not i or 'Birth Date' not in r:continue
  roster[i].append({'id':i,'name':r['Player'],'dob':date(r['Birth Date']),'birthplace':r.get('Hometown')})
 for r,i in table_rows(src['statsPath']):
  if not i or not r.get('GP','').isdigit() or int(r['GP'])<=0:continue
  stat[i].append({'id':i,'name':r['Player'],'games':int(r['GP']),'starts':int(r['GS']) if r.get('GS','').isdigit() else None})
 statsbyname=C.defaultdict(list)
 for i,rs in stat.items():
  if len(roster.get(i,[]))!=1 or len(rs)!=1:continue
  rr=roster[i][0];ss=rs[0]
  if not rr['dob'] or not norm(rr['name'])==norm(ss['name']) or not 15<=src['year']-int(rr['dob'][:4])<=46:continue
  d={**rr,**ss,'club':src['club'],'sourceClub':src['sourceClub'],'season':str(src['year'])+'/'+str((src['year']+1)%100).zfill(2),'year':src['year'],'league':src['league'],'roster':src['roster'],'stats':src['stats'],'sourcePlayerURL':'https://www.statscrew.com/worldfootball/stats/p-'+i}
  statsbyname[norm(rr['name'])].append(d);allrows.append(d)
 for p in src['players']:
  nm=norm(p['name']);pid=p['id']
  if names[nm]!={pid} or len(nm.split())<2:held.append({'id':pid,'club':src['club'],'season':src['year'],'reason':'ambiguous game identity'});continue
  arr=statsbyname.get(nm,[])
  if len(arr)!=1:held.append({'id':pid,'name':p['name'],'club':src['club'],'season':src['year'],'reason':'no unique positive same-ID stats and roster with DOB'});continue
  a=arr[0]
  if p.get('dob') and p['dob']!=a['dob']:held.append({'id':pid,'name':p['name'],'club':src['club'],'season':src['year'],'reason':'register vs archive DOB mismatch','registerDOB':p['dob'],'archiveDOB':a['dob']});continue
  if len(rc.get(pid,[]))>0 and not any(norm(r['name'])==nm and r['date_of_birth']==a['dob'] for r in rc[pid]):held.append({'id':pid,'name':p['name'],'club':src['club'],'season':src['year'],'reason':'Reep candidates do not agree with archive DOB'});continue
  hits[pid].append({**a,'identityBasis':p['basis'],'wdClubStatement':p.get('wdClubStatement'),'wikidataQid':p.get('qid'),'archiveBirthDateVerified':True})
# Prior verified source IDs can independently anchor fresh positive appearances in the checked new season tables.
prev=json.load(open('sources/sc-confirmed.json'))
priorOwner={}
for row in prev:
 for w in row['witnesses']:
  k=(w['id'],w['dob'],norm(w['name']))
  assert k not in priorOwner or priorOwner[k]==row['id']
  priorOwner[k]=row['id']
for a in allrows:
 k=(a['id'],a['dob'],norm(a['name']))
 pid=priorOwner.get(k)
 if not pid:continue
 if names[norm(a['name'])]!={pid}:continue
 if not any(w['club']==a['club'] and w['season']==a['season'] for w in hits[pid]):
  hits[pid].append({**a,'identityBasis':'prior verified stable StatsCrew player ID + exact DOB/name, fresh positive played games','archiveBirthDateVerified':True})
# reject any one StatsCrew source identity or DOB collision across game IDs. No name-only cross-link.
owners=C.defaultdict(set)
for pid,arr in hits.items():
 for a in arr:owners[a['id']].add(pid)
for pid,arr in list(hits.items()):
 if len({a['id'] for a in arr})!=1 or len({a['dob'] for a in arr})!=1 or any(len(owners[a['id']])!=1 for a in arr):
  held.append({'id':pid,'reason':'multiple or shared StatsCrew source identities'});del hits[pid]
# Same stable source player ID plus exact name and DOB permits positive club proof in other actually checked club-season tables.
for pid,arr in hits.items():
 first=arr[0];already={(v['club'],v['season']) for v in arr}
 for a in allrows:
  if a['id']==first['id'] and a['dob']==first['dob'] and norm(a['name'])==norm(first['name']) and (a['club'],a['season']) not in already:
   arr.append({**a,'identityBasis':'same verified StatsCrew stable player ID, DOB, exact full name in both dated club tables','archiveBirthDateVerified':True});already.add((a['club'],a['season']))
result=[]
for pid,a in sorted(hits.items()):
 p=P[pid]
 old={key(c) for c in p['clubs']};senior={key(c) for c in p['firstTeamClubs']}
 cl=sorted({v['club'] for v in a if key(v['club']) not in old});ft=sorted({v['club'] for v in a if key(v['club']) not in senior})
 result.append({'id':pid,'name':p['name'],'clubAdditions':cl,'firstTeamAdditions':ft,'witnesses':a,'countryCandidate':next((r['nationality'] for r in rc.get(pid,[]) if r['date_of_birth']==a[0]['dob']),None)})
summary={'checkedClubSeasons':len(selected),'targetPlayerClubSeasonRows':sum(len(x['players']) for x in selected),'targetUniquePlayers':len({z['id'] for p in selected for z in p['players']}),'linkedPlayers':len(result),'improvedClubPlayers':sum(bool(x['clubAdditions'] or x['firstTeamAdditions']) for x in result),'newClubs':sum(len(x['clubAdditions']) for x in result),'seniorConfirmations':sum(len(x['firstTeamAdditions']) for x in result),'positiveMatchSeasonWitnesses':sum(len(x['witnesses']) for x in result),'heldRecords':len(held),'heldUniquePlayers':len({x['id'] for x in held})}
print(json.dumps(summary,indent=2)); print([(x['name'],x['clubAdditions'],x['firstTeamAdditions']) for x in result[:10]])
json.dump(result,open('round2/sc-confirmed.json','w'),ensure_ascii=False);json.dump(held,open('round2/sc-held.json','w'),ensure_ascii=False);json.dump(summary,open('round2/sc-summary.json','w'),ensure_ascii=False)
