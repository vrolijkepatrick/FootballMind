/* Optional, clipboard-only reporting on the shared game answer route. */
(() => {
  "use strict";

  function soloReportHost() {
    const existing = document.getElementById("fmPlayerAnswerReport");
    if (existing) return existing;
    const results = document.getElementById("fmPlayerResults");
    if (!results) return null;
    const host = document.createElement("div");
    host.id = "fmPlayerAnswerReport";
    host.className = "fm-answer-report";
    host.hidden = true;
    const feedback = document.getElementById("fmPlayerFeedback");
    if (feedback) results.before(feedback);
    results.before(host);
    return host;
  }

  function clearAnswerReport(onlyId) {
    for (const id of onlyId ? [onlyId] : ["fmAnswerReport", "fmPlayerAnswerReport"]) {
      const host = document.getElementById(id);
      if (!host) continue;
      host.hidden = true;
      host.replaceChildren();
    }
  }

  function showAnswerReport(player, row, column) {
    if (!player?.name || !row || !column) return;
    const host = state.mode === "solo" ? soloReportHost() : document.getElementById("fmAnswerReport");
    if (!host) return;
    const mode = state.mode === "solo"
      ? state.soloPool === "eng" ? "Solo Engeland 5×5" : (document.getElementById("fmStartScreen")?.dataset.soloPool === "nl" ? "Solo Nederland 5×5" : "Solo 5×5")
      : state.mode === "teams" ? "Teams 5×5" : "Samen 3×3";
    const report = `FootballMind (${mode}): ${player.name} werd afgekeurd bij ${row} × ${column}.${player.id ? ` Speler-ID: ${player.id}.` : ""}`;
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Dit antwoord klopt wel";
    const feedback = document.createElement("p");
    feedback.setAttribute("role", "status");
    feedback.hidden = true;
    const manual = document.createElement("textarea");
    manual.readOnly = true;
    manual.rows = 3;
    manual.hidden = true;
    manual.setAttribute("aria-label", "Melding kopiëren");
    manual.value = report;
    button.addEventListener("click", async () => {
      try {
        await globalThis.navigator.clipboard.writeText(report);
        if (host.hidden || host.firstChild !== button) return;
        manual.hidden = true;
        feedback.textContent = "Melding gekopieerd. Plak ’m in de chat.";
      } catch {
        if (host.hidden || host.firstChild !== button) return;
        feedback.textContent = "Kopieer deze melding en plak ’m in de chat.";
        manual.hidden = false;
        manual.focus();
        manual.select();
      }
      feedback.hidden = false;
    });
    host.replaceChildren(button, feedback, manual);
    host.hidden = false;
  }


  // The original submit owns validation, turns, scores and board rendering.
  const submit = submitAnswer;
  let attemptNumber = 0;
  submitAnswer = async function (...args) {
    clearAnswerReport();
    const number = ++attemptNumber;
    const [rowIndex, columnIndex] = (state.selected || "").split("-").map(Number);
    const rows = state.rows, columns = state.columns, mode = state.mode;
    const result = await submit.apply(this, args);
    if (number === attemptNumber && state.rows === rows && state.columns === columns && state.mode === mode &&
        !result.accepted && ["row_mismatch", "column_mismatch"].includes(result.reason)) {
      showAnswerReport(result.player, rows[rowIndex], columns[columnIndex]);
    }
    return result;
  };

  const reset = resetMatchBoard;
  resetMatchBoard = function (...args) {
    ++attemptNumber;
    clearAnswerReport();
    return reset.apply(this, args);
  };

  const close = closePlayerSearch;
  closePlayerSearch = function (...args) {
    ++attemptNumber;
    clearAnswerReport("fmPlayerAnswerReport");
    return close.apply(this, args);
  };

  document.addEventListener("input", event => {
    if (event.target.id === "fmPlayerSearchInput") clearAnswerReport("fmPlayerAnswerReport");
  }, true);
  document.addEventListener("click", event => {
    if (event.target.closest?.("#fmPassTurn, #newGame")) clearAnswerReport();
  }, true);
})();
