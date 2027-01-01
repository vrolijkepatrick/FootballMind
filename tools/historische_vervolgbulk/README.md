# Historische vervolg-bulk Nederland, 1 januari 2027

Snapshots van de uitgevoerde scripts. Vanuit een directory boven FootballMind, met de vorige broncache `sources/`, de exacte baseline in `round2/baseline-game.json` en de nieuwe, lokaal bewaarde bronresultaten in `round2/`. De ruwe HTML en webzoekresultaten zijn niet gepubliceerd; gebruik de bewijsregels, bron-ID's, gecontroleerde bronlinks en zoekpogingen in het hervattingsbestand. Niet opnieuw blind downloaden of dezelfde zoekvragen stellen.

* `fetch_statscrew.py`: beperkte selectie uit de eerder bewaarde historische wachtrij, reeds gecontroleerde en geblokkeerde clubseizoenen overslaan; respecteer het 5,2 seconden-interval en stop bij toegangsbeperking.
* `verify_statscrew.py`: daadwerkelijke positieve wedstrijden, unieke bron-ID, exacte datum en naam, eerdere bewezen koppelingen hergebruiken.
* `parse_citizenship.py`: exacte naam/geboortedatum en expliciete nationale gegevens op het profiel, geen geboorteplaats als nationaliteit. KNVB-jeugdinterlands uitsluitend aanvullend bewijs voor nationale speelgerechtigdheid (géén bevestiging seniorinterland of cluboptreden). Gelijke URL-resultaten mogen worden samengenomen, geen informatie tussen verschillende spelers vermengen.
* `apply_followup.py`: behoud bestaande data; twee expliciet dubbel genationaliseerde profielen handmatig beoordeeld; geen losse Wikidata-nationaliteiten toevoegen.
* `audit_historical_followup.mjs`: vergelijk actuele herbouw met de vastgelegde baseline en alle nieuwe bewijsregels.

De nieuwe permanente hervattingslijst vervangt het hervattingspunt voor deze historische scope; eerdere bewijsbestanden blijven onveranderd.
