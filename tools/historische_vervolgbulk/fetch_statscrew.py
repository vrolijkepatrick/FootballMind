"""Limited, rate-limited fact verification from public StatsCrew season pages; no full database replication."""
import json,re,time,urllib.request,urllib.error,unicodedata,pathlib,collections as C,sys
from lxml import html
D=pathlib.Path('sources/sc');D.mkdir(exist_ok=True)
plan=json.load(open('round2/plan.json'))
limit=int(sys.argv[1]) if len(sys.argv)>1 else 25
last=0
def norm(s):return re.sub(r'[^a-z0-9]+',' ',''.join(c for c in unicodedata.normalize('NFKD',str(s or '').lower()) if not unicodedata.combining(c))).strip()
# Explicit literal spelling / same historic entity. Never join separate successor clubs.
G={
'Ajax':['AFC Ajax'],'AZ':["AZ '67 Alkmaar","AZ '67",'AZ Alkmaar','AZ'],
'ADO Den Haag':['FC Den Haag','ADO Den Haag'],'FC Den Bosch':["FC Den Bosch '67",'FC Den Bosch'],
'De Graafschap':['BV De Graafschap','De Graafschap'],'Excelsior':['SBV Excelsior','Excelsior Rotterdam','Excelsior'],
'FC Dordrecht':['FC Dordrecht'],'FC Eindhoven':['FC Eindhoven','Eindhoven VV','EVV Eindhoven'],
'FC Emmen':['FC Emmen','BV Emmen'],'FC Groningen':['FC Groningen'],'FC Twente':['FC Twente'],'FC Utrecht':['FC Utrecht'],'FC Volendam':['FC Volendam'],
'Feyenoord':['Feyenoord','Feyenoord Rotterdam'],'Fortuna Sittard':['Fortuna Sittard'],'Go Ahead Eagles':['Go Ahead Eagles'],
'HFC Haarlem':['HFC Haarlem'],'Helmond Sport':['Helmond Sport'],'Heracles Almelo':["SC Heracles '74",'Heracles Almelo','Heracles'],
'MVV Maastricht':['MVV','MVV Maastricht'],'NAC Breda':['NAC Breda','NAC'],'NEC':['NEC Nijmegen','NEC'],
'PEC Zwolle':["PEC Zwolle '82","FC Zwolle",'PEC Zwolle'],'PSV':['PSV Eindhoven','PSV'],'RBC Roosendaal':['RBC Roosendaal','RBC'],
'RKC Waalwijk':['RKC Waalwijk','RKC'],'Roda JC':['Roda JC','Roda JC Kerkrade'],
'SC Cambuur':['SC Cambuur','SC Cambuur Leeuwarden','Cambuur Leeuwarden'],'SC Heerenveen':['SC Heerenveen','SC Heerenveen','Heerenveen'],
'SC Veendam':['SC Veendam','BV Veendam'],'Sparta Rotterdam':['Sparta Rotterdam'],'TOP Oss':['TOP Oss','FC Oss'],
'Telstar':['SC Telstar','Telstar'],'VVV-Venlo':['VVV Venlo','VVV-Venlo','VVV'],'Vitesse':['Vitesse','SBV Vitesse','Vitesse Arnhem'],'Willem II':['Willem II','Willem II Tilburg'],'FC Wageningen':['FC Wageningen'],'AGOVV Apeldoorn':['AGOVV Apeldoorn']}
alias={norm(a):c for c,v in G.items() for a in [c,*v]}
def get(url,p):
 global last
 if p.exists():return p.read_bytes()
 wait=5.2-(time.monotonic()-last)
 if wait>0:time.sleep(wait)
 last=time.monotonic()
 req=urllib.request.Request(url,headers={'User-Agent':'FootballMind-Hobby/1.0 (https://github.com/vrolijkepatrick/FootballMind)'})
 try:
  with urllib.request.urlopen(req,timeout=25) as r:
   if not r.geturl().startswith('https://www.statscrew.com/'):raise ValueError('unexpected redirect')
   b=r.read()
  if len(b)<5000:raise ValueError('short response')
  p.write_bytes(b);print('read',p.name,len(b),flush=True);return b
 except urllib.error.HTTPError as e:
  print('HTTP',e.code,url,flush=True)
  if e.code in (403,429):raise SystemExit('Access restriction: stop')
  return None
 except Exception as e:print('error',url,e,flush=True);return None
index={}
def getindex(y,league):
 k=(y,league)
 if k in index:return index[k]
 p=D/f'{league}-{y}.html'
 if k==(1985,'NETERE') and not p.exists():p.write_bytes(pathlib.Path('sources/statscrew-1985.html').read_bytes())
 b=get(f'https://www.statscrew.com/worldfootball/l-{league}/y-{y}',p)
 m=C.defaultdict(list)
 if b:
  s=html.fromstring(b)
  for a in s.xpath('//a[contains(@href,"/worldfootball/roster/t-")]'):
   roster=a.get('href');n=a.getnext()
   if n is None or n.tag!='a' or '/stats/t-' not in (n.get('href') or ''):continue
   prev=a.getprevious()
   text=(prev.tail if prev is not None else a.getparent().text) or ''
   text=re.sub(r'\s*\([^)]*\)\s*-\s*$','',text).strip()
   nm=alias.get(norm(text))
   if nm:m[nm].append({'club':nm,'sourceClub':text,'roster':roster,'stats':n.get('href'),'league':league,'year':y})
 index[k]=m
 print('index',y,league,len(m),'names',list(m),flush=True)
 return m
done=[];held=[]
p=pathlib.Path('round2/selected.json')
for x in plan:
 if len(done)>=limit:break
 co=x['club'];yy=x['year'];z=getindex(yy,'NETERE').get(co,[])
 if not z and yy>=1996:z=getindex(yy,'NETEER').get(co,[])
 if len(z)!=1:held.append({'club':co,'year':yy,'reason':'club-season not uniquely mapped or unavailable in source'});continue
 r=z[0];code=re.search(r'/t-([^/]+)/y-',r['stats'])[1]
 rfile=D/f'{code}-{yy}-roster.html';sfile=D/f'{code}-{yy}-stats.html'
 if code=='FCTTW310' and yy==1985 and not rfile.exists():rfile.write_bytes(pathlib.Path('sources/statscrew-twente-roster.html').read_bytes());sfile.write_bytes(pathlib.Path('sources/statscrew-twente-stats.html').read_bytes())
 rb=get(r['roster'],rfile);sb=get(r['stats'],sfile)
 if not rb or not sb:held.append({'club':co,'year':yy,'reason':'request missing'});continue
 done.append({**x,**r,'rosterPath':str(rfile),'statsPath':str(sfile)})
 p.write_text(json.dumps(done,ensure_ascii=False,indent=2));(pathlib.Path('round2/source-held.json')).write_text(json.dumps(held,ensure_ascii=False))
 print('selected',len(done),co,yy,'target candidates',len(x['players']),flush=True)
print('done',len(done),'held',len(held),flush=True)
