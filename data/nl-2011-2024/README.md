# Nederlandse wedstrijdspelers 2011/12–2023/24

Deze aanvulling gebruikt positieve competitieoptredens in de [Eredivisie](https://www.statscrew.com/worldfootball/l-NETERE) en [Eerste Divisie](https://www.statscrew.com/worldfootball/l-NETEER). De selectiepagina’s helpen bij het herkennen van spelers. Alleen op een selectielijst staan levert geen clubkoppeling op.

- `coverage.csv`: alle 489 clubseizoenen in dit archief, inclusief Jong-teams en afwijkende seizoenen. Een Jong-team is als reserveploeg gemarkeerd; zijn resultaten leveren nooit een koppeling met het eerste elftal op.
- `verified.csv`: één positieve bron per **nieuw toegevoegde** clubkoppeling. Bestaande clubkoppelingen blijven staan en vallen niet onder deze telling.
- `needs-review.csv`: gegevens die niet betrouwbaar aan één persoon konden worden gekoppeld. Deze zijn niet geïmporteerd.
- `summary.json`: telling van nieuwe speelbare profielen, bestaande aangevulde profielen en koppelingen.

Profielen zijn gekoppeld met een stabiel archief-ID, naam en bevestigde geboortedatum, of een unieke volledige naam met overeenkomstige clubhistorie. Bij een mogelijke dubbelganger is de koppeling uitgesteld. Isaksson is gericht gecontroleerd: de [club bevestigt de PSV-periode](https://www.psv.nl/media/artikel/uitgelicht-van-2009-naar-nu-sparta-rotterdam-psv) en het wedstrijdarchief telt 22 competitiewedstrijden voor PSV in 2011/12.

Controleer de ingeladen spelgegevens met `node tools/audit_nl_2011_2024.mjs`. De audit controleert ook dat Donny de Groot telt voor Willem II × RKC en dat de Jong Ajax-periode van Vincent Vermeij hem niet geldig maakt voor Ajax × De Graafschap.
