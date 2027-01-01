"""Preserve original country label AND its equivalent Dutch gameplay clue, not distinct nationalities."""
import json,gzip, pathlib as P
root=P.Path('FootballMind')
path=root/'data/FootballMind_career_corrections.json'; c=json.load(open(path)); by={r['id']:r for r in c['players'] if 'id' in r}
e=json.load(open('sources/applied-evidence.json'))
d={'Romania':'Roemenië','Hungary':'Hongarije','United States':'Verenigde Staten','Austria':'Oostenrijk','Australia':'Australië','South Africa':'Zuid-Afrika','Slovakia':'Slowakije',"Cote d'Ivoire":'Ivoorkust','Estonia':'Estland','Latvia':'Letland','Slovenia':'Slovenië','Comoros':'Comoren','Tunisia':'Tunesië','Iraq':'Irak','North Macedonia':'Noord-Macedonië','The Gambia':'Gambia'}
num=0
for row in e:
 a=row['change']['internationalTeams']
 extra=[d[x] for x in a if x in d and d[x] not in a];num+=len(extra)
 if extra:
  row['countryLabelVariants']=extra
  row['change']['internationalTeams']+=extra
  r=by[row['id']];r['internationalTeams']=list(dict.fromkeys(r['internationalTeams']+extra))
path.write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
P.Path('sources/applied-evidence.json').write_text(json.dumps(e,ensure_ascii=False))
with gzip.open(root/'data/carrierecontrole/panini-2027-01-01-bewijzen.json.gz','wt',encoding='utf-8') as f:json.dump(e,f,ensure_ascii=False,separators=(',',':'))
p=P.Path('sources/applied-summary.json');s=json.load(open(p));s['countryNameVariantLinks']=num;s['countryClueLinks']=num+s['countryLinks'];p.write_text(json.dumps(s,ensure_ascii=False,indent=2));print('Dutch variants',num)
