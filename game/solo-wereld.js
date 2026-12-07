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

  let lastDatabase = null, cache = new Map(), recent = [];
  function sharedCount(a, b) {
    let count = 0, i = 0, j = 0;
    while (i < a.length && j < b.length) {
      if (a[i] === b[j]) { if (++count === 2) return count; i++; j++; }
      else if (a[i] < b[j]) i++;
      else j++;
    }
    return count;
  }

  function build(database, rows) {
    if (lastDatabase !== database) { lastDatabase=database; cache=new Map(); recent=[]; }
    const key=rows.join("|");
    if (cache.has(key)) return cache.get(key);
    const aliases=database.clueAliases;
    const pool=clubs.map(name=>({name,key:FootballMindData.clueKey(name,aliases)}));
    const graph=[];
    const seen=new Set();
    for(const entry of pool) {
      const players=database.cluePlayers[entry.key] || [];
      if(!database.clubPlayers[entry.key]?.length || seen.has(entry.key)) continue;
      seen.add(entry.key);
      const support = rows.map(name=>{
        const opposite = database.cluePlayers[FootballMindData.clueKey(name,aliases)] || [];
        return {name,count:sharedCount(players,opposite)};
      }).filter(r=>r.count);
      graph.push({...entry,support});
    }
    cache.set(key,graph);
    return graph;
  }

  function generate(database, rows, minimum, random=Math.random) {
    const pool=build(database,rows);
    const seen=new Map();
    for (const names of recent) for(const name of names) seen.set(name,(seen.get(name)||0)+1);
    const choices=pool.map(c=>({name:c.name,
      rows:c.support.filter(r=>r.count>=minimum).map(r=>r.name),
      weight:(seen.get(c.name)||0)+random()
    })).filter(c=>c.rows.length>=5).sort((a,b)=>a.weight-b.weight)
      .map(c=>({...c, rowSet:new Set(c.rows)}));

    // Grow columns around a less recently used club; prune whenever fewer
    // than five country/award rows can still satisfy all selected clubs.
    function pick(columns,support,next,budget) {
      if(columns.length===5) return {columns,support};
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
  return { clubs, crests, generate };
})();
