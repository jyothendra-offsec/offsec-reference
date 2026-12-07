/* Search: loads the index on first use, ranks tools, commands, flags, Kali
   packages and page sections, and drives the three entry points (the dialog,
   the home-page box and search.html). Recent searches stay in this browser. */
(function () {
  "use strict";

  var OSR = window.OSR;
  var LIMIT_DIALOG = 40;
  var LIMIT_HOME = 12;
  var LIMIT_PAGE = 200;
  var SNIPPET_LENGTH = 160;
  var SUGGESTIONS = ["nmap -sV", "list smb shares", "kerberoast", "sudo -l"];
  var RECENT_KEY = "osr-recent-searches";
  var RECENT_MAX = 6;
  /* Words that carry no meaning in a question ("how do I scan ports"); dropped when other words remain. */
  var STOPWORDS = ["how", "do", "does", "i", "to", "the", "a", "an", "of", "for", "on", "in", "with", "can",
    "what", "which", "is", "my", "me", "using", "use", "from", "and", "or", "tool", "tools", "command", "commands"];
  /* A term also matches its alternatives, so plain-language queries reach the right words. */
  var SYNONYMS = {
    directory: ["directory", "directories", "content discovery", "path"],
    directories: ["directories", "directory", "content discovery"],
    subdomain: ["subdomain", "dns", "vhost", "virtual host"],
    subdomains: ["subdomains", "subdomain", "dns", "vhost"],
    password: ["password", "credential", "hash"],
    passwords: ["passwords", "password", "credential", "hash"],
    crack: ["crack", "cracking", "recover"],
    shares: ["shares", "share", "smb"],
    ports: ["ports", "port"],
    scan: ["scan", "scanning", "scanner", "sweep"],
    find: ["find", "search", "discover", "list"],
    list: ["list", "enumerate", "show"],
    enumerate: ["enumerate", "enumeration", "list"],
    users: ["users", "user", "accounts"],
    capture: ["capture", "sniff", "pcap"],
    tunnel: ["tunnel", "tunneling", "pivot", "port forward", "proxy"],
    pivot: ["pivot", "pivoting", "tunnel", "proxy"],
    privesc: ["privesc", "privilege escalation"],
    web: ["web", "http"],
  };
  var KIND_GROUP = { tool: "Tools", command: "Commands", flag: "Flags", package: "Kali packages" };
  var KIND_LABEL = { tool: "Tool", command: "Command", flag: "Flag", package: "Package" };
  var KIND_BOOST = { tool: 6, command: 4, flag: 2, page: 0, package: -4 };

  /* ---------- Index ---------- */
  var indexPromise = null;

  function prepare(raw) {
    var pages = raw.pages.map(function (p) {
      return { url: p[0], title: p[1], category: p[2] || "Pages", titleLower: p[1].toLowerCase(),
        external: /^https:\/\//.test(p[0]) };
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
        kind: r[4] || "page",
        extra: r[5] || "",
        extraLower: (r[5] || "").toLowerCase(),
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
      term = term.replace(/^["'`]+|["'`?]+$/g, "");
      if (term && terms.indexOf(term) < 0) terms.push(term);
    });
    var meaningful = terms.filter(function (t) {
      return STOPWORDS.indexOf(t) < 0;
    });
    if (meaningful.length) terms = meaningful;
    var alternatives = terms.map(function (t) {
      return SYNONYMS[t] || [t];
    });
    return { text: value.trim(), phrase: normalized.replace(/^["'`]+|["'`?]+$/g, ""), terms: terms,
      alternatives: alternatives };
  }

  function atWordStart(text, i) {
    return i === 0 || !/[a-z0-9]/.test(text.charAt(i - 1));
  }

  /* Where a term occurs, or -1. Terms of one or two characters ("-l", "id") count
     only at the start of a word, so they do not match inside longer words. */
  function find(text, term) {
    /* A flag ("-l", "-sv", "--script") matches only as a whole token, so -l does not match --localnet. */
    if (term.charAt(0) === "-") {
      for (var j = text.indexOf(term); j >= 0; j = text.indexOf(term, j + 1)) {
        var before = j === 0 ? " " : text.charAt(j - 1);
        var after = text.charAt(j + term.length);
        if (!/[a-z0-9-]/.test(before) && !/[a-z0-9]/.test(after)) return j;
      }
      return -1;
    }
    if (term.length > 2) return text.indexOf(term);
    for (var i = text.indexOf(term); i >= 0; i = text.indexOf(term, i + 1)) {
      if (atWordStart(text, i)) return i;
    }
    return -1;
  }

  /* Best score of one term (or one of its alternatives) in a record; 0 when absent. */
  function termScore(record, alternatives) {
    var best = 0;
    alternatives.forEach(function (term, k) {
      var weight = k === 0 ? 1 : 0.6;
      var inTitle = find(record.titleLower, term);
      var inPage = find(record.page.titleLower, term);
      var inText = find(record.textLower, term);
      var inExtra = record.kind === "command" || record.kind === "tool" ? find(record.extraLower, term) : -1;
      if (inTitle < 0 && inPage < 0 && inText < 0 && inExtra < 0) return;
      var s = 0;
      if (inTitle >= 0) s += atWordStart(record.titleLower, inTitle) ? 15 : 10;
      if (inPage >= 0) s += 5;
      if (inExtra >= 0) s += 6;
      if (inText >= 0) s += atWordStart(record.textLower, inText) ? 2 : 1;
      best = Math.max(best, s * weight);
    });
    return best;
  }

  /* Every term (or an alternative) must appear in the title, the page title, the text or the command. */
  function score(record, query) {
    var total = 0;
    for (var t = 0; t < query.terms.length; t++) {
      var s = termScore(record, query.alternatives[t]);
      if (!s) return 0;
      total += s;
    }
    var term0 = query.terms[0];
    /* A flag typed exactly ("-sV", "--script") or a tool's exact name goes to the top. */
    if (record.kind === "flag" && term0.charAt(0) === "-" &&
        record.titleLower.split(/[\s,\/|]+/).indexOf(term0) >= 0) total += 40;
    if (record.kind === "tool" && record.titleLower === term0) total += 40;
    if (record.kind === "command" && query.terms.length > 1 && record.extraLower.indexOf(query.phrase) >= 0) {
      total += 25;
    }
    total += KIND_BOOST[record.kind] || 0;
    if (query.terms.length > 1) {
      if (record.titleLower.indexOf(query.phrase) >= 0) total += 15;
      else if (record.textLower.indexOf(query.phrase) >= 0) total += 15;
    }
    if (record.titleLower === query.phrase) total += 20;
    return total;
  }

  function search(index, value, limit, kind) {
    var query = parseQuery(value);
    var hits = [];
    if (query.terms.length) {
      index.records.forEach(function (record) {
        if (kind && record.kind !== kind) return;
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
      var name = KIND_GROUP[hit.record.kind] || hit.record.page.category;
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
    if (record.page.external) return record.page.url;
    return OSR.root + record.page.url + (record.anchor ? "#" + record.anchor : "");
  }

  /* ---------- Recent searches (this browser only) ---------- */
  function recentSearches() {
    try {
      var list = JSON.parse(window.localStorage.getItem(RECENT_KEY));
      return Array.isArray(list) ? list.filter(function (x) { return typeof x === "string"; }) : [];
    } catch (e) {
      return [];
    }
  }

  function rememberSearch(value) {
    var q = value.trim();
    if (!q) return;
    var list = recentSearches().filter(function (x) {
      return x.toLowerCase() !== q.toLowerCase();
    });
    list.unshift(q);
    try {
      window.localStorage.setItem(RECENT_KEY, JSON.stringify(list.slice(0, RECENT_MAX)));
    } catch (e) {
      /* Storage unavailable: nothing is remembered. */
    }
  }

  function forgetSearches() {
    try {
      window.localStorage.removeItem(RECENT_KEY);
    } catch (e) {
      /* Nothing stored. */
    }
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
    if (KIND_LABEL[record.kind]) title.appendChild(el("span", "search-kind search-kind-" + record.kind,
      KIND_LABEL[record.kind]));
    var name = el(record.kind === "flag" ? "code" : "span", "search-result-name");
    name.appendChild(highlight(record.title, terms));
    title.appendChild(name);
    node.appendChild(title);
    if (record.kind === "flag" || record.kind === "package") {
      if (record.extra) node.appendChild(el("span", "search-result-page", record.extra));
    } else if (record.anchor) {
      node.appendChild(el("span", "search-result-page", record.page.title));
    }
    if (record.kind === "command") {
      var code = el("code", "search-result-code");
      code.appendChild(highlight(record.extra, terms));
      node.appendChild(code);
      return;
    }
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
    var recent = recentSearches();
    if (recent.length) {
      var past = el("span", "search-suggestions search-recent");
      past.appendChild(el("span", null, "Recent"));
      recent.forEach(function (word) {
        var b = el("button", "search-suggestion", word);
        b.type = "button";
        b.addEventListener("click", function () {
          onPick(word);
        });
        past.appendChild(b);
      });
      var clearButton = el("button", "search-suggestion search-clear-recent", "Clear");
      clearButton.type = "button";
      clearButton.setAttribute("aria-label", "Clear recent searches");
      clearButton.addEventListener("click", function () {
        forgetSearches();
        past.parentNode.removeChild(past);
        OSR.announce("Recent searches cleared.");
      });
      past.appendChild(clearButton);
      status.appendChild(past);
    }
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
      document.createTextNode(". Check the spelling, use fewer words, or search for a tool name, a flag such as " +
        "-sV, or a task such as \u201clist smb shares\u201d.")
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
      rememberSearch(input.value);
      if (/^https:\/\//.test(option.getAttribute("href"))) {
        window.open(option.href, "_blank", "noopener");
        return;
      }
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
    var kindSelect = el("select", "search-kind-filter");
    kindSelect.setAttribute("aria-label", "Show results of one kind");
    [["", "All results"], ["tool", "Tools"], ["command", "Commands"], ["flag", "Flags"], ["page", "Pages"],
      ["package", "Kali packages"]].forEach(function (pair) {
      var o = el("option", null, pair[1]);
      o.value = pair[0];
      kindSelect.appendChild(o);
    });
    kindSelect.value = new URLSearchParams(window.location.search).get("kind") || "";
    form.appendChild(kindSelect);

    function setUrl(value) {
      try {
        var url = new URL(window.location.href);
        if (value) url.searchParams.set("q", value);
        else url.searchParams.delete("q");
        if (kindSelect.value) url.searchParams.set("kind", kindSelect.value);
        else url.searchParams.delete("kind");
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
          if (hit.record.page.external) {
            link.rel = "noopener noreferrer";
            link.className += " external";
          }
          fillResult(link, hit.record, result.query.terms, "span");
          item.appendChild(link);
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
          var result = search(index, value, LIMIT_PAGE, kindSelect.value);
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
      rememberSearch(input.value);
      run();
    });
    input.addEventListener("input", function () {
      window.clearTimeout(timer);
      timer = window.setTimeout(run, 150);
    });
    kindSelect.addEventListener("change", run);
    /* Remember a query once it is used: submitted, or a result opened from it. */
    results.addEventListener("click", function (event) {
      if (event.target.closest("a")) rememberSearch(input.value);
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
