"""Conservative verification of explicit citizenship from indexed source profiles.
No birthplace inference, no source scraping, no Wiki-only proof.
Require exact DOB and full-name profile; Transfermarkt player IDs must agree with linked Reep ID.
KNVB youth appearances may corroborate historical national eligibility only; not senior caps.
"""
import json,re,datetime,unicodedata,collections as C,urllib.parse as U
from pathlib import Path
CANDS={x['id']:x for x in json.load(open('round2/country-candidates.json'))}
def norm(s):return re.sub(r'[^a-z0-9]+',' ',''.join(c for c in unicodedata.normalize('NFKD',str(s).lower()) if not unicodedata.combining(c))).strip()
def regex_name(s):return r'(?<![a-z0-9])'+re.escape(norm(s))+r'(?![a-z0-9])'
def datepat(s):
 d=datetime.date.fromisoformat(s);dy=d.day;m=d.month;y=d.year
 ens=['January','February','March','April','May','June','July','August','September','October','November','December'];nls=['januari','februari','maart','april','mei','juni','juli','augustus','september','oktober','november','december'];des=['Januar','Februar','März','April','Mai','Juni','Juli','August','September','Oktober','November','Dezember'];months='|'.join({ens[m-1],ens[m-1][:3],nls[m-1],nls[m-1][:3],des[m-1]})
 day=f'0?{dy}' if dy<10 else str(dy);mo=f'0?{m}' if m<10 else str(m)
 return r'(?<!\d)(?:'+str(y)+r'[-/.]'+mo+r'[-/.]'+day+'|'+day+r'[-/.]'+mo+r'[-/.]'+str(y)+'|'+day+r'\.?\s+(?:'+months+r')\.?\s+'+str(y)+'|(?:'+months+r')\.?\s+'+day+r',?\s+'+str(y)+r')(?!\d)'
countries={'Kingdom of the Netherlands':('Nederland',['Netherlands','Nederland','Nederlands','Dutch','Niederlande','Holland']),
 'United Kingdom':(None,['England','Scotland','Wales','Northern Ireland']),
 'Serbia':('Servië',['Serbia','Serbien','Servië']),'Finland':('Finland',['Finland','Finnland','Fins','Finnish']),
 'Democratic Republic of the Congo':('DR Congo',['DR Congo','Congo DR','Congo, Democratic Republic','Democratic Republic of the Congo','DR Congo (Zaire)']),
 'Ghana':('Ghana',['Ghana','Ghanaian']),'Australia':('Australië',['Australia','Australien','Australië','Australian']),
 'Nigeria':('Nigeria',['Nigeria','Nigerian']),'Germany':('Duitsland',['Germany','Deutschland','Duitsland','German']),
 'Greece':('Griekenland',['Greece','Griechenland','Griekenland','Greek'])}
countries.update({'Belgium':('België',['Belgium','Belgique','België','Belgie','Belgien']),'Montenegro':('Montenegro',['Montenegro']),'Hungary':('Hongarije',['Hungary','Hongarije','Ungarn']),'Argentina':('Argentinië',['Argentina','Argentinië','Argentinien','Argentine']),'Kingdom of Denmark':('Denemarken',['Denmark','Denemarken','Dänemark']),'Suriname':('Suriname',['Suriname']),'Canada':('Canada',['Canada','Kanada']),'South Africa':('Zuid-Afrika',['South Africa','Zuid-Afrika','Südafrika']),'Switzerland':('Zwitserland',['Switzerland','Zwitserland','Schweiz','Suisse'])})
domains=('transfermarkt.com','transfermarkt.nl','transfermarkt.de','worldfootball.net','voetbal.com','soccerbase.com','footballdatabase.eu','national-football-teams.com','datencenter.dfb.de','premierleague.com','uefa.com','fifa.com','vi.nl','espn.com','playmakerstats.com','zerozero.pt','footballtransfers.com','besoccer.com','onsoranje.nl','eu-football.info','transfermarkt.co.uk','transfermarkt.us','11v11.com','heraclesstatistieken.nl','fcupdate.nl','teamwass.eu','prideofanglia.com','antwerpsupporter.be','necarchief.nl','rodajcvoetbalacademie.nl','fbref.com')
def acceptedhost(host):return any(host==d or host.endswith('.'+d) for d in domains)
def chunks(t):
 for seg in re.split(r'\n-{10,}\n',t):
  l=seg.strip().splitlines();m=re.search(r'\((https?://[^\s]+)\)\s*$',l[0]) if l else None
  if not m:continue
  url=m.group(1);host=U.urlsplit(url).hostname or '';t=l[0][:m.start()].strip();yield t,url,host,'\n'.join(l[1:])
