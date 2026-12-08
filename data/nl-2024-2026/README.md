# Nederlandse wedstrijdspelers 2024/25–2026/27

Deze aanvulling omvat reguliere competitiewedstrijden t/m **8 december 2026** in de [Eredivisie](https://www.fotmob.com/leagues/57/matches/eredivisie) en [Eerste Divisie](https://www.fotmob.com/leagues/111/matches/eerste-divisie). Per wedstrijd zijn de elf basisspelers en daadwerkelijk ingevallen wissels gebruikt. Het wedstrijd-ID, de competitie, datum en club-ID's zijn gecontroleerd. Dezelfde achternaam, een plek op de bank of een optreden bij Jong Ajax/PSV/AZ/FC Utrecht geldt niet als bewijs voor het eerste elftal.

- 1683 van 1683 gespeelde wedstrijden met verifieerbare opstellingvermeldingen; 114 van 114 clubseizoenen volledig gedekt binnen deze peildatum.
- 378 nieuwe spelers, 265 bestaande profielen aangevuld, 698 nieuwe koppelingen en 77 groepen apart gehouden voor identiteitscontrole.
- `verified.csv`: controlespoor per nieuwe koppeling. `matches.csv`: de gebruikte wedstrijdlinks. `coverage.csv`: dekking per club en seizoen. Raadpleeg `needs-review.csv` voor niet ingevoerde twijfelgevallen.
- De wedstrijd VVV-Venlo–Heracles van 7 augustus 2026 is extra geverifieerd met het [officiële verslag met opstellingen](https://www.heracles.nl/2026/08/07/verslagvvvher/). Een gedeeld placeholder-ID werd alleen vervangen bij een ondubbelzinnige naam-, club- en bronmatch.

- De identiteiten van [Ronald Koeman Jr.](https://eredivisie.nl/clubs/telstar/spelers/ronald-koeman-jr/), [Jens Mathijsen](https://www.willem-ii.nl/speler/jens-mathijsen) en [Mauro Júnior](https://www.psv.nl/teams/speler/mauro-junior) zijn apart bevestigd. Voor Mauro is daarnaast zijn [Heracles-seizoen 2019/20](https://www.statscrew.com/worldfootball/stats/t-HERAL361/y-2019) uit de vorige reviewwachtrij verwerkt.

## Huurspelers 2026/27

Het bestand `loan-checks.csv` controleert 82 gemelde huurperiodes uit de [Eredivisie-transferlijst](https://www.vi.nl/nieuws/zomertransfers-eredivisie-seizoen-2026-27-alle-clubs-op-een-rij) en [beide divisies](https://www.elfvoetbal.nl/binnenland/287487/transferoverzicht-eredivisie-en-eerste-divisie-zomer-2026). Voor 79 huurperiodes is een eerste-elftaloptreden in 2026/27 bevestigd en geverifieerd in de speldata. Bij drie meldingen ontbreekt zo'n wedstrijd; een huurcontract alleen levert geen spelkoppeling op. Een geldige eerdere periode blijft tellen (bijvoorbeeld Filip Krastev bij PEC Zwolle).

Bovenop de competitiewedstrijden zijn 75 wedstrijdopstellingen en invalbeurten uit de KNVB Beker, de Johan Cruijff Schaal en Europese duels van deze clubs gecontroleerd. De bijbehorende bronnen staan in `supplementary-matches.csv`. Zo telt Diego Pugno voor Ajax dankzij zijn [bekerdebuut](https://english.ajax.nl/articles/comfortably-through-to-the-next-round/), niet omdat hij voor Jong Ajax uitkwam.

[Julian Brandt](https://www.ajax.nl/club/pers/persberichten/ajax-contracteert-julian-brandt/) kwam transfervrij; hij is geen huurling. [Marc-André ter Stegen](https://www.fcbarcelona.com/en/football/first-team/news/4550198/ter-stegen-loaned-to-ajax) is gehuurd van Barcelona. De bestaande profielen zijn aangevuld, niet opgesplitst.

Controleer de ingeladen spelgegevens met `node tools/audit_nl_2024_2026.mjs`.
