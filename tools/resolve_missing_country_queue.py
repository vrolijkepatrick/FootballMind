#!/usr/bin/env python3
"""Close original queue rows only by exact source ID + independent identity and applicable dated evidence."""
import json,gzip,hashlib,unicodedata,re,sys,collections as C
from pathlib import Path
w=Path(sys.argv[1]);D=Path('data/carrierecontrole')
def read(p):return json.load((gzip.open if str(p).endswith('.gz') else open)(p,'rt'))
def digest(r):return hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()[:20]
def norm(s):return re.sub(r'[^a-z0-9]+',' ',''.join(c for c in unicodedata.normalize('NFKD',str(s or '').lower()) if not unicodedata.combining(c))).strip()
old={(x['file'],str(x['index']),x['rowHash'],x['land']) for f in D.glob('achterstand-*-opgelost.json.gz') for x in read(f)}
E=read(w/'final-evidence.json');sid={str(x['elevenId']):x for x in E if x['elevenId'] is not None};tid={str(x['tmId']):x for x in E if x['tmId'] is not None}
def equivalent(a,b):return norm(a)==norm(b)
def season_same(a,b):
 if not a:return False
 return str(a).replace('/','-')[:4]==str(b).replace('/','-')[:4]
out=[]
for land,n in [('Engeland','engeland-openstaand.json.gz'),('Frankrijk','frankrijk-openstaand.json.gz'),('Spanje','spanje-openstaand.json.gz'),('Spanje','spanje-tm-openstaand.json.gz')]:
 for i,r in enumerate(read(D/n)):
  h=digest(r);k=(n,str(i),h,land)
  if k in old:continue
  if n=='spanje-tm-openstaand.json.gz':x=tid.get(str(r.get('sourcePlayerId')))
  elif r.get('source')=='11footy':x=sid.get(str(r.get('sourcePlayerId',r.get('playerId'))))
  else:continue
  if not x or (r.get('fmId',r.get('id')) and r.get('fmId',r.get('id'))!=x['id']) or (r.get('name') and not equivalent(r['name'],x['name'])) or (r.get('birthDate') and r['birthDate'][:10]!=x['birthDate']):continue
  witnesses=x['clubMatches'];proof=[]
  if r.get('club'):
   for v in witnesses:
    if equivalent(r['club'],v['club']) or equivalent(r['club'],v['target']):
     if n=='spanje-tm-openstaand.json.gz':
      if v['sourcePlayerId']!=x['tmId'] or str(v['teamId'])!=str(r.get('clubId')):continue
     elif not season_same(r.get('season'),v['season']):continue
     proof.append(v)
   if not proof:continue
   kind='seniorClubConfirmed'
  else:
   if not x['tmId'] and not x['independentBirthSources']:continue
   proof=x['clubMatches']+x['nationalMatches']
   if not proof:continue
   kind='identityConfirmedOnly'
  # Preserve earlier ledger schema; each match date/ID and source retrievable; exact immutable source row digest.
  wp=[]
  for a in proof:
   v=dict(a,matchMinutes=a['minutes'],matchDate=a['date'],sourceClub=a['club'],birthDate=x['birthDate'])
   if a['sourcePlayerId']==x['tmId']:v['clubId']=a['teamId']
   wp.append(v)
  p=[{'club':proof[0]['target'],'witnesses':wp}] if kind=='seniorClubConfirmed' else [{'identityOnly':True,'witnesses':wp}]
  out.append(dict(file=n,index=i,rowHash=h,land=land,id=x['id'],kind=kind,proof=p))
print('New resolved rows',len(out),'unique players',len({x['id'] for x in out}),'by country/type',dict(C.Counter((x['land'],x['kind']) for x in out)))
(w/'queue-resolutions.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n')
