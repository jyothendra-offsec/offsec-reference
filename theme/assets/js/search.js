/* Search: loads the index on first use, ranks sections, and drives the three
   entry points (the dialog, the home-page box and search.html). */
(function () {
  "use strict";

  var OSR = window.OSR;
  var LIMIT_DIALOG = 40;
  var LIMIT_HOME = 12;
  var LIMIT_PAGE = 200;
  var SNIPPET_LENGTH = 160;
  var SUGGESTIONS = ["kerberoast", "chisel", "sudo -l"];

  /* ---------- Index ---------- */
  var indexPromise = null;

  function prepare(raw) {
    var pages = raw.pages.map(function (p) {
      return { url: p[0], title: p[1], category: p[2] || "Pages", titleLower: p[1].toLowerCase() };
    });
    var records = raw.records.map(function (r, i) {
      return {
        order: i,
        page: pages[r[0]],
        anchor: r[1],
        title: r[2],
        text: r[3],
        titleLower: r[2].toLowerCase(),
        textLower: r[3].toLowerCase(),
      };
    });
    return { pages: pages, records: records };
  }

  function loadIndex() {
    if (indexPromise) return indexPromise;
    indexPromise = new Promise(function (resolve, reject) {
      function done() {
        if (window.OSR_SEARCH_INDEX) resolve(prepare(window.OSR_SEARCH_INDEX));
        else reject(new Error("empty search index"));
      }
      if (window.OSR_SEARCH_INDEX) return done();
      if (!OSR.searchIndexUrl) return reject(new Error("no search index"));
      var script = document.createElement("script");
      script.src = OSR.searchIndexUrl;
      script.async = true;
      script.onload = done;
      script.onerror = function () {
        script.parentNode.removeChild(script);
        reject(new Error("search index failed to load"));
      };
      document.head.appendChild(script);
    });
    /* Let a later attempt try again after a failure. */
    indexPromise.catch(function () {
      indexPromise = null;
    });
    return indexPromise;
  }

  /* ---------- Ranking ---------- */
  function parseQuery(value) {
    var normalized = value.toLowerCase().replace(/\s+/g, " ").trim();
    var terms = [];
    normalized.split(" ").forEach(function (term) {
      term = term.replace(/^["'`]+|["'`]+$/g, "");
      if (term && terms.indexOf(term) < 0) terms.push(term);
    });
    return { text: value.trim(), phrase: normalized.replace(/^["'`]+|["'`]+$/g, ""), terms: terms };
  }

  function atWordStart(text, i) {
    return i === 0 || !/[a-z0-9]/.test(text.charAt(i - 1));
  }

  /* Where a term occurs, or -1. Terms of one or two characters ("-l", "id") count
     only at the start of a word, so they do not match inside longer words. */
  function find(text, term) {
    if (term.length > 2) return text.indexOf(term);
    for (var i = text.indexOf(term); i >= 0; i = text.indexOf(term, i + 1)) {
      if (atWordStart(text, i)) return i;
    }
    return -1;
  }

  /* Every term must appear in the section title, the page title or the section text. */
  function score(record, query) {
    var total = 0;
    for (var t = 0; t < query.terms.length; t++) {
      var term = query.terms[t];
      var inTitle = find(record.titleLower, term);
      var inPage = find(record.page.titleLower, term);
      var inText = find(record.textLower, term);
      if (inTitle < 0 && inPage < 0 && inText < 0) return 0;
      if (inTitle >= 0) total += atWordStart(record.titleLower, inTitle) ? 15 : 10;
      if (inPage >= 0) total += 5;
      if (inText >= 0) total += atWordStart(record.textLower, inText) ? 2 : 1;
    }
    if (query.terms.length > 1) {
      if (record.titleLower.indexOf(query.phrase) >= 0) total += 15;
      else if (record.textLower.indexOf(query.phrase) >= 0) total += 8;
    }
    if (record.titleLower === query.phrase) total += 20;
    return total;
  }

  function search(index, value, limit) {
    var query = parseQuery(value);
    var hits = [];
    if (query.terms.length) {
      index.records.forEach(function (record) {
        var s = score(record, query);
        if (s > 0) hits.push({ record: record, score: s });
      });
      hits.sort(function (a, b) {
        return b.score - a.score || a.record.order - b.record.order;
      });
    }
    var shown = hits.slice(0, limit);
    /* Group by category; groups keep the order of their best result. */
    var groups = [];
    var byCategory = new Map();
    shown.forEach(function (hit) {
      var name = hit.record.page.category;
      if (!byCategory.has(name)) {
        byCategory.set(name, { category: name, hits: [] });
        groups.push(byCategory.get(name));
      }
      byCategory.get(name).hits.push(hit);
    });
    return { query: query, total: hits.length, shown: shown.length, groups: groups };
  }

  /* ---------- Rendering helpers (DOM only: no HTML strings) ---------- */
  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  function hrefFor(record) {
    return OSR.root + record.page.url + (record.anchor ? "#" + record.anchor : "");
  }

  function searchPageHref(value) {
    var q = value.trim();
    return OSR.root + "search.html" + (q ? "?q=" + encodeURIComponent(q) : "");
  }

  function plural(n, word) {
    return n + " " + word + (n === 1 ? "" : "s");
  }

  function snippet(record, terms) {
    var text = record.text;
    if (!text) return "";
    var pos = -1;
    terms.forEach(function (term) {
      var i = find(record.textLower, term);
      if (i >= 0 && (pos < 0 || i < pos)) pos = i;
    });
    var start = 0;
    if (pos > 40) {
      start = pos - 40;
      var space = text.lastIndexOf(" ", start);
      if (space >= 0 && start - space < 20) start = space + 1;
    }
    var end = Math.min(text.length, start + SNIPPET_LENGTH);
    if (end < text.length) {
      var next = text.indexOf(" ", end);
      if (next >= 0 && next - end < 20) end = next;
    }
    return (start > 0 ? "… " : "") + text.slice(start, end).trim() + (end < text.length ? " …" : "");
  }

  function highlight(text, terms) {
    var fragment = document.createDocumentFragment();
    var lower = text.toLowerCase();
    if (lower.length !== text.length) {
      fragment.appendChild(document.createTextNode(text));
      return fragment;
    }
    var ranges = [];
    terms.forEach(function (term) {
      for (var i = lower.indexOf(term); i >= 0; i = lower.indexOf(term, i + term.length)) {
        if (term.length > 2 || atWordStart(lower, i)) ranges.push([i, i + term.length]);
      }
    });
    ranges.sort(function (a, b) {
      return a[0] - b[0] || b[1] - a[1];
    });
    var pos = 0;
    ranges.forEach(function (range) {
      if (range[1] <= pos) return;
      var start = Math.max(range[0], pos);
      if (start > pos) fragment.appendChild(document.createTextNode(text.slice(pos, start)));
      fragment.appendChild(el("mark", null, text.slice(start, range[1])));
      pos = range[1];
    });
    if (pos < text.length) fragment.appendChild(document.createTextNode(text.slice(pos)));
    return fragment;
  }

  /* Title, owning page (for sections) and a snippet with the terms marked. */
  function fillResult(node, record, terms, snippetTag) {
    var title = el("span", "search-result-title");
    title.appendChild(highlight(record.title, terms));
    node.appendChild(title);
    if (record.anchor) node.appendChild(el("span", "search-result-page", record.page.title));
    var text = snippet(record, terms);
    if (text) {
      var body = el(snippetTag, "search-result-snippet");
      body.appendChild(highlight(text, terms));
      node.appendChild(body);
    }
  }

  function showIntro(status, message, onPick) {
    status.textContent = "";
    status.appendChild(document.createTextNode(message));
    var row = el("span", "search-suggestions");
    row.appendChild(el("span", null, "Try"));
    SUGGESTIONS.forEach(function (word) {
      var button = el("button", "search-suggestion", word);
      button.type = "button";
      button.addEventListener("click", function () {
        onPick(word);
      });
      row.appendChild(button);
    });
    status.appendChild(row);
  }

  function showNoResults(status, query) {
    status.textContent = "";
    status.appendChild(document.createTextNode("No results for "));
    status.appendChild(el("strong", null, "“" + query.text + "”"));
    status.appendChild(
      document.createTextNode(". Check the spelling, use fewer words, or search for a tool or technique name.")
    );
  }

  /* Move to a section of the page that is already open, and put focus there. */
  function goToFragment(url) {
    var id = decodeURIComponent(url.hash.slice(1));
    if (!id) {
      window.scrollTo(0, 0);
      var main = document.getElementById("osr-main");
      if (main) main.focus({ preventScroll: true });
      return;
    }
    var target = document.getElementById(id);
    if (!target) {
      window.location.href = url.href;
      return;
    }
    if (window.location.hash !== url.hash) window.location.hash = url.hash;
    else target.scrollIntoView();
    var focusable = target.querySelector("a.heading-link");
    if (!focusable) {
      if (!target.hasAttribute("tabindex")) target.setAttribute("tabindex", "-1");
      focusable = target;
    }
    focusable.focus({ preventScroll: true });
  }

  /* ---------- Combobox: shared by the dialog and the home-page box ---------- */
  function createCombobox(cfg) {
    var input = cfg.input;
    var listbox = cfg.listbox;
    var options = [];
    var active = -1;
    var visible = true;
    var token = 0;
    var announceTimer = null;

    function setActive(index, scroll) {
      if (options[active]) options[active].setAttribute("aria-selected", "false");
      active = index;
      var option = options[active];
      if (option) {
        option.setAttribute("aria-selected", "true");
        if (visible) input.setAttribute("aria-activedescendant", option.id);
        if (scroll) option.scrollIntoView({ block: "nearest" });
      } else {
        input.removeAttribute("aria-activedescendant");
      }
    }

    function syncExpanded() {
      var open = visible && options.length > 0;
      input.setAttribute("aria-expanded", String(open));
      if (!open) input.removeAttribute("aria-activedescendant");
      else if (options[active]) input.setAttribute("aria-activedescendant", options[active].id);
    }

    function addOption(parent, option, id) {
      option.id = id;
      option.setAttribute("role", "option");
      option.setAttribute("aria-selected", "false");
      option.tabIndex = -1;
      parent.appendChild(option);
      options.push(option);
    }

    function render(result) {
      listbox.textContent = "";
      options = [];
      active = -1;
      var n = 0;
      result.groups.forEach(function (group) {
        var box = el("div", "search-group");
        box.setAttribute("role", "group");
        box.setAttribute("aria-label", group.category);
        var head = el("div", "search-group-title", group.category);
        head.setAttribute("aria-hidden", "true");
        box.appendChild(head);
        group.hits.forEach(function (hit) {
          var option = el("a", "search-result");
          option.href = hrefFor(hit.record);
          fillResult(option, hit.record, result.query.terms, "span");
          addOption(box, option, cfg.prefix + n++);
        });
        listbox.appendChild(box);
      });
      if (result.total > result.shown) {
        var more = el("a", "search-more", "Show all " + result.total + " results");
        more.href = searchPageHref(result.query.text);
        addOption(listbox, more, cfg.prefix + n++);
      }
      if (cfg.scroller) cfg.scroller.scrollTop = 0;
      setActive(options.length ? 0 : -1, false);
      syncExpanded();
    }

    function clear() {
      listbox.textContent = "";
      options = [];
      setActive(-1, false);
      syncExpanded();
    }

    function announce(message) {
      window.clearTimeout(announceTimer);
      announceTimer = window.setTimeout(function () {
        OSR.announce(message, cfg.live);
      }, 500);
    }

    function pick(word) {
      input.value = word;
      input.focus();
      update();
    }

    function update() {
      var value = input.value;
      var mine = ++token;
      if (!value.trim()) {
        clear();
        window.clearTimeout(announceTimer);
        if (cfg.introMessage) showIntro(cfg.status, cfg.introMessage, pick);
        else cfg.status.textContent = "";
        if (cfg.onQuery) cfg.onQuery(false);
        return;
      }
      if (cfg.onQuery) cfg.onQuery(true);
      var loadingTimer = window.setTimeout(function () {
        if (mine === token) cfg.status.textContent = "Loading the search index…";
      }, 150);
      loadIndex().then(
        function (index) {
          window.clearTimeout(loadingTimer);
          if (mine !== token) return;
          var result = search(index, value, cfg.limit);
          render(result);
          if (result.total) {
            cfg.status.textContent = "";
            announce(plural(result.total, "result") + " available.");
          } else {
            showNoResults(cfg.status, result.query);
            announce("No results.");
          }
        },
        function () {
          window.clearTimeout(loadingTimer);
          if (mine !== token) return;
          clear();
          cfg.status.textContent = "The search index could not be loaded. Reload the page to try again.";
        }
      );
    }

    function follow(option, newTab) {
      if (newTab) {
        window.open(option.href, "_blank", "noopener");
        return;
      }
      var url = new URL(option.href, window.location.href);
      var here = new URL(window.location.href);
      var samePage = url.pathname === here.pathname && url.search === here.search;
      if (cfg.onFollow) cfg.onFollow();
      if (samePage) goToFragment(url);
      else window.location.href = url.href;
    }

    input.addEventListener("input", update);
    input.addEventListener("keydown", function (event) {
      if (event.isComposing) return;
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        if (!options.length || !visible) return;
        event.preventDefault();
        var step = event.key === "ArrowDown" ? 1 : -1;
        setActive((active + step + options.length) % options.length, true);
      } else if (event.key === "Enter") {
        if (visible && options[active]) {
          event.preventDefault();
          follow(options[active], event.ctrlKey || event.metaKey);
        } else if (input.value.trim() && cfg.onSubmit) {
          event.preventDefault();
          cfg.onSubmit(input.value);
        }
      }
    });
    /* Keep focus in the input while the pointer picks an option. */
    listbox.addEventListener("mousedown", function (event) {
      event.preventDefault();
    });
    listbox.addEventListener("mousemove", function (event) {
      var index = options.indexOf(event.target.closest('[role="option"]'));
      if (index >= 0 && index !== active) setActive(index, false);
    });
    listbox.addEventListener("click", function (event) {
      var option = event.target.closest('[role="option"]');
      if (!option || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      follow(option, false);
    });

    return {
      input: input,
      update: update,
      setVisible: function (value) {
        visible = value;
        syncExpanded();
      },
    };
  }

  /* ---------- Dialog (every page) ---------- */
  function setupDialog() {
    var dialog = document.getElementById("osr-search");
    var trigger = document.querySelector(".search-trigger");
    if (!dialog || !trigger || typeof dialog.showModal !== "function") return null;
    var input = document.getElementById("osr-search-input");
    var restoreFocusTo = null;
    var restoreFocus = true;

    function closeForNavigation() {
      restoreFocus = false;
      dialog.close();
    }

    var combo = createCombobox({
      input: input,
      listbox: document.getElementById("osr-search-results"),
      status: dialog.querySelector("[data-search-status]"),
      live: dialog.querySelector("[data-search-live]"),
      scroller: dialog.querySelector(".search-body"),
      limit: LIMIT_DIALOG,
      prefix: "osr-search-opt-",
      introMessage: "Search every page by title, heading, text or command. ",
      onFollow: closeForNavigation,
      onSubmit: function (value) {
        closeForNavigation();
        window.location.href = searchPageHref(value);
      },
    });

    function open() {
      if (!dialog.open) {
        restoreFocusTo = document.activeElement;
        dialog.showModal();
      }
      input.focus();
      input.select();
      combo.update();
    }

    trigger.hidden = false;
    trigger.addEventListener("click", open);
    trigger.addEventListener("pointerenter", loadIndex);
    trigger.addEventListener("focus", loadIndex);
    dialog.querySelector("[data-search-close]").addEventListener("click", function () {
      dialog.close();
    });
    /* In a search field Chrome spends the first Esc on clearing the text; close at once instead. */
    dialog.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && !event.isComposing) {
        event.preventDefault();
        dialog.close();
      }
    });
    /* A click on the backdrop lands on the <dialog> element itself. */
    dialog.addEventListener("click", function (event) {
      if (event.target === dialog) dialog.close();
    });
    dialog.addEventListener("close", function () {
      if (restoreFocus && restoreFocusTo && restoreFocusTo.focus && document.contains(restoreFocusTo)) {
        restoreFocusTo.focus({ preventScroll: true });
      }
      restoreFocus = true;
    });

    return {
      open: open,
      isOpen: function () {
        return dialog.open;
      },
    };
  }

  /* ---------- Home-page box ---------- */
  function setupHome() {
    var form = document.querySelector("[data-home-search]");
    if (!form) return null;
    var input = document.getElementById("osr-home-q");
    var popup = form.querySelector(".home-search-popup");
    var hasQuery = false;
    var combo;

    function show(value) {
      popup.hidden = !value;
      combo.setVisible(value);
    }

    combo = createCombobox({
      input: input,
      listbox: document.getElementById("osr-home-results"),
      status: popup.querySelector("[data-search-status]"),
      scroller: popup,
      limit: LIMIT_HOME,
      prefix: "osr-home-opt-",
      onQuery: function (value) {
        hasQuery = value;
        show(value && document.activeElement === input);
      },
      onFollow: function () {
        show(false);
      },
    });

    form.hidden = false;
    input.addEventListener("focus", function () {
      loadIndex();
      if (hasQuery) show(true);
    });
    input.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && !popup.hidden) {
        event.preventDefault();
        show(false);
      }
    });
    form.addEventListener("focusout", function (event) {
      if (!form.contains(event.relatedTarget)) show(false);
    });
    /* Coming back with the browser's Back button can restore a typed query. */
    if (input.value.trim()) combo.update();
    return { input: input };
  }

  /* ---------- search.html ---------- */
  function setupPage() {
    var form = document.querySelector("[data-search-page]");
    if (!form) return null;
    var container = form.parentNode;
    var input = document.getElementById("osr-page-q");
    var status = container.querySelector("[data-search-status]");
    var results = container.querySelector("[data-search-page-results]");
    var baseTitle = document.title;
    var timer = null;
    var token = 0;

    function setUrl(value) {
      try {
        var url = new URL(window.location.href);
        if (value) url.searchParams.set("q", value);
        else url.searchParams.delete("q");
        window.history.replaceState(null, "", url.href);
      } catch (e) {
        /* Some browsers refuse history changes on file:// pages; the results still show. */
      }
    }

    function renderResults(result) {
      results.textContent = "";
      result.groups.forEach(function (group) {
        var section = el("section", "search-page-group");
        section.appendChild(el("h2", null, group.category));
        var list = el("ol", "search-page-list");
        group.hits.forEach(function (hit) {
          var item = el("li", "search-page-item");
          var link = el("a", "search-page-link");
          link.href = hrefFor(hit.record);
          var title = el("span", "search-result-title");
          title.appendChild(highlight(hit.record.title, result.query.terms));
          link.appendChild(title);
          item.appendChild(link);
          if (hit.record.anchor) item.appendChild(el("span", "search-result-page", hit.record.page.title));
          var text = snippet(hit.record, result.query.terms);
          if (text) {
            var body = el("p", "search-result-snippet");
            body.appendChild(highlight(text, result.query.terms));
            item.appendChild(body);
          }
          list.appendChild(item);
        });
        section.appendChild(list);
        results.appendChild(section);
      });
    }

    function run() {
      var value = input.value.trim();
      var mine = ++token;
      setUrl(value);
      if (!value) {
        results.textContent = "";
        document.title = baseTitle;
        showIntro(status, "Type to search every page by title, heading, text or command. ", function (word) {
          input.value = word;
          input.focus();
          run();
        });
        return;
      }
      status.textContent = "Loading the search index…";
      loadIndex().then(
        function (index) {
          if (mine !== token) return;
          var result = search(index, value, LIMIT_PAGE);
          renderResults(result);
          document.title = value + " · " + baseTitle;
          if (!result.total) {
            showNoResults(status, result.query);
            return;
          }
          status.textContent = "";
          var q = el("strong", null, "“" + result.query.text + "”");
          if (result.total > result.shown) {
            status.appendChild(
              document.createTextNode("Showing the first " + result.shown + " of " + result.total + " results for ")
            );
            status.appendChild(q);
            status.appendChild(document.createTextNode(". Add words to narrow the search."));
          } else {
            status.appendChild(document.createTextNode(plural(result.total, "result") + " for "));
            status.appendChild(q);
            status.appendChild(document.createTextNode("."));
          }
        },
        function () {
          if (mine !== token) return;
          results.textContent = "";
          status.textContent = "The search index could not be loaded. Reload the page to try again.";
        }
      );
    }

    form.hidden = false;
    input.value = new URLSearchParams(window.location.search).get("q") || "";
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      window.clearTimeout(timer);
      run();
    });
    input.addEventListener("input", function () {
      window.clearTimeout(timer);
      timer = window.setTimeout(run, 150);
    });
    run();
    if (!input.value) input.focus();
    return { input: input };
  }

  var dialog = setupDialog();
  var local = setupHome() || setupPage();

  /* "/" and Ctrl+K / Cmd+K: the page's own search box if it has one, otherwise the dialog. */
  document.addEventListener("keydown", function (event) {
    if (event.defaultPrevented || event.isComposing) return;
    var commandK = (event.key === "k" || event.key === "K") && (event.ctrlKey || event.metaKey) &&
      !event.altKey && !event.shiftKey;
    var slash = event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey &&
      !OSR.isEditable(event.target);
    if (!commandK && !slash) return;
    if (document.body.classList.contains("nav-is-open")) return;
    if (dialog && dialog.isOpen()) {
      if (commandK) {
        event.preventDefault();
        dialog.open();
      }
      return;
    }
    event.preventDefault();
    if (local) {
      local.input.focus();
      local.input.select();
    } else if (dialog) {
      dialog.open();
    } else {
      window.location.href = searchPageHref("");
    }
  });

  OSR.search = { load: loadIndex, query: search };
})();
