/* Shared helpers. The other scripts in this bundle read window.OSR. */
(function () {
  "use strict";

  var script = document.currentScript;
  var OSR = (window.OSR = {
    /* Relative path from this page to the site root, e.g. "../". */
    root: (script && script.getAttribute("data-root")) || "",
    searchIndexUrl: script ? script.getAttribute("data-search-index") : null,
  });

  /* Say something to screen-reader users through a polite live region (the page's by default). */
  OSR.announce = function (message, region) {
    var live = region || document.getElementById("osr-live");
    if (!live) return;
    live.textContent = "";
    window.setTimeout(function () {
      live.textContent = message;
    }, 60);
  };

  /* True when a key press belongs to a text field rather than to the page. */
  OSR.isEditable = function (el) {
    if (!el || el === document.body) return false;
    if (el.isContentEditable) return true;
    var tag = el.tagName;
    if (tag === "TEXTAREA" || tag === "SELECT") return true;
    if (tag !== "INPUT") return false;
    return !/^(button|checkbox|radio|range|submit|reset|file|image|color)$/i.test(el.type);
  };

  /* sessionStorage can be unavailable (privacy modes, some file:// setups). */
  OSR.store = {
    get: function (key) {
      try {
        return JSON.parse(window.sessionStorage.getItem(key));
      } catch (e) {
        return null;
      }
    },
    set: function (key, value) {
      try {
        window.sessionStorage.setItem(key, JSON.stringify(value));
      } catch (e) {
        /* Not stored: the page still works, it just forgets. */
      }
    },
  };

  /* A decorative chevron icon, built with DOM methods (no HTML strings). */
  OSR.chevron = function () {
    var NS = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(NS, "svg");
    var attrs = {
      class: "icon icon-chevron", viewBox: "0 0 16 16", width: "14", height: "14",
      "aria-hidden": "true", focusable: "false", fill: "none", stroke: "currentColor",
      "stroke-width": "1.5", "stroke-linecap": "round", "stroke-linejoin": "round",
    };
    Object.keys(attrs).forEach(function (name) {
      svg.setAttribute(name, attrs[name]);
    });
    var path = document.createElementNS(NS, "path");
    path.setAttribute("d", "M6 3.75 10.25 8 6 12.25");
    svg.appendChild(path);
    return svg;
  };
})();
