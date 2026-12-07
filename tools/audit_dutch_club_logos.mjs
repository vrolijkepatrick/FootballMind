import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const read = file => fs.readFileSync(new URL("../game/" + file, import.meta.url), "utf8");
const ctx = vm.createContext({ FootballMindData: require("../game/database.js") });
const script = read("script.js");
const scriptFiles = [...read("index.html").matchAll(/<script src="([^"?]+)/g)].map(([, file]) => file);
assert(scriptFiles.indexOf("club-logos-nl.js") > scriptFiles.indexOf("script.js"));
vm.runInContext(script.slice(0, script.indexOf('getElement("newGame").addEventListener')), ctx);
const visual = name => vm.runInContext(`fmClueVisual(${JSON.stringify(name)})`, ctx);
const original = Object.fromEntries(["Ajax","PSV","Feyenoord","AZ","FC Twente","Arsenal","Nederland","Eredivisie"].map(name => [name, JSON.stringify(visual(name))]));
vm.runInContext(read("club-logos-nl.js"), ctx);
for (const [name,val] of Object.entries(original)) assert.equal(JSON.stringify(visual(name)),val,name);

const clubs = [
  "ADO Den Haag","AZ","Ajax","Almere City FC","De Graafschap","Excelsior","FC Den Bosch",
  "FC Dordrecht","FC Eindhoven","FC Emmen","FC Groningen","FC Twente","FC Utrecht","FC Volendam",
  "FC Wageningen","Feyenoord","Fortuna Sittard","Go Ahead Eagles","HFC Haarlem","Helmond Sport",
  "Heracles Almelo","Jong Ajax","Jong AZ","Jong FC Utrecht","Jong PSV","MVV Maastricht","NAC Breda",
  "NEC","PEC Zwolle","PSV","RBC Roosendaal","RKC Waalwijk","Roda JC","SC Cambuur","SC Heerenveen",
  "SC Veendam","SVV","SVV/Dordrecht '90","Sparta Rotterdam","TOP Oss","Telstar","VVV-Venlo",
  "Vitesse","Willem II"
];
for (const name of clubs) {
  const {logo,type} = visual(name);
  assert.match(logo, /^(https:\/\/|images\/clubs\/)/, name);
  if (logo.startsWith("images/")) assert(read(logo).length > 100, name);
  assert.equal(type,"club");
  const actual = vm.runInContext(`fmClueMarkup(${JSON.stringify(name)})`,ctx);
  assert(actual.includes(`src="${logo}"`) && actual.includes('class="fm-clue-logo"'), name);
}
for (const [alias, canonical] of [["Volendam","FC Volendam"],["FC Den Haag","ADO Den Haag"],["NEC Nijmegen","NEC"],["SVV/Dordrecht’90","SVV/Dordrecht '90"],["BV Veendam","SC Veendam"],["RKC","RKC Waalwijk"]]) {
  assert.equal(visual(alias).logo, visual(canonical).logo, alias);
}
assert.notEqual(visual("SVV/Dordrecht '90").logo,visual("FC Dordrecht").logo);
assert.notEqual(visual("SVV/Dordrecht '90").logo,visual("SVV").logo);
assert.equal(visual("Onbekende club").icon,"⚽");
console.log(`${clubs.length} clublogo’s via de normale bordweergave, inclusief historische clubs en naamvarianten.`);
