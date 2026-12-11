/* Filtros y ordenación para la tabla de write-ups (#wu-table). Sin dependencias. */
(function () {
  "use strict";

  function init() {
    var table = document.getElementById("wu-table");
    if (!table) return;

    var rows = Array.prototype.slice.call(table.tBodies[0].rows);
    var total = rows.length;
    var state = { q: "", platform: "", os: "", difficulty: "" };

    var specs = [
      { key: "platform", label: "Plataforma", values: function (r) { return [r.dataset.platform]; } },
      { key: "os", label: "SO", values: function (r) { return [r.dataset.os]; } },
      { key: "difficulty", label: "Dificultad", values: function (r) { return [r.dataset.difficulty]; } }
    ];

    // Lee filtros de la URL (?tag=lfi&os=Linux) para poder compartir enlaces filtrados.
    var params = new URLSearchParams(window.location.search);
    Object.keys(state).forEach(function (k) { if (params.has(k)) state[k] = params.get(k); });

    // Texto de búsqueda precalculado por fila.
    rows.forEach(function (r) { r._text = r.textContent.toLowerCase(); });

    // ---- Controles ----
    var controls = document.createElement("div");
    controls.className = "wu-controls";

    var search = document.createElement("input");
    search.type = "search";
    search.placeholder = "Buscar por nombre, técnica, CVE...";
    search.setAttribute("aria-label", "Buscar en los write-ups");
    search.value = state.q;
    search.addEventListener("input", function () { state.q = search.value; apply(); });
    controls.appendChild(search);

    var selects = {};
    specs.forEach(function (spec) {
      var seen = {};
      rows.forEach(function (r) { spec.values(r).forEach(function (v) { if (v) seen[v] = true; }); });
      var options = Object.keys(seen).sort(function (a, b) {
        if (spec.key === "difficulty") return rank(a) - rank(b);
        return a.toLowerCase().localeCompare(b.toLowerCase());
      });
      if (!options.length) return;

      var label = document.createElement("label");
      label.textContent = spec.label;
      var sel = document.createElement("select");
      var all = document.createElement("option");
      all.value = ""; all.textContent = "Todas";
      sel.appendChild(all);
      options.forEach(function (o) {
        var opt = document.createElement("option");
        opt.value = o; opt.textContent = o;
        sel.appendChild(opt);
      });
      sel.value = state[spec.key] || "";
      sel.addEventListener("change", function () { state[spec.key] = sel.value; apply(); });
      label.appendChild(sel);
      controls.appendChild(label);
      selects[spec.key] = sel;
    });

    var clear = document.createElement("button");
    clear.type = "button";
    clear.className = "md-button";
    clear.textContent = "Limpiar filtros";
    clear.addEventListener("click", function () {
      Object.keys(state).forEach(function (k) { state[k] = ""; });
      search.value = "";
      Object.keys(selects).forEach(function (k) { selects[k].value = ""; });
      apply();
    });
    controls.appendChild(clear);

    var count = document.createElement("p");
    count.className = "wu-count";
    count.setAttribute("aria-live", "polite");

    var empty = document.createElement("p");
    empty.className = "wu-empty";
    empty.textContent = "Ningún write-up coincide con los filtros.";
    empty.hidden = true;

    var wrap = table.parentNode;
    wrap.parentNode.insertBefore(controls, wrap);
    wrap.parentNode.insertBefore(count, wrap);
    wrap.parentNode.insertBefore(empty, wrap.nextSibling);

    function rank(d) {
      var map = { easy: 1, "fácil": 1, medium: 2, media: 2, hard: 3, "difícil": 3, insane: 4 };
      return map[d.toLowerCase()] || 9;
    }

    // ---- Filtrado ----
    function apply() {
      var q = state.q.trim().toLowerCase();
      var shown = 0;
      rows.forEach(function (r) {
        var ok = (!q || r._text.indexOf(q) !== -1) &&
          specs.every(function (spec) {
            var want = state[spec.key];
            return !want || spec.values(r).indexOf(want) !== -1;
          });
        r.hidden = !ok;
        if (ok) shown++;
      });
      count.textContent = shown + " de " + total + " write-ups";
      empty.hidden = shown !== 0;

      var p = new URLSearchParams();
      Object.keys(state).forEach(function (k) { if (state[k]) p.set(k, state[k]); });
      var qs = p.toString();
      history.replaceState(null, "", window.location.pathname + (qs ? "?" + qs : ""));
    }

    // Clic en una etiqueta de la tabla = buscar esa técnica.
    table.addEventListener("click", function (e) {
      var chip = e.target.closest(".wu-chip");
      if (!chip) return;
      state.q = chip.dataset.tag;
      search.value = state.q;
      apply();
    });

    // ---- Ordenación ----
    var sortCol = -1, sortAsc = true;
    function cellKey(r, i) {
      var c = r.cells[i];
      return (c.dataset.sort !== undefined ? c.dataset.sort : c.textContent).toLowerCase();
    }
    function sortBy(i) {
      sortAsc = sortCol === i ? !sortAsc : true;
      sortCol = i;
      var numeric = i === 3;
      var body = table.tBodies[0];
      rows.sort(function (a, b) {
        var x = cellKey(a, i), y = cellKey(b, i);
        var r = numeric ? Number(x) - Number(y) : x.localeCompare(y);
        return sortAsc ? r : -r;
      });
      rows.forEach(function (r) { body.appendChild(r); });
      Array.prototype.forEach.call(table.tHead.rows[0].cells, function (th, n) {
        th.setAttribute("aria-sort", n === i ? (sortAsc ? "ascending" : "descending") : "none");
      });
    }
    Array.prototype.forEach.call(table.tHead.rows[0].cells, function (th, i) {
      th.addEventListener("click", function () { sortBy(i); });
      th.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); sortBy(i); }
      });
    });

    apply();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();

/* Cuenta atrás de las máquinas activas: <span class="wu-countdown" data-until="ISO">. */
(function () {
  "use strict";
  function init() {
    var els = document.querySelectorAll(".wu-countdown");
    if (!els.length) return;
    function tick() {
      var now = Date.now();
      Array.prototype.forEach.call(els, function (el) {
        var ms = Date.parse(el.dataset.until) - now;
        if (isNaN(ms)) return;
        if (ms <= 0) {
          el.textContent = el.dataset.approx ? "Próximamente" : "Publicándose…";
          if (!window.__wuReload) { window.__wuReload = setTimeout(function () { location.reload(); }, 5 * 60 * 1000); }
          return;
        }
        var s = Math.floor(ms / 1000);
        var d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600),
            m = Math.floor(s % 3600 / 60), sec = s % 60;
        el.textContent = (el.dataset.approx ? "Próximamente · ~" : "Próximamente · ") + d + "d " + h + "h " + m + "m " + sec + "s";
      });
    }
    tick();
    setInterval(tick, 1000);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
