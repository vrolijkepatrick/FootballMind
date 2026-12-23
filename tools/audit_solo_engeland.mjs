import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import { createRequire } from "node:module";
import { createHarness } from "./answer_route_harness.mjs";

const engine = createRequire(import.meta.url)("../game/database.js");
const read = path => fs.readFileSync(new URL("../" + path, import.meta.url), "utf8");
const db = engine.build(...["database", "legends", "career_corrections", "club_competitions"]
  .map(name => JSON.parse(read("data/FootballMind_" + name + ".json"))));
const ctx = createHarness(db).context;
const run = source => vm.runInContext(source, ctx);
for (const file of ["club-logos-nl", "solo-wereld", "solo-engeland", "solo"]) {
  run(read("game/" + file + ".js").replace(/FootballMindSolo\.init\(\);\s*$/, ""));
}
const england = run("FootballMindSoloEngland");
assert(!england.solvable([[1,2], [1,2], [1,2]]));
assert(england.solvable([[1,2], [1,3], [1,3]]));
let seed = 42;
ctx.random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
run("Math.random = random");
const clubs = new Map(), logos = new Set();
for (const name of england.levels.hard.clubs) {
  const key = engine.clueKey(name, db.clueAliases);
  assert(db.clubPlayers[key]?.length, name);
  clubs.set(name, new Set(db.clubPlayers[key]));
  const visual = run("fmClueVisual(" + JSON.stringify(name) + ")");
  assert.equal(visual.name, name);
  assert.match(visual.logo, /^https:\/\/images\.fotmob\.com\/image_resources\/logo\/teamlogo\/\d+\.png$/);
  logos.add(visual.logo);
}
assert.equal(logos.size, clubs.size);

// Independent witness via backtracking on the canonical answer route.
for (const [level, minimum] of Object.entries({easy:10, medium:5, hard:1})) {
  const seen = new Set(), layouts = new Set();
  for (let trial = 0; trial < 100; trial++) {
    const { rows, columns } = run(`FootballMindSolo.generateBoard('${level}', 'eng')`);
    const labels = [...rows, ...columns];
    assert.equal(rows.length, 5);
    assert.equal(columns.length, 5);
    assert.equal(new Set(labels).size, 10);
    for (const name of labels) {
      assert(england.levels[level].clubs.includes(name));
      seen.add(name);
    }
    layouts.add(labels.sort().join("|"));
    const cells = rows.flatMap(row => columns.map(column => {
      const ids = [...clubs.get(row)].filter(i => clubs.get(column).has(i)).map(i => db.players[i].id);
      assert(ids.length >= minimum, row + " / " + column);
      return {row, column, ids};
    })).sort((a,b) => a.ids.length - b.ids.length);
    const used = new Set();
    function solve(i) {
      if (i === 25) return true;
      const {row, column, ids} = cells[i];
      for (const playerId of ids) {
        if (used.has(playerId)) continue;
        assert(engine.evaluateAnswer(db, {row, column, playerId}).accepted);
        used.add(playerId);
        if (solve(i+1)) return true;
        used.delete(playerId);
      }
      return false;
    }
    assert(solve(0));
    assert.equal(used.size, 25);
  }
  console.log(level, seen.size, "clubs,", layouts.size, "different club sets, 100 solved boards");
  assert.equal(seen.size, england.levels[level].clubs.length);
  assert(layouts.size >= 45);
}

const scores = ["world", "eng", "nl"].map(pool => ({
  pool, id:pool, name:"Test", difficulty:"medium", date:"2026-01-01", score:25, elapsedMs:1000
}));
ctx.localStorage = { getItem: () => JSON.stringify(scores) };
for (const {pool} of scores) {
  assert.equal(run(`FootballMindSolo.ranked("medium", "${pool}").map(r => r.id).join(",")`), pool);
}
run('state.mode = "solo"; state.soloPool = "eng"; state.rows = ["Arsenal"]; state.columns = ["Chelsea"]; state.selected = "0-0"');
const id = [...clubs.get("Arsenal")].find(i => clubs.get("Chelsea").has(i));
ctx.player = db.players[id];
run("state.usedPlayerNames = new Set([player.id])");
assert.equal((await run("submitAnswer(player)")).reason, "already_used");
assert.equal(run("Object.keys(state.answers).length"), 0);
for (const pool of ["nl", "world"]) {
  run(`state.soloPool = "${pool}"`);
  assert.equal(run("currentAnswerDatabase()"), db);
  assert(db.rules.allowPlayerReuse);
}
console.log("Separate rankings and England-only reuse rule verified.");