def explicit(p,block,host):
 if p['country'] not in countries:return None
 label,alts=countries[p['country']]
 # No country claim solely based on birth or club country. Extract precisely labelled value.
 namechars=norm(p['name'])
 if 'onsoranje.nl' in host:
  if p['country']!='Kingdom of the Netherlands':return None
  body=block.split('Source query:')[-1] if False else block
  if not re.search(r'\bInterlands\s*\n\s*[1-9]\d*\b',body,re.I) and not re.search(r'Laatste wedstrijden van '+re.escape(p['name'])+r'[\s\S]{0,400}(?:Nederland O\d{2}|Jong Oranje)\s+\d+|Laatste wedstrijden van '+re.escape(p['name'])+r'[\s\S]{0,400}\d+\s+(?:Nederland O\d{2}|Jong Oranje)',body,re.I):return None
  if not re.search(r'Nederlands elftal mannen|Jong Oranje mannen|Nederland O\d{2}|Oranje O\d{2}|Nederlands Olympisch elftal',body,re.I):return None
  # Registry citizenship / independently matched DOB, and explicit biography nationality. Youth is not senior.
  if not re.search(r'\bNederlands(?:e)?(?:[- ](?:\w+))?\b|voetballer uit Nederland',p.get('intro',''),re.I):return None
  senior=bool(re.search(r'### Nederlands elftal mannen|Team\s*\n\s*Nederlands elftal mannen',body,re.I))
  return ('Nederland','KNVB actual '+('senior' if senior else 'youth/age-group')+' international appearances; nationality corroboration only')
 pat=r'(?:Citizenship|Nationality|Nationaliteit|Nationalität|Staatsangehörigkeit|Nation)\s*(?::|\|)'
 countryalts='|'.join(re.escape(a) for a in sorted(alts,key=len,reverse=True))
 if p['country']=='United Kingdom':
  # distinguish England, Scotland, Wales, Northern Ireland, require explicit national label in independent profile and biography.
  m_en={'England':('Engeland',r'\b(?:Engels|English)\b'),'Scotland':('Schotland',r'\b(?:Schots|Scottish)\b'),'Wales':('Wales',r'\b(?:Welsh|Welshe)\b'),'Northern Ireland':('Noord-Ierland',r'\b(?:Noord-Iers|Northern Irish)\b')}
 else:m_en={}
 for m in re.finditer(pat,block,re.I):
  val=block[m.end():m.end()+210].lstrip(' |:*\t\n')
  # leading value may be icon alt text (e.g. Image: Netherlands); no following unlabelled unrelated words.
  v=re.match(r'(?:Image:\s*)?(?P<ct>'+countryalts+r')(?=\W|$)',val,re.I)
  if not v:continue
  if label is None:
   real=next(a for a in alts if a.lower()==v['ct'].lower());lab,rx=m_en[real]
   if not re.search(rx,p['intro'],re.I):continue
  else:lab=label
  return lab,'explicit labelled nationality/citizenship: '+v['ct']
 return None
