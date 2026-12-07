# Eerste-elftalspelers 2000/01 t/m 2010/11

De 11 seizoenen zijn per competitie en club aangeleverd als positieve
wedstrijdoptredens uit het StatsCrew-wedstrijdarchief:
[Eredivisie](https://www.statscrew.com/worldfootball/l-NETERE/y-2000) en
[Eerste Divisie](https://www.statscrew.com/worldfootball/l-NETEER/y-2000),
met hetzelfde seizoensarchief tot en met 2010/11. Een selectie zonder optreden
of een jeugdteam telt niet als bewijs. De bronkolom verwijst naar de club,
competitie en het seizoen waarin het aantal optredens is vastgelegd.

We gebruiken een stabiel bron-ID; een bestaand spelprofiel wordt alleen
gekoppeld bij een overeenkomende naam plus geboortedatum, een gecontroleerde
spellingvariant met dezelfde geboortedatum, of een unieke naam met
bevestigde overlap in de clubcarrière. Twijfelgevallen blijven in
`needs-review.csv`. Geboortedatums zelf staan niet in dit overzicht.

- `verified.csv`: de nieuwe clubkoppelingen, één controleerbare bron per club.
- `coverage.csv`: bronbeschikbaarheid en positieve optredens per clubseizoen.
- `summary.json`: aantallen van deze import, niet van eerdere imports.
- Eenduidige oude en nieuwe clubnamen zijn gelijkgetrokken. Zie bijvoorbeeld
  [Almere City / FC Omniworld](https://almerecity.nl/geschiedenis/),
  [FC Oss / TOP Oss](https://toposs.nl/club/historie),
  [BV Emmen / FC Emmen](https://fcemmen.nl/historie/) en
  [BV Veendam / SC Veendam](https://nos.nl/artikel/250818-bv-veendam-wordt-sc-veendam).

Deze import verandert geen spelregels, moeilijkheden of opgeslagen scores.
Controle: `node tools/audit_nl_2000_2011.mjs`.
