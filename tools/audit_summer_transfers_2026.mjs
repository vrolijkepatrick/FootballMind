import fs from "node:fs";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { createHarness } from "./answer_route_harness.mjs";

const require = createRequire(import.meta.url);
const engine = require("../game/database.js");
function read(path) { return JSON.parse(fs.readFileSync(new URL("../data/" + path, import.meta.url), "utf8")); }
const db = engine.build(...["database", "legends", "career_corrections", "club_competitions"].map(s => read("FootballMind_" + s + ".json")));
const audit = read("summer-2026-27/audit.json");
const summary = read("summer-2026-27/summary.json");
const applied = audit.filter(x => ["toevoegen", "nieuw-profiel"].includes(x.status));
const allNew = new Set(applied.filter(x => x.status === "nieuw-profiel").map(x => x.id));
assert.equal(applied.length, summary.new_playable_club_links);
assert.equal(allNew.size, summary.new_profiles);
assert.equal(audit.length, summary.incoming_rows);
assert.equal(new Set(audit.map(x => x.fotmob_id + "|" + x.club)).size, audit.length);
const byId = new Map(db.players.map((p, i) => [p.id, [p, i]]));
for (const row of applied) {
  const match = byId.get(row.id);
  assert(match, row.name);
  const [player, index] = match;
  const clue = engine.clueKey(row.club, db.clueAliases);
  assert(row.appearance_evidence.matches > 0 && /^https:\/\//.test(row.appearance_evidence.source), row.name);
  assert(engine.playerMatchesClue(player, row.club, db.clueAliases), row.name + " × " + row.club);
  assert(player.firstTeamClubs.some(c => engine.clueKey(c, db.clueAliases) === clue), row.name);
  assert(db.cluePlayers[clue]?.includes(index), row.name);
}
const harness = createHarness(db);
const pairs = [
  ["TM357565", "Rodri", "Barcelona", "Manchester City"],
  ["TM520624", "Bruno Guimarães", "Arsenal", "Brazilië"],
  ["TM559328", "Emanuel Emegha", "Chelsea", "Sparta Rotterdam"],
  ["TM936874", "Tyrique George", "Everton", "Chelsea"],
  ["TM700106", "Brajan Gruda", "RB Leipzig", "Brighton & Hove Albion"],
  ["TM153084", "Leon Goretzka", "Aston Villa", "Bayern München"],
  ["TM480267", "Ronald Araujo", "Liverpool", "Barcelona"],
  ["FM-FOTMOB-1903980", "Bruninho", "Shakhtar Donetsk", "Athletico Paranaense"]
];
for (const [id, query, a, b] of pairs) {
  const name = byId.get(id)[0].name;
  for (const [row, column] of [[a, b], [b, a]]) {
    const result = await harness.run({ name, query, row, column });
    assert.equal(result.selectedPlayerId, id, JSON.stringify(result));
    assert.equal(result.result, "GOED", JSON.stringify(result));
    assert(result.boardShowsCorrect, JSON.stringify(result));
  }
}
assert.equal(engine.audit(db).failed, 0);
console.log(applied.length + " nieuwe bestemmingen geïndexeerd; " + pairs.length * 2 + " volledige antwoordroutes geslaagd.");
