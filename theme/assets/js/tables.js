/* Filters for long tables: a text box, plus a menu for each column whose header
 * is in FILTER_COLUMNS. Built only by script, so readers without JavaScript see
 * the full table and no control that would not work. */
(function () {
  "use strict";

  var OSR = window.OSR;
  var MIN_ROWS = 12;
  var FILTER_COLUMNS = ["Category", "Kali menus", "Status", "Level", "Tool", "Group"];
  var MAX_OPTIONS = 60;
  var FILTER_LABELS = { "Kali menus": "Kali menu" };
  var counter = 0;

  function cellText(row, i) {
    var cell = row.cells[i];
    return cell ? cell.textContent.trim() : "";
  }

  function setup(wrap) {
    var table = wrap.querySelector("table");
    if (!table || !table.tBodies[0]) return;
    var rows = Array.prototype.slice.call(table.tBodies[0].rows);
    if (rows.length < MIN_ROWS) return;
    var headers = Array.prototype.map.call(table.tHead.rows[0].cells, function (th) {
      return th.textContent.trim();
    });
    var n = ++counter;
    var label = wrap.getAttribute("aria-label") || "table";

    var bar = document.createElement("div");
    bar.className = "table-filter";
    bar.setAttribute("role", "search");
    bar.setAttribute("aria-label", "Filter " + label);

    var input = document.createElement("input");
    input.type = "search";
    input.id = "osr-filter-" + n;
    input.placeholder = "Filter " + rows.length + " rows";
    input.setAttribute("aria-label", "Filter " + label + " by text");
    input.setAttribute("autocomplete", "off");
    bar.appendChild(input);

    var selects = [];
    headers.forEach(function (name, col) {
      if (FILTER_COLUMNS.indexOf(name) < 0) return;
      var values = {};
      rows.forEach(function (row) {
        cellText(row, col).split(/,\s*/).forEach(function (v) {
          if (v && v !== "—") values[v] = true;
        });
      });
      var keys = Object.keys(values).sort();
      if (keys.length < 2 || keys.length > MAX_OPTIONS) return;
      var select = document.createElement("select");
      select.setAttribute("aria-label", name);
      var all = document.createElement("option");
      all.value = "";
      all.textContent = "Any " + (FILTER_LABELS[name] || name.toLowerCase());
      select.appendChild(all);
      keys.forEach(function (k) {
        var o = document.createElement("option");
        o.value = k;
        o.textContent = k;
        select.appendChild(o);
      });
      select.osrColumn = col;
      selects.push(select);
      bar.appendChild(select);
    });

    var count = document.createElement("span");
    count.className = "table-filter-count";
    count.setAttribute("aria-live", "polite");
    bar.appendChild(count);

    var empty = document.createElement("p");
    empty.className = "table-filter-empty";
    empty.textContent = "No rows match. Clear the filter to see every row.";
    empty.hidden = true;

    var text = rows.map(function (row) {
      return row.textContent.toLowerCase();
    });

    function apply() {
      var terms = input.value.toLowerCase().split(/\s+/).filter(Boolean);
      var shown = 0;
      rows.forEach(function (row, i) {
        var ok = terms.every(function (t) {
          return text[i].indexOf(t) >= 0;
        });
        selects.forEach(function (s) {
          if (ok && s.value) ok = cellText(row, s.osrColumn).split(/,\s*/).indexOf(s.value) >= 0;
        });
        row.hidden = !ok;
        if (ok) shown++;
      });
      count.textContent = shown === rows.length ? rows.length + " rows" : shown + " of " + rows.length + " rows";
      empty.hidden = shown !== 0;
    }

    input.addEventListener("input", apply);
    selects.forEach(function (s) {
      s.addEventListener("change", apply);
    });
    wrap.parentNode.insertBefore(bar, wrap);
    wrap.parentNode.insertBefore(empty, wrap.nextSibling);
    apply();
  }

  Array.prototype.forEach.call(document.querySelectorAll(".doc-body .table-wrap"), setup);
  if (OSR) OSR.tablesReady = true;
})();
