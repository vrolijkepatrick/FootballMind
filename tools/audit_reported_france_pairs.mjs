import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
import { createHarness } from "./answer_route_harness.mjs";

const require = createRequire(import.meta.url);
const engine = require("../game/database.js");
const read = name => JSON.parse(fs.readFileSync(new URL("../data/FootballMind_" + name + ".json", import.meta.url), "utf8"));
const db = engine.build(...["database", "legends", "career_corrections", "club_competitions"].map(read));
const harness = createHarness(db);
const cases = [
  ["TM708265", "Bradley Barcola", "Barcola", "Liverpool", "Arsenal"],
  ["TM3166", "Emmanuel Petit", "Petit", "Arsenal", "Liverpool"],
];
for (const [id, name, surname, club, wrongClub] of cases) {
  const profiles = db.players.filter(p => p.name === name);
  assert.equal(profiles.length, 1, name);
  assert.equal(profiles[0].id, id, name);
  assert(profiles[0].firstTeamClubs.includes(club), name);
  for (const [row, column] of [[club, "Frankrijk"], ["Frankrijk", club]]) {
    for (const query of [name, surname]) {
      const result = await harness.run({ name, query, row, column });
      assert.equal(result.selectedPlayerId, id, JSON.stringify(result));
      assert.equal(result.result, "GOED", JSON.stringify(result));
      assert.equal(result.boardShowsCorrect, true, JSON.stringify(result));
    }
  }
  const rejected = await harness.run({ name, query: name, row: wrongClub, column: "Frankrijk" });
  assert.equal(rejected.selectedPlayerId, id, JSON.stringify(rejected));
  assert.equal(rejected.result, "FOUT", JSON.stringify(rejected));
}
assert.equal(engine.audit(db).failed, 0);
console.log("8 geldige zoek- en antwoordroutes geslaagd; 2 verkeerde clubs terecht afgewezen.");
