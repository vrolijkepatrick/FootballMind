/* A club-only 5×5 uses the same canonical club index as submitted answers. */
const FootballMindSoloNederland = (() => {
  const clubs = Object.freeze([
    "ADO Den Haag","AZ","Ajax","Almere City FC","De Graafschap","Excelsior","FC Den Bosch",
    "FC Dordrecht","FC Eindhoven","FC Emmen","FC Groningen","FC Twente","FC Utrecht","FC Volendam",
    "FC Wageningen","Feyenoord","Fortuna Sittard","Go Ahead Eagles","HFC Haarlem","Helmond Sport",
    "Heracles Almelo","MVV Maastricht","NAC Breda","NEC","PEC Zwolle","PSV","RBC Roosendaal",
    "RKC Waalwijk","Roda JC","SC Cambuur","SC Heerenveen","SC Veendam","SVV","SVV/Dordrecht '90",
    "Sparta Rotterdam","TOP Oss","Telstar","VVV-Venlo","Vitesse","Willem II"
  ]);
  // Easy leaves out less familiar clubs and sparse combinations. A separate
  // rotation keeps the full Dutch pool unchanged on Medium and Hard.
  const easyClubs = Object.freeze([
    "ADO Den Haag","AZ","Ajax","FC Groningen","FC Twente","FC Utrecht","FC Volendam",
    "Feyenoord","Fortuna Sittard","Go Ahead Eagles","NAC Breda","NEC","PEC Zwolle",
    "PSV","RKC Waalwijk","Roda JC","SC Heerenveen","Sparta Rotterdam","Vitesse"
  ]);
  const easyNames = new Set(easyClubs);
  const easyMinimum = 8;
  let lastDatabase = null, graph = [], recent = [], recentEasy = [];

  function sharedCount(a, b) {
    let count = 0, i = 0, j = 0;
    while (i < a.length && j < b.length) {
      if (a[i] === b[j]) { count++; i++; j++; }
      else if (a[i] < b[j]) i++;
      else j++;
    }
    return count;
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
    }).map(entry => ({ ...entry, matches: new Map() }));
    for (let i=0; i<pool.length; i++) for (let j=i+1; j<pool.length; j++) {
      const a=pool[i], b=pool[j];
      const count = sharedCount(database.clubPlayers[a.key], database.clubPlayers[b.key]);
      if (count) { a.matches.set(b.key,count); b.matches.set(a.key,count); }
    }
    lastDatabase=database; graph=pool; recent=[]; recentEasy=[];
    return graph;
  }

  function generate(database, level="medium", random=Math.random) {
    const fullPool=buildGraph(database), easy=level==="easy";
    const pool=easy ? fullPool.filter(c=>easyNames.has(c.name)) : fullPool;
    const history=easy ? recentEasy : recent;
    const minimum=easy ? easyMinimum : 1;
    const used=new Map();
    for(const keys of history) for(const key of keys) used.set(key,(used.get(key)||0)+1);
    // Favour clubs not used recently, with independent tie-breaking each round.
    const candidates=pool.map(c=>({club:c,weight:(used.get(c.key)||0)+random()}))
      .sort((a,b)=>a.weight-b.weight).map(x=>x.club);
    const eligible=(a,b)=>(a.matches.get(b.key)||0)>=minimum;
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
    for(const anchor of candidates) {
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

  return { clubs, easyClubs, easyMinimum, generate };
})();
