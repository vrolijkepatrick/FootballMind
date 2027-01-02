import json,collections as C,pathlib as P
root=P.Path('round5/wyscout-mirror/processed-v2/files')
matches=json.load(open('round5/wyscout/matches.json'))
profiles=C.defaultdict(dict); clubs={}; witnesses={}; counts=C.Counter(); rejects=C.Counter()
for m in matches:
 f=root/(m['matchId']+'.json')
 if not f.exists():raise Exception(f)
 d=json.load(open(f));tm={int(k):v['team'] for k,v in d['teams'].items()};assert len(tm)==2
 for k,v in tm.items():
  assert v['type']=='club' and (v['area']['name']==m['land'] or (m['land'],v['area']['name'],v['name']) in {('England','Wales','Swansea City'),('France','Monaco','Monaco')});clubs[k]=v
 registered={int(k):{int(p['player']['wyId']):p['player'] for p in v if p and p.get('player') and p['player'].get('wyId')} for k,v in d['players'].items()}
 candidates=C.defaultdict(list)
 for e in d['events']:
  if e['eventName'] not in {'Pass','Shot','Duel','Free Kick','Save attempt','Goalkeeper leaving line','Clearance','Interruption','Others on the ball'} or e.get('eventName')=='Interruption':continue
  if e['matchId']!=int(m['matchId']) or e['matchPeriod'] not in ('1H','2H') or e['playerId']==0 or e['teamId'] not in tm or e['eventSec']<0:continue
  if e['playerId'] not in registered[e['teamId']]:rejects['not in corresponding team']+=1;continue
  candidates[(e['teamId'],e['playerId'])].append(e)
 opposing=C.defaultdict(set)
 for ti,pi in candidates:opposing[pi].add(ti)
 for (ti,pi),events in candidates.items():
  if len(opposing[pi])!=1:rejects['opposing team']+=1;continue
  p=registered[ti][pi]
  if not p.get('birthDate') or not p.get('firstName') or not p.get('lastName'):rejects['DOB/name missing']+=1;continue
  signature=(p['firstName'],p.get('middleName',''),p['lastName'],p['birthDate'])
  profiles[pi][signature]=p
  event=events[0]
  w={'matchId':int(m['matchId']),'matchDate':m['date'],'matchLabel':m['label'],'league':{'England':'Premier League','France':'Ligue 1','Spain':'La Liga'}[m['land']],'country':m['land'],'teamId':ti,'club':tm[ti]['name'],'officialClub':tm[ti]['officialName'],'sourcePlayerId':pi,'birthDate':p['birthDate'],'eventId':event['id'],'eventName':event['eventName'],'eventPeriod':event['matchPeriod'],'eventSecond':event['eventSec'],'source':'https://github.com/koenvo/wyscout-soccer-match-event-dataset/blob/ebc4c54c1093c420a81ce442c69e4186fab33bb4/processed-v2/files/'+m['matchId']+'.json'}
  h=witnesses.setdefault((pi,ti),{'count':0,'first':w,'last':w});h['count']+=1
  if w['matchDate']<h['first']['matchDate']:h['first']=w
  if w['matchDate']>h['last']['matchDate']:h['last']=w
  counts[m['land']]+=1
print('matches',len(matches),'players',len(profiles),'club pairs',len(witnesses),'positive match rows',counts,'rejects',rejects)
out=[]
for (pi,ti),w in witnesses.items():
 if len(profiles[pi])!=1:rejects['conflicting player profile']+=1;continue
 p=next(iter(profiles[pi].values()));out.append({'player':p,'witness':w})
json.dump(out,open('round5/wyscout/positive.json','w'),ensure_ascii=False)
print('consistent IDs',len({x['player']['wyId'] for x in out}),'club pairs',len(out),'teams:',[(k,v['name'],v['officialName']) for k,v in clubs.items()])
