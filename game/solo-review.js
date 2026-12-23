/* Post-round review for Solo Nederland and Solo Engeland. It never writes to the game or score. */
const FootballMindSoloReview = (() => {
  const issueURL = 'https://github.com/vrolijkepatrick/FootballMind/issues/new';
  const reviewClass = 'fm-solo-review-cell';
  const isFinishedSolo = () => state.mode === 'solo' && state.gameOver;
  const make = (tag, text) => {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    return node;
  };

  function candidates(row, column) {
    const database = currentAnswerDatabase();
    const pool = state.soloPool === 'eng' ? FootballMindSoloWorld : FootballMindSoloNederland;
    const valid = [...new Set(validPlayers(row, column))].filter(player =>
      FootballMindData.evaluateAnswer(database, {
        playerId: player.id, query: player.name, row, column, cellAvailable: true,
        gameOver: false, usedPlayerIds: state.usedPlayerNames
      }).accepted
    );
    return valid.map(player => ({ player, familiar: pool.isFamiliar(player) }))
      .sort((a, b) => Number(b.familiar) - Number(a.familiar)
        || (b.player.searchPriority || 0) - (a.player.searchPriority || 0)
        || a.player.name.localeCompare(b.player.name, 'nl'));
  }

  function playerList(entries) {
    const list = make('ul');
    for (const { player } of entries) {
      const year = player.birthYear || String(player.dateOfBirth || player.birthDate || '').slice(0, 4);
      const detail = player.ambiguousName && /^\d{4}$/.test(year) ? ' (' + year + ')' : '';
      list.append(make('li', cleanPlayerName(player.name) + detail));
    }
    return list;
  }

  function reportForm(row, column) {
    const details = make('details');
    details.append(make('summary', 'Deze speler had moeten tellen'));
    const form = make('form');
    form.method = 'get';
    form.action = issueURL;
    form.target = '_blank';
    form.rel = 'noopener noreferrer';
    const label = make('label', 'Naam van de speler');
    const name = make('input');
    name.type = 'text';
    name.required = true;
    name.maxLength = 100;
    name.autocomplete = 'off';
    label.append(name);
    const title = make('input');
    title.type = 'hidden';
    title.name = 'title';
    const body = make('input');
    body.type = 'hidden';
    body.name = 'body';
    const send = make('button', 'Open melding op GitHub');
    send.type = 'submit';
    form.append(label, title, body,
      make('p', 'Je opent een concept op GitHub. Pas als je het daar indient, wordt de melding openbaar. Zet er geen privégegevens in.'), send);
    name.addEventListener('input', () => name.setCustomValidity(''));
    form.addEventListener('submit', event => {
      const player = name.value.trim().replace(/\s+/g, ' ');
      if (!player) {
        event.preventDefault();
        name.setCustomValidity('Vul de naam van de speler in.');
        name.reportValidity();
        return;
      }
      title.value = 'Spelerscheck: ' + row + ' × ' + column;
      body.value = 'Speler: ' + player + '\nClubs: ' + row + ' × ' + column + '\nSpelstand: Solo ' + (state.soloPool === 'eng' ? 'Engeland' : 'Nederland') + ' 5×5\nBron of toelichting (optioneel): ';
    });
    details.append(form);
    return details;
  }

  function open(cell) {
    if (!isFinishedSolo() || !cell?.isConnected || !cell.classList.contains(reviewClass)) return;
    const key = cell.dataset.key;
    if (state.answers[key]) return;
    const [r, c] = key.split('-').map(Number);
    const row = state.rows[r], column = state.columns[c];
    if (!row || !column) return;

    const dialog = make('dialog');
    dialog.id = 'fmSoloReview';
    dialog.setAttribute('aria-labelledby', 'fmSoloReviewTitle');
    const title = make('h2', row + ' × ' + column);
    title.id = 'fmSoloReviewTitle';
    const entries = candidates(row, column);
    const examples = entries.slice(0, 5);
    dialog.append(title, make('p', entries.length ? 'Deze spelers hadden geteld:' : 'Geen passend antwoord gevonden in de database.'));
    if (examples.length) dialog.append(playerList(examples));
    if (entries.length > examples.length) {
      const more = make('details');
      more.append(make('summary', 'Meer geldige antwoorden (' + (entries.length - examples.length) + ')'));
      more.addEventListener('toggle', () => {
        if (more.open && !more.querySelector('ul')) more.append(playerList(entries.slice(examples.length)));
      });
      dialog.append(more);
    }
    dialog.append(reportForm(row, column));
    const close = make('button', 'Terug naar het bord');
    close.type = 'button';
    close.autofocus = true;
    close.addEventListener('click', () => dialog.close());
    dialog.append(close);
    dialog.addEventListener('close', () => {
      dialog.remove();
      if (cell.isConnected) cell.focus();
    }, { once: true });
    document.body.append(dialog);
    dialog.showModal();
  }

  function enable() {
    if (!isFinishedSolo()) return;
    for (const cell of document.querySelectorAll('#board .answer.empty')) {
      if (cell.classList.contains(reviewClass)) continue;
      const [r, c] = cell.dataset.key.split('-').map(Number);
      cell.classList.add(reviewClass);
      cell.disabled = false;
      cell.setAttribute('aria-label', 'Toon gemiste spelers: ' + state.rows[r] + ' × ' + state.columns[c]);
      cell.replaceChildren(make('span', 'Toon spelers'));
      cell.addEventListener('click', () => open(cell));
    }
  }

  function openFirst() {
    open(document.querySelector('#board .' + reviewClass));
  }

  return { enable, openFirst };
})();
