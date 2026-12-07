import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
import { createHarness } from "./answer_route_harness.mjs";

const require = createRequire(import.meta.url);
const engine = require("../game/database.js");
const files = [
  "FootballMind_database.json", "FootballMind_legends.json",
  "FootballMind_career_corrections.json", "FootballMind_club_competitions.json"
];
const read = (file) => JSON.parse(fs.readFileSync(new URL("../data/" + file, import.meta.url), "utf8"));
const database = engine.build(...files.map(read));
assert.equal(engine.audit(database).failed, 0);
const { run } = createHarness(database);
const cases = [
  { query: "Dejan Govedarica", name: "Dejan Govedarica", row: "FC Volendam", column: "RKC Waalwijk" },
  { query: "Peter Barendse", name: "Peter Barendse", row: "FC Den Bosch", column: "Feyenoord" },
  { query: "Peter Barendse", name: "Peter Barendse", row: "FC Den Bosch", column: "Ajax", reject: true },
];
for (const spec of cases) {
  const result = await run(spec);
  assert(result.selectedPlayerId, `Player search did not return ${spec.name}`);
  assert.equal(result.result, spec.reject ? "FOUT" : "GOED", JSON.stringify(result));
  if (!spec.reject) assert(result.boardShowsCorrect && result.sameCanonicalObject);
  console.log(`${result.result}: ${spec.name} • ${spec.row} × ${spec.column}`);
}
const added = read("FootballMind_career_corrections.json").players.filter(p => p.id?.startsWith("FM-PANINI-"));
assert(added.length > 1000, "Historical roster additions are missing");
for (const p of added) {
  assert(Object.hasOwn(database.playerLookup, p.id), `Missing new player: ${p.name}`);
}
console.log(`${added.length} new historical player IDs resolve in the game database`);
