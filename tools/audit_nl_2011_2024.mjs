import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const engine = require("../game/database.js");
const read = f => fs.readFileSync(new URL("../data/" + f, import.meta.url), "utf8");
const db = engine.build(...["FootballMind_database","FootballMind_legends","FootballMind_career_corrections","FootballMind_club_competitions"]
  .map(f => JSON.parse(read(f + ".json"))));
const summary = JSON.parse(read("nl-2011-2024/summary.json"));
const csv = line => [...line.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)]
  .map(m => m[1]?.replaceAll('""', '"') ?? m[2]);
const rows = path => read("nl-2011-2024/" + path + ".csv").trimEnd().split("\n").slice(1).map(csv);
const coverage = rows("coverage");
const proof = rows("verified");
assert.equal(proof.length, summary.club_links);
assert.equal(rows("needs-review").length, summary.held_for_review);
assert.equal(coverage.length, 489);
assert.equal(summary.club_seasons_available, 489);
const records = new Map(coverage.map(r => [r.slice(0, 3).join("|"), r]));
const clubs = new Map();
for (const [season, division, , appearances, games, roster, status, url, reserve] of coverage) {
  const key = season + "|" + division;
  clubs.set(key, (clubs.get(key) || 0) + 1);
  assert(["NETERE", "NETEER"].includes(division));
  assert(Number(appearances) > 0 && Number(games) > 0 && roster === "1");
  assert.equal(status, "wedstrijdgegevens beschikbaar");
  assert.match(url, /^https:\/\/www\.statscrew\.com\/worldfootball\/stats\/t-/);
  if (reserve === "1") assert.equal(division, "NETEER");
}
assert.equal(clubs.size, 26);
for (let year = 2011; year <= 2023; year++) {
  const season = year + "/" + String(year + 1).slice(-2);
  assert.equal(clubs.get(season + "|NETERE"), 18);
  assert.equal(clubs.get(season + "|NETEER"), year < 2013 ? 18 : year === 2015 ? 19 : 20);
}
const seen = new Set();
for (const [id, name, club, season, division, games, , url] of proof) {
  const record = records.get([season, division, club].join("|"));
  assert(record && record[7] === url && record[8] === "0", "Geen bewijs uit een eerste elftal: " + name);
  assert(Number(games) > 0, name);
  const key = engine.clueKey(club, db.clueAliases);
  const index = db.playerLookup[id], player = db.players[index];
  assert(player, `Profiel ontbreekt: ${id} ${name}`);
  assert(db.clubPlayers[key]?.includes(index), `Club ontbreekt: ${name} ${club}`);
  assert(player.firstTeamClubs.some(c => engine.clueKey(c, db.clueAliases) === key), `Eerste-elftalbewijs ontbreekt: ${name} ${club}`);
  const unique = id + "|" + key;
  assert(!seen.has(unique), `Dubbele koppeling: ${unique}`);
  seen.add(unique);
}
const evalAnswer = (playerId, row, column) => engine.evaluateAnswer(db, {playerId, row, column, cellAvailable: true});
assert(evalAnswer("TM6400", "Willem II", "RKC Waalwijk").accepted, "Donny de Groot moet tellen");
assert(evalAnswer("LEGEND-ANDREAS-ISAKSSON", "PSV", "Manchester City").accepted, "Isaksson moet tellen");
assert(!evalAnswer("TM273054", "Ajax", "De Graafschap").accepted, "Jong Ajax mag geen Ajax worden bij Vincent Vermeij");
assert(engine.audit(db).failed === 0);
console.log(`${summary.new_players} new players; ${summary.existing_profiles_updated} reinforced profiles; ${seen.size} senior club links; ${coverage.length} club seasons.`);
