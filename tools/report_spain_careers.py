"""Generate review files and permanent Spain progress after successful local audits."""
import json,gzip,hashlib,unicodedata,re,collections,datetime,glob,sys
from pathlib import Path
out=Path('../spain-final');src=Path('../sources/spain');dest=Path('data/carrierecontrole')
def read(p):return json.loads(Path(p).read_text())
def write(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def gz(p,v):Path(p).write_bytes(gzip.compress((json.dumps(v,ensure_ascii=False,separators=(',',':'))+'\n').encode(),mtime=0))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def norm(s):return re.sub(r'[^a-z0-9]','',''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c)))
s=read(out/'summary.json'); profiles={p['id']:p for p in read('../spain-baseline-game.json')['players']}
# Match Wikidata identity only if exact name and DOB in independent 11footy/TM crosswalk, NOT club proof.
import csv,zipfile,io
tm={}
with zipfile.ZipFile('../sources/tm.zip') as z:
 name='players.csv.gz'
 with gzip.GzipFile(fileobj=z.open(name)) as f:
  for p in csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig')):
   tm[p['player_id']]=(p.get('date_of_birth','')[:10],norm(p.get('name','')))
statements={}
for f in sorted(src.glob('wd-carriere-*.json')):
 for raw in read(f)['results']['bindings']:
  r={k:v['value'] for k,v in raw.items()}
  sid=r['stmt'].rsplit('/',1)[-1]
  if sid not in statements:
   r['refs']=[];r['status']='review only; no independent first-team verification';t=r.get('tm','');pid='TM'+t
   if pid in profiles and t in tm and r.get('dob','')[:10]==tm[t][0] and tm[t][0] and norm(r.get('personLabel',''))==tm[t][1] and tm[t][1] in {norm(n) for n in [profiles[pid]['name'],*profiles[pid].get('aliases',[])]}:
    r['candidateFMId']=pid
   statements[sid]=r
  if raw.get('refURL') and r['refURL'] not in statements[sid]['refs']:statements[sid]['refs'].append(r['refURL'])
wiki=list(statements.values()); wikiids={r['candidateFMId'] for r in wiki if 'candidateFMId' in r}
selection=read(src/'wd-club-selection.json')
for fn,v in [('spanje-wijzigingen',read(out/'evidence.json')),('spanje-openstaand',read(out/'review.json')),('spanje-tm-openstaand',read(out/'tm_held.json')),('spanje-wikidata-openstaand',wiki),('spanje-wikidata-clubselectie',selection)]:gz(dest/(fn+'.json.gz'),v)
write(dest/'spanje-individuele-verificatie.json',read(src/'manual.json'));write(dest/'spanje-historisch-openstaand.json',read(out/'historical_held.json'));write(dest/'spanje-nieuwe-identiteiten-openstaand.json',read(out/'held_new.json'))
s.update(wikiStatements=len(wiki),wikiUniquePlayers=len({r['person'] for r in wiki}),wikiReferencedURLs=len({v for r in wiki for v in r['refs']}),wikiClubsWithStatements=len({r['club'] for r in wiki}),wikiIdentityOnlyUniqueFMIds=len(wikiids))
write(out/'summary.json',s)
print('Wikidata', {k:v for k,v in s.items() if k.startswith('wiki')})
