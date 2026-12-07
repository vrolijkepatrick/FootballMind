/* Dutch club artwork for the existing header renderer. Board selection and rules stay unchanged.
 * Modern league IDs: fotmob.com/leagues/57/table and /leagues/111/table.
 * Historic crests: Wikimedia, Voetbalarchieven, RBC's official site, Seeklogo.
 */
(() => {
  const teamIds = {
  "ADO Den Haag": 10217,
  "Almere City FC": 4116,
  "De Graafschap": 8526,
  "Excelsior": 10218,
  "FC Den Bosch": 9835,
  "FC Dordrecht": 6631,
  "FC Eindhoven": 6416,
  "FC Emmen": 6660,
  "FC Groningen": 8674,
  "FC Utrecht": 9908,
  "FC Volendam": 6601,
  "Fortuna Sittard": 6422,
  "Go Ahead Eagles": 6433,
  "Helmond Sport": 6417,
  "Heracles Almelo": 9791,
  "Jong AZ": 681217,
  "Jong Ajax": 163363,
  "Jong FC Utrecht": 278960,
  "Jong PSV": 455494,
  "MVV Maastricht": 9838,
  "NAC Breda": 9761,
  "NEC": 8464,
  "PEC Zwolle": 6413,
  "RKC Waalwijk": 10219,
  "Roda JC": 9803,
  "SC Cambuur": 7788,
  "SC Heerenveen": 10228,
  "Sparta Rotterdam": 8614,
  "TOP Oss": 7781,
  "Telstar": 6414,
  "VVV-Venlo": 9839,
  "Vitesse": 8277,
  "Willem II": 8525
};
  const historical = {
  "FC Wageningen": "https://www.voetbalarchieven.nl/wp-content/uploads/2014/01/Wageningen-Logo.gif",
  "HFC Haarlem": "https://upload.wikimedia.org/wikipedia/commons/5/55/HFC_Haarlem_%28logo%29.svg",
  "RBC Roosendaal": "images/clubs/rbc-roosendaal.png",
  "SC Veendam": "https://upload.wikimedia.org/wikipedia/en/d/d3/Logo_SC_Veendam.png",
  "SVV": "https://images.seeklogo.com/logo-png/13/1/svv-schiedam-logo-png_seeklogo-134485.png",
  "SVV/Dordrecht '90": "https://www.voetbalarchieven.nl/wp-content/uploads/2014/01/svvdordrecht.jpg"
};
  const names = {
  "AZ '67": "AZ",
  "AZ Alkmaar": "AZ",
  "BV Veendam": "SC Veendam",
  "Cambuur": "SC Cambuur",
  "Cambuur Leeuwarden": "SC Cambuur",
  "DS '79": "FC Dordrecht",
  "DS'79": "FC Dordrecht",
  "Dordrecht '90": "FC Dordrecht",
  "Excelsior Rotterdam": "Excelsior",
  "FC Den Haag": "ADO Den Haag",
  "FC Dordrecht '90": "FC Dordrecht",
  "FC VVV": "VVV-Venlo",
  "FC Wageningen '74": "FC Wageningen",
  "FC Zwolle": "PEC Zwolle",
  "Haarlem": "HFC Haarlem",
  "Heerenveen": "SC Heerenveen",
  "Heracles": "Heracles Almelo",
  "Heracles '74": "Heracles Almelo",
  "Jong AZ Alkmaar": "Jong AZ",
  "M.V.V.": "MVV Maastricht",
  "MVV": "MVV Maastricht",
  "N.A.C.": "NAC Breda",
  "N.E.C.": "NEC",
  "N.E.C. Nijmegen": "NEC",
  "NAC": "NAC Breda",
  "NEC Nijmegen": "NEC",
  "P.E.C. Zwolle": "PEC Zwolle",
  "PSV Eindhoven": "PSV",
  "RBC": "RBC Roosendaal",
  "RKC": "RKC Waalwijk",
  "Roda JC Kerkrade": "Roda JC",
  "SBV Excelsior": "Excelsior",
  "SC Cambuur Leeuwarden": "SC Cambuur",
  "SVV Dordrecht": "SVV/Dordrecht '90",
  "SVV Dordrecht '90": "SVV/Dordrecht '90",
  "SVV Schiedam": "SVV",
  "SVV/Dordrecht 90": "SVV/Dordrecht '90",
  "SVV/Dordrecht'90": "SVV/Dordrecht '90",
  "Sparta": "Sparta Rotterdam",
  "Sparta R.": "Sparta Rotterdam",
  "V.V.V.": "VVV-Venlo",
  "VVV": "VVV-Venlo",
  "Veendam": "SC Veendam",
  "Volendam": "FC Volendam"
};
  // Keep the five original Dutch mappings (and all foreign mappings).
  for (const [club, id] of Object.entries(teamIds)) {
    FOOTBALLMIND_CLUB_LOGOS[normalise(club)] ??= [club, id];
  }
  const key = value => normalise(value).replace(/[‘’]/g, "'").replace(/\s+/g, " ").trim();
  const aliasByKey = new Map(Object.entries(names).map(([label, club]) => [key(label), club]));
  const historicByKey = new Map(Object.entries(historical).map(([club, logo]) => [key(club), { name: club, logo, type: "club" }]));
  const original = fmClueVisual;
  fmClueVisual = function (value) {
    const canonical = aliasByKey.get(key(value)) ?? value;
    return historicByKey.get(key(canonical)) ?? original(canonical);
  };
})();
