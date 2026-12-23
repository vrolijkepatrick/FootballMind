/* English clubs only. League membership alone would also include Welsh teams. */
const FootballMindSoloEngland = (() => {
  const easy = [
    "Manchester United", "Manchester City", "Liverpool", "Arsenal", "Chelsea",
    "Tottenham Hotspur", "Newcastle United", "Aston Villa", "Everton",
    "West Ham United", "Southampton", "Crystal Palace", "Fulham", "Sunderland"
  ];
  const medium = [...easy, "Brighton & Hove Albion", "Middlesbrough", "Portsmouth",
    "Stoke City", "Watford", "Burnley", "Bournemouth", "Brentford"];
  const hard = [...medium, "Leeds United", "Nottingham Forest", "Leicester City",
    "Ipswich Town", "Sheffield United", "Reading", "Hull City"];
  const levels = {
    easy: { clubs: easy, minimum: 10 },
    medium: { clubs: medium, minimum: 5 },
    hard: { clubs: hard, minimum: 1 }
  };

  // Supplement the existing FotMob table without changing international selection.
  const extraLogos = {
    "Fulham": 9879, "Sunderland": 8472, "Middlesbrough": 8549, "Portsmouth": 8462,
    "Stoke City": 10194, "Watford": 9817, "Burnley": 8191, "Bournemouth": 8678,
    "Brentford": 9937, "Nottingham Forest": 10203, "Leicester City": 8197,
    "Ipswich Town": 9902, "Sheffield United": 8657, "Reading": 9798, "Hull City": 8667
  };
  for (const [club, id] of Object.entries(extraLogos)) {
    FOOTBALLMIND_CLUB_LOGOS[normalise(club)] ??= [club, id];
  }

  const cache = new WeakMap();
  function index(db) {
    if (cache.has(db)) return cache.get(db);
    const matches = new Map(), players = new Map(), seen = new Set();
    for (const name of hard) {
      const key = FootballMindData.clueKey(name, db.clueAliases);
      if (seen.has(key) || !db.clubPlayers[key]?.length) continue;
      seen.add(key);
      const ids = new Set(db.clubPlayers[key].map(i => db.players[i].id));
      const pairs = new Map();
      for (const [other, previous] of players) {
        const shared = [...ids].filter(id => previous.has(id));
        pairs.set(other, shared);
        matches.get(other).set(name, shared);
      }
      players.set(name, ids);
      matches.set(name, pairs);
    }
    const result = { matches, history: { easy: [], medium: [], hard: [] } };
    cache.set(db, result);
    return result;
  }

  // Augment the cell-to-player matching, moving earlier choices when necessary.
  function solvable(cells) {
    const owner = new Map();
    function assign(cell, visited) {
      for (const id of cell) {
        if (visited.has(id)) continue;
        visited.add(id);
        if (!owner.has(id) || assign(owner.get(id), visited)) {
          owner.set(id, cell);
          return true;
        }
      }
      return false;
    }
    return cells.sort((a,b) => a.length - b.length).every(cell => assign(cell, new Set()));
  }

  function generate(db, level = "medium", random = Math.random) {
    const { clubs, minimum } = levels[level];
    const { matches, history } = index(db);
    const recent = history[level];
    const pool = clubs.filter(name => matches.has(name))
      .map(name => ({ name, weight: recent.slice(-10).filter(board => board.includes(name)).length + random() }))
      .sort((a,b) => a.weight - b.weight).map(entry => entry.name);
    const eligible = (a,b) => (matches.get(a).get(b)?.length || 0) >= minimum;

    // Keep only columns shared by every row. Try alternate columns if the
    // individual intersections are nonempty but cannot supply 25 distinct IDs.
    let budget, fallback;
    function selectColumns(rows, choices, columns = [], start = 0) {
      if (--budget < 0) return null;
      if (columns.length === 5) {
        const labels = [...rows, ...columns];
        const repeated = recent.some(board => labels.every(name => board.includes(name)));
        if (repeated && fallback) return null;
        const cells = rows.flatMap(r => columns.map(c => matches.get(r).get(c)));
        if (!solvable(cells)) return null;
        if (!repeated) return { rows, columns };
        fallback = { rows, columns };
        return null;
      }
      for (let i = start; i <= choices.length - (5 - columns.length) && budget > 0; i++) {
        const board = selectColumns(rows, choices, [...columns, choices[i]], i + 1);
        if (board) return board;
      }
      return null;
    }
    function selectRows(rows, support, start = 0) {
      if (--budget < 0) return null;
      if (rows.length === 5) return selectColumns(rows, support);
      for (let i = start; i <= pool.length - (5 - rows.length) && budget > 0; i++) {
        const row = pool[i];
        if (row === rows[0]) continue;
        const next = support.filter(c => eligible(row, c));
        if (next.length < 5) continue;
        const board = selectRows([...rows, row], next, i + 1);
        if (board) return board;
      }
      return null;
    }
    const previous = level === "hard" ? medium : level === "medium" ? easy : [];
    for (const anchor of pool.filter(name => !previous.includes(name))) {
      const support = pool.filter(c => eligible(anchor, c));
      if (support.length < 5) continue;
      budget = 12000;
      const board = selectRows([anchor], support) || fallback;
      if (!board) continue;
      recent.push([...board.rows, ...board.columns]);
      if (recent.length > 25) recent.shift();
      return board;
    }
    throw new Error("Geen Engels bord met 25 unieke spelers gevonden.");
  }
  return { generate, levels, solvable };
})();
