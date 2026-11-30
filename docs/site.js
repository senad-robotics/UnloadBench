"use strict";

const affiliationDetails = document.querySelector(".affiliation-details");
const compactHeader = window.matchMedia("(max-width: 530px)");
function showAffiliations() {
  affiliationDetails.open = !compactHeader.matches;
}
showAffiliations();
compactHeader.addEventListener("change", showAffiliations);

const film = document.querySelector(".paper-film video");
const cover = document.querySelector(".film-cover");
film.hidden = true;
cover.hidden = false;

cover.addEventListener("click", () => {
  cover.hidden = true;
  film.hidden = false;
  film.focus({ preventScroll: true });
  film.play().catch(() => {
    // Native controls remain available when the browser requires another gesture.
  });
});

const copyButton = document.getElementById("copy-citation");
copyButton.hidden = false;
copyButton.addEventListener("click", async () => {
  const citation = document.getElementById("bibtex");
  const status = document.getElementById("copy-status");
  try {
    await navigator.clipboard.writeText(citation.textContent);
    status.textContent = "Citation copied.";
  } catch {
    const range = document.createRange();
    range.selectNodeContents(citation);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    status.textContent = "Citation selected. Use your device’s copy command.";
  }
});
