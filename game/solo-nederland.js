/* Dutch 5×5 uses the canonical clue index; medium can include a season topscorer row. */
const FootballMindSoloNederland = (() => {
  const clubs = Object.freeze([
    "ADO Den Haag","AZ","Ajax","Almere City FC","De Graafschap","Excelsior","FC Den Bosch",
    "FC Dordrecht","FC Eindhoven","FC Emmen","FC Groningen","FC Twente","FC Utrecht","FC Volendam",
    "FC Wageningen","Feyenoord","Fortuna Sittard","Go Ahead Eagles","HFC Haarlem","Helmond Sport",
    "Heracles Almelo","MVV Maastricht","NAC Breda","NEC","PEC Zwolle","PSV","RBC Roosendaal",
    "RKC Waalwijk","Roda JC","SC Cambuur","SC Heerenveen","SC Veendam","SVV","SVV/Dordrecht '90",
    "Sparta Rotterdam","TOP Oss","Telstar","VVV-Venlo","Vitesse","Willem II"
  ]);
  // Every Easy board includes all three giants; medium includes familiar
  // smaller professional clubs, historical and lower-profile sides are hard only.
  const easyClubs = Object.freeze([
    "Ajax","PSV","Feyenoord","AZ","FC Twente","FC Groningen","FC Utrecht",
    "SC Heerenveen","Sparta Rotterdam","ADO Den Haag","NEC","Willem II"
  ]);
  const mediumClubs = Object.freeze([...easyClubs,
    "FC Volendam","Roda JC","MVV Maastricht","NAC Breda","Heracles Almelo",
    "VVV-Venlo","Vitesse","PEC Zwolle","Go Ahead Eagles","Fortuna Sittard","RKC Waalwijk",
    "SC Cambuur","De Graafschap","Excelsior"
  ]);
  const countries=Object.freeze(["België","Duitsland","Denemarken","Zweden","Engeland","Marokko","Brazilië","Noorwegen","Curaçao","Finland","Servië"]);
  const easyNames = new Set(easyClubs);
  const mediumNames = new Set(mediumClubs);
  const easyMinimum = 10, mediumMinimum = 5;
  const topClubs = new Set(["Ajax","PSV","Feyenoord"]);
  // A familiarity signal, not an eligibility rule: well-known Eredivisie
  // names and the existing curated legends help rank otherwise valid boards.
  const familiarNames = new Set([
    "Aad Mansveld", "Aaron Meijers", "Adam Maher", "Adil Ramzi", "Adri van Tiggelen", "Agil Etemadi",
    "Ahmed El Messaoudi", "Alberth Elis", "Alex Pastoor", "Alfons Groenendijk", "Ali Boussaboun", "Alireza Jahanbakhsh",
    "André Ooijer", "Arjen Robben", "Arnold Bruggink", "Arnold Mühren", "Arnold Scholten", "Aron Winter",
    "Arouna Koné", "Bart Latuheru", "Bas Dost", "Ben Rienstra", "Berry van Aerle", "Bert Konterman",
    "Bert van Marwijk", "Björn van der Doelen", "Boudewijn Zenden", "Branco van den Boomen", "Bryan Linssen", "Calvin Stengs",
    "Carel Eiting", "Cas Peters", "Christian Eriksen", "Cody Gakpo", "Coen Dillen", "Cosmin Contra",
    "Cristian Chivu", "Daley Blind", "Danilho Doekhi", "Danilo", "Danny Blind", "Danny Buijs",
    "Daryl van Mieghem", "Davy Klaassen", "Davy Pröpper", "Dejan Govedarica", "Dennis Bergkamp", "Dennis Rommedahl",
    "Dennis Schulp", "Denzel Dumfries", "Derk Boerrigter", "Dick Advocaat", "Dirk Kuijt", "Dirk Kuyt",
    "Dmitri Bulykin", "Dorus de Vries", "Dries Mertens", "Dwight Lodeweges", "Ed de Goey", "Edgar Davids",
    "Edwin Godee", "Edwin Goedee", "Edwin Zoetebier", "Edwin van der Sar", "Eljero Elia", "Erik Falkenburg",
    "Erik ten Hag", "Ernie Brandts", "Erwin Koeman", "Erwin van de Looi", "Evander Sno", "Fabian de Keijzer",
    "Ferry de Haan", "Ferry van der Vinne", "Filip Djuricic", "Filip Đuričić", "Finidi George", "Foeke Booy",
    "Frank Rijkaard", "Frank de Boer", "Frans Thijssen", "Fred Grim", "Frenkie de Jong", "Fábio Silva",
    "Gabriel Gudmundsson", "Gaston Taument", "Gerald Sibon", "Gerald Vanenburg", "Gerard van der Lem", "Gertjan Verbeek",
    "Gheorghe Popescu", "Giovanni van Bronckhorst", "Glenn Helder", "Glenn Loovens", "Glynor Plet", "Graziano Pellè",
    "Gábor Babos", "Hakim Ziyech", "Hans Werdekker", "Hans van Breukelen", "Hans van de Haar", "Hedwiges Maduro",
    "Heini Otto", "Henk Fraser", "Henk Timmer", "Henk Veerman", "Henk Vos", "Henk ten Cate",
    "Henk van Stee", "Henny Meijer", "Hidde ter Avest", "Huub Stevens", "Ibrahim Afellay", "Ibrahim Sangaré",
    "Ismaïl Aissati", "Jaap Stam", "Jari Litmanen", "Jari Schuurman", "Jari Vlak", "Jason van Duiven",
    "Jean-Paul van Gastel", "Jeffrey Talan", "Jeremain Lens", "Jerrel Hasselbaink", "Jerson Cabral", "Jesper Grønkjær",
    "Jetro Willems", "Jimmy Floyd Hasselbaink", "Joey Veerman", "Johan Cruijff", "Johan Cruyff", "Johan Neeskens",
    "Johan Voskamp", "John Bosman", "John Heitinga", "John Metgod", "John Veldman", "John de Wolf",
    "John van 't Schip", "John van Loen", "John van den Brom", "Johnny Bosman", "Joonas Kolkka", "Jordy Clasie",
    "Jordy de Wijs", "Jorrel Hato", "Joël Drommel", "Joël Veltman", "Jurgen Ekkelenkamp", "Justin Bijlow",
    "Jørgen Strand Larsen", "Jürgen Locadia", "Kasper Dolberg", "Kees Kist", "Kees Krijgh", "Kees Kwakman",
    "Kees Luijckx", "Kenneth Perez", "Kenneth Taylor", "Kenneth Vermeer", "Kenny Tete", "Kevin Diks",
    "Kevin Hofland", "Kevin Strootman", "Kew Jaliens", "Klaas-Jan Huntelaar", "Koen Casteels", "Kostas Lamprou",
    "Lambertus van Marwijk", "Lasse Schöne", "Leandro Bacuna", "Leroy Fer", "Lex Immers", "Lex Schoenmaker",
    "Luc Castaignos", "Luuk de Jong", "Maarten Martens", "Maarten Stekelenburg", "Marc Overmars", "Marcel Brands",
    "Marcel Keizer", "Marcel Meeuwis", "Marcel Peeper", "Marciano Vink", "Marco van Basten", "Marco van Ginkel",
    "Mariano Bombarda", "Marinus Dijkhuizen", "Mario Been", "Mario Engels", "Mario Götze", "Mark Flekken",
    "Mark Luijpers", "Mark van Bommel", "Marko Vejinović", "Martijn Meerdink", "Martijn Reuser", "Martin Laamers",
    "Martin van Geel", "Mats Wieffer", "Mawouna Amevor", "Mees Hoedemakers", "Memphis Depay", "Michael Mols",
    "Michael Reiziger", "Michael de Leeuw", "Michel Vlap", "Michel Vorm", "Michiel Kramer", "Mika Godts",
    "Mike Snoei", "Mitchell Dijks", "Mitchell te Vrede", "Mohamed Ihattaren", "Mounir El Hamdaoui", "Nick Viergever",
    "Nick van der Velden", "Niklas Moisander", "Nikos Machlas", "Nordin Amrabat", "Nordin Wooter", "Nwankwo Kanu",
    "Ola John", "Oleg Iachtchouk", "Oscar Moens", "Oussama Assaidi", "Patrick Kluivert", "Patrick Paauwe",
    "Patrick Pothuizen", "Patrick Zwaanswijk", "Paul Bosvelt", "Pelle Clement", "Peter Bosz", "Peter Hoekstra",
    "Peter Houtman", "Peter van Vossen", "Pierre van Hooijdonk", "Pieter Huistra", "Quincy Promes", "Radoslav Samardžić",
    "Rafael van der Vaart", "Ragnar Oratmangoen", "Raimond van der Gouw", "Reinier Robbemond", "René van de Kerkhof", "Rick Hoogendorp",
    "Ricky van Wolfswinkel", "Riechedly Bazoer", "Rob Alflen", "Rob Maas", "Rob Witschge", "Robbert Schilder",
    "Robert Braber", "Robert Molenaar", "Robin Pröpper", "Robin van Persie", "Roger Reijners", "Rogier Molhoek",
    "Romário de Souza Faria", "Ron Vlaar", "Ronald Koeman", "Ronald Waterreus", "Ronald de Boer", "Roy Beerens",
    "Roy Makaay", "Ruud Brood", "Ruud Geels", "Ruud Gullit", "Ruud Heus", "Ruud Krol",
    "Ruud Vormer", "Ruud van Nistelrooy", "Ryan Babel", "Rydell Poepon", "Sam Lammers", "Sami Hyypiä",
    "Samir Lagsir", "Sander Boschker", "Sander van Gessel", "Sebastian Szymański", "Siem de Jong", "Simon Cziommer",
    "Sjaak Swart", "Sjaak Troost", "Sjoerd Ars", "Sonny Silooy", "Stanley Brard", "Stanley Menzo",
    "Stef Nijland", "Stefan de Vrij", "Steven Berghuis", "Steven Bergwijn", "Steven Pienaar", "Stijn Schaars",
    "Stijn Wuytens", "Szabolcs Sáfár", "Sébastien Haller", "Tarik Oulida", "Ted van de Pavert", "Theo Janssen",
    "Theo Lucius", "Thom Haye", "Tijani Babangida", "Tijjani Reijnders", "Tim Knipping", "Tim de Cler",
    "Timo Letschert", "Toine van Mierlo", "Tom Beugelsdijk", "Tom van Weert", "Tommie van der Leegte", "Ton Lokhoff",
    "Ugur Yildirim", "Ulrich van Gobbel", "Vaclav Černý", "Vincent Janssen", "Virgil van Dijk", "Vurnon Anita",
    "Wesley Sneijder", "Wesley Verhoek", "Wim Jonk", "Wim Kieft", "Wim Rijsbergen", "Wim Suurbier",
    "Winston Bogarde", "Wout Brama", "Wout Weghorst", "Yassin Ayoub", "Yassine Abdellaoui", "Younes Namli",
    "Youri Mulder", "Zakaria Labyad", "Zlatan Ibrahimović"
  ].map(FootballMindData.norm));

  let lastDatabase = null, graph = [], recent = [], recentEasy = [], recentMedium = [];

  function sharedCount(a, b, recognisable) {
    let count = 0, known = 0, i = 0, j = 0;
    while (i < a.length && j < b.length) {
      if (a[i] === b[j]) { count++; if (recognisable.has(a[i])) known++; i++; j++; }
      else if (a[i] < b[j]) i++;
      else j++;
    }
    return {count,known};
  }

  function isFamiliar(player) {
    return Boolean(player.legend || [player.name, ...(player.aliases || [])].some(name => familiarNames.has(FootballMindData.norm(name))));
  }

  function buildGraph(database) {
    if (lastDatabase === database) return graph;
    const seen = new Set();
    const pool = clubs.map(name => ({
      name, key: FootballMindData.clueKey(name, database.clueAliases)
    })).filter(({key}) => {
      if (!database.clubPlayers[key]?.length || seen.has(key)) return false;
      seen.add(key);
      return true;
    }).map(entry => ({ ...entry, matches: new Map(), known: new Map() }));
    const recognisable=new Set(), checked=new Set();
    for (const club of pool) for (const i of database.clubPlayers[club.key]) {
      if (checked.has(i)) continue;
      checked.add(i);
      const p=database.players[i];
      if (isFamiliar(p)) recognisable.add(i);
    }
    for (let i=0; i<pool.length; i++) for (let j=i+1; j<pool.length; j++) {
      const a=pool[i], b=pool[j];
      const {count,known} = sharedCount(database.clubPlayers[a.key], database.clubPlayers[b.key], recognisable);
      if (count) { a.matches.set(b.key,count); b.matches.set(a.key,count); }
      if (known) { a.known.set(b.key,known); b.known.set(a.key,known); }
    }
    lastDatabase=database; graph=pool; recent=[]; recentEasy=[]; recentMedium=[];
    return graph;
  }

  function pickEasy(pool, used, random) {
    const eligible=(a,b)=>(a.matches.get(b.key)||0)>=easyMinimum && (a.known.get(b.key)||0)>=3;
    const elite=pool.filter(c=>topClubs.has(c.name));
    const anchors=elite.flatMap(a=>elite.filter(b=>eligible(a,b)).map(b=>[a,b]));
    let best=null, bestValue=-Infinity;
    const recency=c=>used.get(c.key)||0;
    for(let trial=0;trial<36;trial++){
      if(!anchors.length)break;
      const [rowTop,colTop]=anchors[trial%anchors.length];
      const third=elite.find(c=>c!==rowTop&&c!==colTop);
      const thirdOnRow=trial%2===0;
      const byWeight=(items,rank)=>items.map(c=>({c,w:rank(c)+random()*1.7}))
        .sort((a,b)=>a.w-b.w).map(x=>x.c);
      const known=(r,c)=>(r.known.get(c.key)||0)>0;
      const support=pool.filter(c=>eligible(rowTop,c)&&(!thirdOnRow||eligible(third,c)));
      const rowOptions=byWeight(pool.filter(r=>r!==rowTop&&r!==third&&eligible(r,colTop)&&(thirdOnRow||eligible(r,third))),
        r=>recency(r)*0.45-Number(known(r,colTop))*0.6);
      function takeRows(rows, columns, start, budget){
        if(rows.length===5)return {rows,columns};
        if(--budget.left<0)return null;
        for(let i=start;i<=rowOptions.length-(5-rows.length);i++){
          const r=rowOptions[i], next=columns.filter(c=>eligible(r,c));
          if(next.length<5)continue;
          const set=takeRows([...rows,r],next,i+1,budget);
          if(set)return set;
          if(budget.left<=0)break;
        }
        return null;
      }
      const result=takeRows(thirdOnRow?[rowTop,third]:[rowTop],support,0,{left:1000});
      if(!result)continue;
      const cols=byWeight(result.columns.filter(c=>c!==colTop&&c!==third),
        c=>recency(c)*0.45-result.rows.filter(r=>known(r,c)).length*0.8);
      const columns=thirdOnRow?[colTop,...cols.slice(0,4)]:[colTop,third,...cols.slice(0,3)];
      if(columns.length!==5||!columns.every(c=>result.rows.every(r=>eligible(r,c))))continue;
      const total=result.rows.reduce((n,r)=>n+columns.filter(c=>known(r,c)).length,0);
      const variety=[...result.rows,...columns].reduce((n,c)=>n+recency(c),0);
      const value=total*1.35-variety*0.58+random()*1.8;
      if(value>bestValue){
        best={rows:result.rows,columns};bestValue=value;
      }
    }
    return best;
  }

  function generate(database, level="medium", random=Math.random) {
    const fullPool=buildGraph(database), easy=level==="easy";
    const pool=easy ? fullPool.filter(c=>easyNames.has(c.name)) : level==="medium" ? fullPool.filter(c=>mediumNames.has(c.name)) : fullPool;
    const history=easy ? recentEasy : level==="medium" ? recentMedium : recent;
    const minimum=easy ? easyMinimum : level==="medium" ? mediumMinimum : 1;
    const used=new Map();
    for(const keys of history) for(const key of keys) used.set(key,(used.get(key)||0)+1);
    if(easy) {
      const result=pickEasy(pool,used,random);
      if(!result) throw new Error("Geen Nederlands bord met voldoende bekende clubs gevonden. Probeer opnieuw.");
      history.push([...result.rows,...result.columns].map(c=>c.key));
      if(history.length>10) history.shift();
      return { rows:result.rows.map(c=>c.name), columns:result.columns.map(c=>c.name) };
    }
    // Favour clubs not used recently, with independent tie-breaking each round.
    const candidates=pool.map(c=>({club:c,weight:(used.get(c.key)||0)+random()}))
      .sort((a,b)=>a.weight-b.weight).map(x=>x.club);
    const specialClue=(name, index)=>{
      const key=FootballMindData.clueKey(name, database.clueAliases);
      const ids=new Set(index[key]||[]);
      const entry={name,key,matches:new Map(),special:true};
      for(const c of candidates) entry.matches.set(c.key,database.clubPlayers[c.key].filter(i=>ids.has(i)).length);
      return entry;
    };
    const award=specialClue("Topscorer Eredivisie",database.cluePlayers);
    const countryOptions=countries.map(n=>specialClue(n,database.countryPlayers))
      .filter(c=>[...c.matches.values()].filter(count=>count>=3).length>=5)
      .map(c=>({c,weight:(used.get(c.key)||0)+random()}))
      .sort((a,b)=>a.weight-b.weight).map(x=>x.c);
    const roll=level==="medium"?random():1;
    const specialAnchors=roll<0.25?[award]:roll<0.75?countryOptions:[];
    const eligible=(a,b)=>(a.matches.get(b.key)||0)>=(a.special ? 3 : minimum);
    function select(rows,support,choices,budget) {
      if(rows.length===5) return {rows,support};
      if(support.length<5 || choices.length<5-rows.length || --budget.left<0) return null;
      for(let i=0; i<=choices.length-(5-rows.length); i++) {
        const row=choices[i], next=support.filter(col=>eligible(row,col));
        if(next.length<5) continue;
        const got=select([...rows,row],next,choices.slice(i+1),budget);
        if(got) return got;
        if(budget.left<=0) break;
      }
      return null;
    }
    for(const anchor of [...specialAnchors,...candidates.filter(c=>level!=="hard"||!mediumNames.has(c.name))]) {
      const support=candidates.filter(col=>eligible(anchor,col));
      const choices=candidates.filter(r=>r!==anchor && support.filter(c=>eligible(r,c)).length>=5);
      const found=select([anchor],support,choices,{left:220});
      if(!found) continue;
      const priority=col=>(used.get(col.key)||0) + (level==="hard" ?
        0.6*Math.min(1,found.rows.reduce((sum,row)=>sum+row.matches.get(col.key),0)/90) : 0);
      const columns=found.support.map((c,i)=>({c,i,weight:priority(c)}))
        .sort((a,b)=>a.weight-b.weight||a.i-b.i).slice(0,5).map(x=>x.c);
      // A repeated axis swap still counts as use of the same clubs.
      history.push([...found.rows,...columns].map(c=>c.key));
      if(history.length>10) history.shift();
      return { rows:found.rows.map(c=>c.name), columns:columns.map(c=>c.name) };
    }
    throw new Error("Geen volledig oplosbaar Nederlands bord gevonden. Probeer opnieuw.");
  }

  return { clubs, easyClubs, mediumClubs, countries, easyMinimum, mediumMinimum, generate, isFamiliar };
})();