def check(p,title,url,host,body):
 if not acceptedhost(host):return None
 # Title or main H1 exact name; source query and snippets of other players do not count.
 path=U.urlsplit(url).path;is_tm='transfermarkt.' in host
 if is_tm:
  i=re.search(r'/spieler/(\d+)(?:/|$)',path)
  if i and p['tm'] and i[1]!=p['tm']:return None
 titleok=bool(re.search(regex_name(p['name']),norm(title)))
 headok=any(re.search(regex_name(p['name']),norm(l)) for l in body.splitlines() if re.match(r'^#{1,3}\s+',l) and len(l)<100)
 if not titleok and not (host.endswith(('onsoranje.nl','heraclesstatistieken.nl','prideofanglia.com','necarchief.nl')) and headok):return None
 if is_tm and not i and not re.search(r'/trainer/\d+',path):return None
 if not re.search(datepat(p['dob']),body,re.I):return None
 # exact date must appear near a DOB label or in the source's player's bio metadata.
 dateok=False
 for m in re.finditer(r'Date of birth(?:/Age)?|Geboorte\s*\xad?datum|Geburtsdatum|Born:|Birth date|Birthday|Geb\.?/leeftijd|Gebdatum|Geb\.\s*datum',body,re.I):
  if re.search(datepat(p['dob']),body[m.end():m.end()+100],re.I):dateok=True;break
 if not dateok:return None
 result=explicit(p,body,host)
 if not result:return None
 return dict(id=p['id'],name=p['name'],country=result[0],sourceEvidence=result[1],source=url,sourceTitle=title,sourcePlayerId=p['tm'] if is_tm and i else None,birthDate=p['dob'],qid=p['qid'],identityEvidence='exact full name and birth date plus previous positive first-team StatsCrew independently linked stable ID; source national label or actual KNVB national eligibility')
R={}; attempt=C.defaultdict(list);holds=[]
# Search index may truncate different fields on separate retrievals of the same URL.
# Aggregate only exact URL for the same candidate, never across profiles.
profiles=C.defaultdict(dict)
def collect(p,t):
 for title,url,host,body in chunks(t):
  if not acceptedhost(host):continue
  # header or H1 must contain full player name before collecting; generic KNVB/club archive accepted only by H1.
  titleok=bool(re.search(regex_name(p['name']),norm(title)))
  headok=any(re.search(regex_name(p['name']),norm(l)) for l in body.splitlines() if re.match(r'^#{1,3}\s+',l) and len(l)<100)
  if not titleok and not (host.endswith(('onsoranje.nl','heraclesstatistieken.nl','prideofanglia.com','necarchief.nl')) and headok):continue
  entry=profiles[p['id']].setdefault(url,[title,host,[]])
  if body not in entry[2]:entry[2].append(body)
for f in Path('round2').glob('search-batch-*.txt'):
 t=f.read_text()
 for p in CANDS.values():collect(p,t)
for f in Path('round2').glob('*search.jsonl'):
 for line in f.read_text().splitlines():
  for r in json.loads(line):
   if r['id'] in CANDS:collect(CANDS[r['id']],r.get('text',''))
for id,entries in profiles.items():
 p=CANDS[id]
 for url,(title,host,body) in entries.items():
  a=check(p,title,url,host,'\n'.join(body))
  if a:R.setdefault(id,{})[url]=a
  else:attempt[id].append({'url':url,'title':title})
good=[]
for id,rs in R.items():
 if len({r['country'] for r in rs.values()})!=1:holds.append({'id':id,'reason':'conflicting confirmed nationality sources'});continue
 # prefer governing body, direct senior or explicit labelled source, then direct club/sports stats
 a=sorted(rs.values(),key=lambda x:('KNVB actual youth' in x['sourceEvidence'], 'transfermarkt.' not in x['source'],len(x['source'])))[0]
 a['sources']=list(rs);good.append(a)
json.dump(good,open('round2/country-confirmed.json','w'),ensure_ascii=False,indent=2)
json.dump([{'id':i,'name':CANDS[i]['name'],'candidateCountry':CANDS[i]['country'],'checkedSources':attempt[i],'reason':'no exact identity plus direct explicit nationality/KNVB proof yet'} for i in CANDS if i not in {r['id'] for r in good}]+holds,open('round2/country-held.json','w'),ensure_ascii=False)
print('direct nationality verified',len(good));print([(x['name'],x['country'],x['sourceEvidence']) for x in good])
