# Historische broncontrole Nederland – 1 januari 2027

Reproduceerbare scripts voor één beperkte bronronde. Uitvoeren vanuit een werkdirectory boven een schone checkout genaamd `FootballMind`, met `baseline-game.json` uit de bestaande databasebouwer en bronmateriaal in `sources/`. Bewaar de ruwe, eventueel auteursrechtelijk beschermde bronbestanden lokaal; neem alleen gecontroleerde feiten en verwijzingen op in de repository. Zie het rapport in data voor versies en voorwaarden. Scripts zijn snapshots van de verwerkingsronde, geen algemene importtool. Hergebruik het opgeslagen hervattingspunt en controleer bestaande koppelingen vóór een nieuwe rondgang.

- `national_candidates.py`, `verify_national.py`: match register-ID/geboortedatum en positieve senior interlandoptredens; identiteit ook via clubcontext; geen nationaliteit afleiden uit geboorteplaats.
- `fetch_wd*.py`, `plan_historical.py`: Wikidata alleen als kandidaat- en identiteitshulp; kandidaatregister `reep-candidates.json` is gebaseerd op Reep, niet zelfstandig bewijs van senioroptreden.
- `fetch_statscrew.py`, `verify_statscrew.py`: beperkte clubseizoencontrole; respecteer robots.txt en stop bij blokkering; geen volledige sitekopie, geen automatisch gevolg uit rosterplaats.
- `apply_historical.py`: uitsluitend positieve bewezen aanvullingen; voer één keer uit op de geregistreerde basisversie. Maak back-up, herbouw, voer audits uit en vergelijk de volledige spelerdatabase.
- `audit_historical_panini.mjs`: vanuit FootballMind: `node tools/audit_historical_panini.mjs ../baseline-game.json data/FootballMind_game_database.json ../sources/applied-evidence.json`.

- `apply_country_variants.py`: voeg aantoonbaar equivalente Nederlandse speltermen toe voor de landkoppelingen; dit zijn geen extra nationaliteiten.
