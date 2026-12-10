# Zomertransfercontrole 2026/27

Controle op 10 december 2026, voor de 69 clubs die speelbaar zijn in
Klassiek 3×3 en de internationale Solo. De Nederlandse competitiebrede
controle staat apart onder `data/nl-2024-2026`.

De lijst combineert club- en competitieregistraties van FotMob voor
bevestigde aankomsten in het zomervenster (ook eerder aangekondigd
wanneer de ingangsdatum in het zomervenster valt), inclusief huur,
terugkeer en verlenging van huur waar gedocumenteerd. De
[Premier League](https://www.premierleague.com/en/transfers/2026-27/summer)
en [Bundesliga](https://www.bundesliga.com/en/bundesliga/news/official-bundesliga-transfer-centre-summer-2026-37051)
zijn ook tegen hun officiële transferlijsten gecontroleerd.

Elke toevoeging heeft bewijs van officiële senioroptredens bij de
bestemmingsclub uit een competitieoverzicht, het spelersseizoen of
een wedstrijd. Oefenduels, jeugd, reserveteams, een contract zonder
speelminuten en geruchten tellen niet. De identiteit is gecontroleerd
op een bekende bronidentiteit, naamvariant en seniorloopbaan, of
met een clubbron als er naamgenoten zijn. Oude geldige clubs blijven
behouden.

- `audit.json`: gevonden bestemmingen, uitkomst en bronnen.
- `summary.json`: aantallen; dit is geen wereldwijde transferlijst.
- `node tools/audit_summer_transfers_2026.mjs`: controleert de toegevoegde
  bestemmingen in de spelindex en speelt voorbeeldantwoorden op het gewone
  bord in beide richtingen na.

De bronlijsten kunnen transfers missen. Geen speelbewijs betekent dat
er bij deze controle geen kwalificerende wedstrijd is teruggevonden,
niet dat de speler zeker nooit is uitgekomen.
