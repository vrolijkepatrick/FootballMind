/* Recognisable club pool for international Solo only; Teams retains its pool. */
const FootballMindSoloWorld = (() => {
  // FotMob team IDs, verified against the relevant team/league pages.
  const crests = Object.freeze({
    "Ajax":8593,"PSV":8640,"Feyenoord":10235,"AZ":10229,"FC Twente":8611,
    "FC Utrecht":9908,"SC Heerenveen":10228,"FC Groningen":8674,"Vitesse":8277,
    "Manchester United":10260,"Manchester City":8456,"Liverpool":8650,"Arsenal":9825,
    "Chelsea":8455,"Tottenham Hotspur":8586,"Newcastle United":10261,"Aston Villa":10252,
    "Everton":8668,"West Ham United":8654,"Leeds United":8463,
    "Brighton & Hove Albion":10204,"Southampton":8466,"Crystal Palace":9826,
    "Real Madrid":8633,"Barcelona":8634,"Atlético Madrid":9906,"Sevilla":8302,"Valencia":10267,
    "Villarreal":10205,"Real Sociedad":8560,"Real Betis":8603,
    "Bayern München":9823,"Borussia Dortmund":9789,"Bayer Leverkusen":8178,"Schalke 04":10189,
    "Hamburger SV":9790,"Werder Bremen":8697,"Eintracht Frankfurt":9810,"RB Leipzig":178475,
    "Borussia Mönchengladbach":9788,"VfB Stuttgart":10269,
    "Juventus":9885,"AC Milan":8564,"Inter":8636,"AS Roma":8686,"Napoli":9875,"Lazio":8543,
    "Fiorentina":8535,"Atalanta":8524,"Parma":10167,
    "Paris Saint-Germain":9847,"Olympique Marseille":8592,"Olympique Lyon":9748,"AS Monaco":9829,"LOSC Lille":8639,
    "Benfica":9772,"FC Porto":9773,"Sporting CP":9768,"Celtic":9925,"Rangers":8548,
    "Anderlecht":8635,"Club Brugge":8342,"Galatasaray":8637,"Fenerbahçe":8695,"Beşiktaş":10188
  });
  const clubs = Object.freeze(Object.keys(crests));
  for (const [name,id] of Object.entries(crests)) FOOTBALLMIND_CLUB_LOGOS[normalise(name)] ??= [name,id];

  const topClubs = new Set(["Ajax","PSV","Feyenoord","Barcelona","Real Madrid","Manchester United","Liverpool","Arsenal","Chelsea","Manchester City","Bayern München","Borussia Dortmund","Juventus","AC Milan","Inter","Paris Saint-Germain"]);
  const easyClubs = new Set([...topClubs,"Tottenham Hotspur","Atlético Madrid","AS Roma","Napoli","Benfica"]);
  // Familiarity is a separate quality signal, never an answer restriction.
  const familiarNames = new Set((
    "Lionel Messi|Cristiano Ronaldo|Ronaldo|Ronaldinho|Kaká|Neymar|Romário|Rivaldo|Cafu|Roberto Carlos|Marcelo|Dani Alves|Robinho|Adriano|Raphinha|Vinícius Júnior|Rodrygo|Casemiro|Fabinho|Alisson|Ederson|Thiago Silva|David Luiz|Willian|Oscar|Lucas Moura|Gabriel Jesus|Gabriel Martinelli|Philippe Coutinho|Richarlison|Antony|Douglas Costa|Alex Sandro|Danilo|Éder Militão|Bruno Guimarães|Júlio César|Dida|Bebeto|Juninho Pernambucano|Sylvinho|Fábio Aurélio|Elano|Zé Roberto|Diego|Dante|Luiz Gustavo|" +
    "Diego Maradona|Gabriel Batistuta|Hernán Crespo|Javier Zanetti|Diego Milito|Sergio Agüero|Ángel Di María|Gonzalo Higuaín|Paulo Dybala|Lautaro Martínez|Julián Álvarez|Enzo Fernández|Alexis Mac Allister|Javier Mascherano|Juan Sebastián Verón|Carlos Tevez|Ariel Ortega|Claudio Caniggia|Pablo Aimar|Javier Saviola|Esteban Cambiasso|Walter Samuel|Nicolás Otamendi|Éver Banega|Ezequiel Lavezzi|Mauro Icardi|Lisandro Martínez|Alejandro Garnacho|Erik Lamela|" +
    "Kylian Mbappé|Antoine Griezmann|Olivier Giroud|Thierry Henry|Patrick Vieira|Robert Pirès|Sylvain Wiltord|Nicolas Anelka|Karim Benzema|David Trezeguet|Zinedine Zidane|Didier Deschamps|Marcel Desailly|Laurent Blanc|Lilian Thuram|Bixente Lizarazu|Fabien Barthez|Claude Makélélé|Emmanuel Petit|William Gallas|Bacary Sagna|Samir Nasri|Franck Ribéry|Kingsley Coman|Ousmane Dembélé|Paul Pogba|N'Golo Kanté|Raphaël Varane|Hugo Lloris|Benjamin Pavard|Lucas Hernández|Theo Hernández|Eduardo Camavinga|Aurélien Tchouaméni|Marcus Thuram|Christopher Nkunku|Adrien Rabiot|Anthony Martial|Moussa Diaby|Dimitri Payet|Blaise Matuidi|Patrice Evra|Eric Cantona|Djibril Cissé|Louis Saha|Florent Malouda|Yohan Cabaye|Mathieu Flamini|Mikaël Silvestre|Hatem Ben Arfa|Lassana Diarra|Christian Karembeu|Youri Djorkaeff|Jérôme Rothen|" +
    "Cesc Fàbregas|Xavi|Andrés Iniesta|Sergio Busquets|David Villa|Fernando Torres|David Silva|Juan Mata|Santi Cazorla|Xabi Alonso|Raúl|Iker Casillas|Gerard Piqué|Carles Puyol|Sergio Ramos|Jordi Alba|Pedro|Álvaro Morata|Fernando Llorente|Dani Carvajal|Isco|Koke|Saúl Ñíguez|Marcos Alonso|César Azpilicueta|Jesús Navas|Pepe Reina|David de Gea|Mikel Arteta|Rodri|Ferran Torres|Pedri|Gavi|Lamine Yamal|Nico Williams|Dani Olmo|Marco Asensio|Paco Alcácer|Javi Martínez|Thiago Alcântara|Ander Herrera|Álvaro Arbeloa|José Antonio Reyes|Joaquín|Fernando Hierro|Gaizka Mendieta|" +
    "Gianluigi Buffon|Paolo Maldini|Franco Baresi|Alessandro Nesta|Fabio Cannavaro|Gennaro Gattuso|Andrea Pirlo|Alessandro Del Piero|Francesco Totti|Roberto Baggio|Christian Vieri|Filippo Inzaghi|Luca Toni|Antonio Cassano|Mario Balotelli|Marco Materazzi|Gianluca Zambrotta|Gianfranco Zola|Gianluca Vialli|Roberto Mancini|Jorginho|Marco Verratti|Gianluigi Donnarumma|Federico Chiesa|Nicolò Barella|Sandro Tonali|Leonardo Bonucci|Giorgio Chiellini|Lorenzo Insigne|Ciro Immobile|Giuseppe Rossi|Dino Baggio|Paolo Di Canio|Fabrizio Ravanelli|" +
    "David Beckham|Wayne Rooney|Paul Scholes|Steven Gerrard|Frank Lampard|John Terry|Rio Ferdinand|Gary Neville|Michael Owen|Alan Shearer|Harry Kane|Raheem Sterling|Marcus Rashford|Jude Bellingham|Bukayo Saka|Phil Foden|Jack Grealish|Declan Rice|Mason Mount|Jadon Sancho|Trent Alexander-Arnold|Kyle Walker|Kieran Trippier|Ashley Cole|Sol Campbell|Joe Cole|Peter Crouch|Emile Heskey|Robbie Fowler|Steve McManaman|Paul Ince|Paul Gascoigne|Andy Cole|Teddy Sheringham|Ian Wright|David Seaman|Jamie Carragher|Jordan Henderson|James Milner|Owen Hargreaves|Michael Carrick|Gareth Barry|Shaun Wright-Phillips|Aaron Lennon|Theo Walcott|Danny Welbeck|Alex Oxlade-Chamberlain|Daniel Sturridge|Joe Hart|" +
    "Lothar Matthäus|Jürgen Klinsmann|Rudi Völler|Oliver Kahn|Michael Ballack|Bastian Schweinsteiger|Miroslav Klose|Philipp Lahm|Toni Kroos|Mesut Özil|Sami Khedira|Thomas Müller|Manuel Neuer|Mario Götze|Marco Reus|İlkay Gündoğan|Leroy Sané|Kai Havertz|Timo Werner|Serge Gnabry|Joshua Kimmich|Leon Goretzka|Antonio Rüdiger|Mats Hummels|Jérôme Boateng|Shkodran Mustafi|Per Mertesacker|Bernd Leno|Marc-André ter Stegen|Kevin Trapp|Lukas Podolski|Dietmar Hamann|Michael Rummenigge|Karl-Heinz Rummenigge|Andreas Möller|Stefan Effenberg|Andreas Brehme|Berti Vogts|Jens Lehmann|Jürgen Kohler|Christian Ziege|Oliver Bierhoff|Torsten Frings|" +
    "Luís Figo|Rui Costa|Deco|Ricardo Carvalho|Pepe|Nani|João Félix|Bernardo Silva|Bruno Fernandes|Diogo Jota|João Cancelo|Rúben Dias|Vitinha|Rafael Leão|Gonçalo Ramos|Ricardo Quaresma|Paulo Ferreira|Maniche|Simão|Miguel|Nuno Gomes|Nuno Mendes|Danilo Pereira|Renato Sanches|João Moutinho|Diogo Dalot|André Gomes|Fábio Coentrão|" +
    "Kevin De Bruyne|Eden Hazard|Romelu Lukaku|Thibaut Courtois|Vincent Kompany|Dries Mertens|Axel Witsel|Marouane Fellaini|Mousa Dembélé|Jan Vertonghen|Toby Alderweireld|Thomas Vermaelen|Youri Tielemans|Leandro Trossard|Jérémy Doku|Yannick Carrasco|Divock Origi|Christian Benteke|Michy Batshuayi|Timothy Castagne|Daniel Van Buyten|" +
    "Christian Eriksen|Peter Schmeichel|Kasper Schmeichel|Michael Laudrup|Brian Laudrup|Jon Dahl Tomasson|Dennis Rommedahl|Jesper Grønkjær|Thomas Gravesen|Daniel Agger|Simon Kjær|Pierre-Emile Højbjerg|Andreas Christensen|Rasmus Højlund|Martin Braithwaite|Zlatan Ibrahimović|Henrik Larsson|Freddie Ljungberg|Kim Källström|Olof Mellberg|Alexander Isak|Dejan Kulusevski|Victor Lindelöf|Emil Forsberg|Jesper Blomqvist|Tomas Brolin|" +
    "Luka Modrić|Ivan Rakitić|Mario Mandžukić|Davor Šuker|Zvonimir Boban|Robert Prosinečki|Ivan Perišić|Mateo Kovačić|Dejan Lovren|Joško Gvardiol|Marcelo Brozović|Igor Tudor|Alen Bokšić|Niko Kranjčar|Darijo Srna|Nemanja Vidić|Dejan Stanković|Dušan Tadić|Aleksandar Kolarov|Branislav Ivanović|Nemanja Matić|Dušan Vlahović|Siniša Mihajlović|Predrag Mijatović|Lazar Marković|Mateja Kežman|Luis Suárez|Edinson Cavani|Diego Forlán|Darwin Núñez|Federico Valverde|Diego Godín|José María Giménez|Lucas Torreira|Rodrigo Bentancur|Ronald Araújo|Álvaro Recoba|Enzo Francescoli|" +
    "Johan Cruijff|Johan Cruyff|Marco van Basten|Ruud Gullit|Frank Rijkaard|Ronald Koeman|Dennis Bergkamp|Patrick Kluivert|Edgar Davids|Clarence Seedorf|Edwin van der Sar|Marc Overmars|Jaap Stam|Arjen Robben|Robin van Persie|Wesley Sneijder|Rafael van der Vaart|Virgil van Dijk|Frenkie de Jong|Matthijs de Ligt|Memphis Depay|Cody Gakpo|Denzel Dumfries|Daley Blind|Georginio Wijnaldum|Luuk de Jong|Klaas-Jan Huntelaar|Ruud van Nistelrooy|Giovanni van Bronckhorst|Phillip Cocu|Frank de Boer|Ronald de Boer|Roy Makaay|Boudewijn Zenden|Mark van Bommel|Dirk Kuyt|Ryan Babel|Nigel de Jong|Michael Reiziger|Johan Neeskens|Ruud Krol|Wim Jonk|Johnny Heitinga|John Heitinga|Nathan Aké|Stefan de Vrij|Justin Kluivert|Xavi Simons|Tijjani Reijnders"
  ).split("|").map(FootballMindData.norm));
  const isFamiliar = p => p.legend || [p.name,...(p.aliases||[])].some(n => familiarNames.has(FootballMindData.norm(n)));
  let lastDatabase = null, cache = new Map(), recent = [];
  function sharedCount(a, b, knownIds) {
    let count = 0, i = 0, j = 0;
    const known = new Set();
    while (i < a.length && j < b.length) {
      if (a[i] === b[j]) { count++; if (knownIds.has(a[i])) known.add(knownIds.get(a[i])); i++; j++; }
      else if (a[i] < b[j]) i++;
      else j++;
    }
    return {count,known:known.size};
  }

  function build(database, rows) {
    if (lastDatabase !== database) { lastDatabase=database; cache=new Map(); recent=[]; }
    const key=rows.join("|");
    if (cache.has(key)) return cache.get(key);
    const aliases=database.clueAliases;
    const pool=clubs.map(name=>({name,key:FootballMindData.clueKey(name,aliases)}));
    const graph=[];
    const knownIds = new Map(database.players.flatMap((p,i)=>isFamiliar(p)?[[i,FootballMindData.norm(p.name)]]:[]));
    const seen=new Set();
    for(const entry of pool) {
      const players=database.cluePlayers[entry.key] || [];
      if(!database.clubPlayers[entry.key]?.length || seen.has(entry.key)) continue;
      seen.add(entry.key);
      const support = rows.map(name=>{
        const opposite = database.cluePlayers[FootballMindData.clueKey(name,aliases)] || [];
        return {name,...sharedCount(players,opposite,knownIds)};
      }).filter(r=>r.count);
      graph.push({...entry,support});
    }
    cache.set(key,graph);
    return graph;
  }

  function generate(database, rows, minimum, random=Math.random, level="medium") {
    const easy=level==="easy";
    const pool=build(database,rows).filter(c=>!easy||easyClubs.has(c.name));
    const seen=new Map();
    for (const names of recent) for(const name of names) seen.set(name,(seen.get(name)||0)+1);
    const choices=pool.map(c=>({name:c.name,
      rows:c.support.filter(r=>r.count>=minimum && (!easy || r.known>=2)).map(r=>r.name),
      weight:(seen.get(c.name)||0)+random()
    })).filter(c=>c.rows.length>=5).sort((a,b)=>a.weight-b.weight)
      .map(c=>({...c, rowSet:new Set(c.rows)}));

    // Grow columns around a less recently used club; prune whenever fewer
    // than five country/award rows can still satisfy all selected clubs.
    function pick(columns,support,next,budget) {
      if(columns.length===5) return !easy || columns.filter(c=>topClubs.has(c)).length>=3 ? {columns,support} : null;
      if(support.length<5 || next.length<5-columns.length || --budget.left<0) return null;
      for(let i=0;i<=next.length-(5-columns.length);i++){
        const club=next[i], common=support.filter(row=>club.rowSet.has(row));
        if(common.length<5) continue;
        const got=pick([...columns,club.name],common,next.slice(i+1),budget);
        if(got) return got;
        if(budget.left<=0) break;
      }
      return null;
    }
    function shuffle(values) {
      return values.map(name=>({name,n:random()})).sort((a,b)=>a.n-b.n).map(v=>v.name);
    }
    for(const first of choices){
      const other=choices.filter(c=>c!==first && first.rows.filter(r=>c.rowSet.has(r)).length>=5);
      const match=pick([first.name],first.rows,other,{left:280});
      if(!match) continue;
      recent.push(match.columns);
      if(recent.length>10)recent.shift();
      return {rows:shuffle(match.support).slice(0,5),columns:shuffle(match.columns)};
    }
    throw new Error("Geen volledig oplosbaar internationaal bord gevonden. Probeer opnieuw.");
  }
  return { clubs, crests, generate, easyClubs, topClubs, isFamiliar };
})();
