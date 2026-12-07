# Controle Willem II

- Hoofdbron: [Eredivisie-optredens van Willem II](https://www.voetbalstats.nl/allespereclub.php?clubid=121).
  Dezelfde wedstrijdarchieven voor 19 andere clubs zijn gekoppeld op
  speler-ID, niet op een gelijke naam.
- Voor bestaande FootballMind-profielen is de identiteit gecontroleerd
  via een eerder gekoppeld archief-ID, geboortedatum, een bestaande
  clubkoppeling bij een unieke naam of een clubpublicatie.
- Nieuwe profielen zijn alleen gemaakt bij gedocumenteerde optredens
  voor minimaal twee clubs en zonder aannemelijk bestaand dubbel.
  Naamgenoten en niet bevestigde profielen blijven in `needs-review.csv`.
- Jaap Stam was al goedgekeurd. De ontbrekende Willem II-link van
  Adil Ramzi volgt zowel uit het wedstrijdarchief als uit de
  [selectiegeschiedenis van Willem II](https://www.willem-ii.nl/artikel/selectie-1999-2000-dit-een-goed-stel).
  Gerrie Deijkers is de apart gecontroleerde Eerste Divisie-aanvulling,
  met een [wedstrijd uit 1969](https://www.voetbalarchieven.nl/competitie/eerste-divisie-1969-1970/)
  en een [PSV-clubpublicatie](https://www.psv.nl/media/artikel/laatste-gerrie-deijkers-trofee-voor-legendary-psv).
- Alleen eerste-elftaloptredens zijn als nieuwe clubkoppelingen toegevoegd.
  `verified.csv` bevat de bronverwijzingen per speler. Speelstanden,
  moeilijkheidsgraden, scores en logo’s zijn niet aangepast.

Controle: `node tools/audit_willem_ii.mjs`.
