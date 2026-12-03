"use strict";

// Every table sorts by the column that is selected: numbers by value, names by letter; a second click turns the order.
for (const table of document.querySelectorAll("table.lb")) {
  const heads = [...table.tHead.rows[0].cells], body = table.tBodies[0];
  heads.forEach((head, column) => {
    head.tabIndex = 0; head.setAttribute("role", "columnheader"); head.classList.add("sort");
    const sort = () => {
      const down = head.getAttribute("aria-sort") !== "descending";
      const value = row => { const cell = row.cells[column]; return cell.dataset.v !== undefined ? Number(cell.dataset.v) : cell.textContent.trim().toLowerCase(); };
      const rows = [...body.rows].sort((a, b) => { const x = value(a), y = value(b); return (x < y ? -1 : x > y ? 1 : 0) * (down ? -1 : 1); });
      for (const h of heads) h.removeAttribute("aria-sort");
      head.setAttribute("aria-sort", down ? "descending" : "ascending");
      body.append(...rows);
    };
    head.addEventListener("click", sort);
    head.addEventListener("keydown", event => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); sort(); } });
  });
  heads[heads.length - 3].setAttribute("aria-sort", "descending");          // as written: by UBS
}
