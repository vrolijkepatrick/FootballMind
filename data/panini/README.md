# Panini Voetbal • 1985/86–1999/00

Alle 15 Nederlandse competitiealbums zijn als bron gebruikt. Eerste Divisie
is meegenomen waar spelers individueel of op gedeelde spelersplaatjes staan.
Een teamfoto, clublogo, trainer of Oranje-plaatje telt op zichzelf niet als
speler-clubcombinatie. Een albumselectie is geen bewijs van gespeelde minuten.

De bronverwijzingen per toevoeging staan in de correctielaag. De eerste
checklist komt van [Football Cartophilic Info Exchange](https://cartophilic-info-exch.blogspot.com/2019/07/index-panini-ii.html);
clubindeling en fouten per plaatje zijn waar mogelijk met de onafhankelijke
[UFSC-checklists](https://ufsc.nl/checklists/national-leagues) gecontroleerd.
Voor 1995/96 geeft [LastSticker](https://www.laststicker.com/nl/cards/panini_dutch_voetbal_1995-1996/)
de volle namen naast de clubindeling van de PDF. Waar overduidelijke
naamvarianten handmatig zijn gelijkgetrokken, is niet op gelijkenis alleen
met bestaande FootballMind-spelers samengevoegd. `needs-review.csv` bevat
naamgenoten en onzekere varianten; deze zijn niet automatisch toegevoegd.

De browser gebruikt de bijgewerkte bronbestanden automatisch. Er is bewust
geen grote gegenereerde database aan deze wijziging toegevoegd.
Lokaal: `node tools/build_database.mjs` en `node tools/audit_panini.mjs`.
De test gebruikt de spelpagina-logica: zoeken, kiezen, indienen en het vak
weergeven, met zowel juiste als opzettelijk verkeerde clubcombinaties.

## Handmatige tweede ronde

Alle 201 regels uit de wachtrij zijn beoordeeld. 200 zijn gekoppeld aan
61 geïdentificeerde spelers; één regel was een clublogo. De audit staat in
`reviewed.csv`. Dit leverde 46 nieuwe spelers, 11 bijgewerkte profielen en
89 nieuwe speler-clubkoppelingen op. Vier spelers hadden de juiste
clubkoppeling al. Aantallen uit `summary.json` horen bij de eerste import.

Bekende fouten in de transcriptie: plaatje 75 uit 1993/94 is Ruud Kool
(FC Twente), niet Ruud Krol. Plaatje 316 uit 1998/99 is het embleem van MVV.
Michael Madsen staat bij Vitesse op plaatje 254 in 1989/90; de oorspronkelijke
transcriptie heeft een andere nummering.

Romário's PSV- en Barcelona-koppelingen en zijn wereldtitel stonden ten
onrechte ook bij vijf gelijknamige spelers. De feiten staan nu op het
gecontroleerde profiel. De Braziliaanse PSV-speler Marcelo Ramos is niet
de Marcelo van Real Madrid. `verifiedSeparateIdentity` voorkomt bij
bevestigde aparte identiteiten dat eenzelfde zoeknaam spelers alsnog
samenvoegt.
