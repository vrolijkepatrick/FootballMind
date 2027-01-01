import json,urllib.request,urllib.parse,time,pathlib,concurrent.futures,sys
D=pathlib.Path('sources/wd-extra')
a=json.load(open('sources/national-wd-extra.json'));qs=sorted(set(x['reep']['key_wikidata'] for x in a));N=30
def fetch(j):
 ids=qs[j:j+N];p=D/('batch-%02d.json'%(j//N+1))
 if p.exists():
  try:
   d=json.load(p.open());assert set(ids)<=set(d['entities']);return len(ids)
  except:pass
 url='https://www.wikidata.org/w/api.php?'+urllib.parse.urlencode(dict(action='wbgetentities',ids='|'.join(ids),props='claims|sitelinks|labels',languages='en|nl',sitefilter='enwiki|nlwiki',format='json',maxlag=5))
 for tries in range(3):
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'FootballMind-Hobby/1.0 (https://github.com/vrolijkepatrick/FootballMind)','Accept':'application/json','Accept-Encoding':'gzip'})
   with urllib.request.urlopen(req,timeout=40) as response:
    raw=response.read()
    if response.headers.get('Content-Encoding')=='gzip':
     import gzip;raw=gzip.decompress(raw)
   d=json.loads(raw);assert set(ids)<=set(d['entities']),str(d)[:300]
   p.write_bytes(raw);time.sleep(.6);print(p.name,len(ids),len(raw),flush=True);return len(ids)
  except Exception as e:
   print(p.name,'error',str(e)[:150],flush=True);time.sleep((tries+1)*3)
 return 0
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:print('total',sum(ex.map(fetch,range(0,len(qs),N))),flush=True)
