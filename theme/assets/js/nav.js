/* Sidebar: collapsible category groups, and the off-canvas drawer below 1024px. */
(function () {
  "use strict";

  var OSR = window.OSR;
  var sidebar = document.getElementById("osr-sidebar");
  if (!sidebar) return;

  /* ---------- Collapsible groups ---------- */
  var STORE_KEY = "osr-nav-open";
  var remembered = OSR.store.get(STORE_KEY) || {};

  Array.prototype.forEach.call(sidebar.querySelectorAll(".nav-group"), function (group) {
    var title = group.querySelector(".nav-group-title");
    var list = group.querySelector(".nav-list");
    if (!title || !list) return;
    var key = list.id;

    var button = document.createElement("button");
    button.type = "button";
    button.className = "nav-toggle";
    button.setAttribute("aria-controls", list.id);
    var label = document.createElement("span");
    label.className = "nav-toggle-label";
    const categoryIcon = document.createElement("span");
    categoryIcon.dataset.lucide = title.dataset.sectionIcon;
    categoryIcon.className = "nav-section-icon";
    categoryIcon.setAttribute("aria-hidden", "true");
    label.append(categoryIcon, title.textContent.trim());
    button.appendChild(label);
    button.appendChild(OSR.chevron());
    title.textContent = "";
    title.appendChild(button);

    function setOpen(open) {
      button.setAttribute("aria-expanded", String(open));
      list.hidden = !open;
    }

    /* The group holding the current page is always open; others remember their state. */
    setOpen(group.hasAttribute("data-current") || remembered[key] === true);

    button.addEventListener("click", function () {
      var open = button.getAttribute("aria-expanded") !== "true";
      setOpen(open);
      remembered[key] = open;
      OSR.store.set(STORE_KEY, remembered);
    });
  });

  function revealCurrent() {
    var current = sidebar.querySelector('.nav-link[aria-current="page"]');
    if (!current || sidebar.scrollHeight <= sidebar.clientHeight) return;
    var top = current.offsetTop;
    if (top + current.offsetHeight > sidebar.scrollTop + sidebar.clientHeight - 48 || top < sidebar.scrollTop) {
      sidebar.scrollTop = Math.max(0, top - sidebar.clientHeight / 3);
    }
  }

  /* ---------- Drawer (small screens) ---------- */
  var toggle = document.getElementById("osr-nav-toggle");
  var backdrop = document.querySelector(".nav-backdrop");
  var closeButton = sidebar.querySelector(".sidebar-close");
  var wide = window.matchMedia("(min-width: 1024px)");
  var outside = [
    document.querySelector(".site-header"),
    document.getElementById("osr-main"),
    document.querySelector(".site-footer"),
  ].filter(Boolean);

  if (wide.matches) revealCurrent();
  if (!toggle || !backdrop || !closeButton) return;

  toggle.hidden = false;
  closeButton.hidden = false;

  function isOpen() {
    return document.body.classList.contains("nav-is-open");
  }

  function open() {
    if (isOpen()) return;
    document.body.classList.add("nav-is-open");
    toggle.setAttribute("aria-expanded", "true");
    sidebar.setAttribute("role", "dialog");
    sidebar.setAttribute("aria-modal", "true");
    sidebar.setAttribute("aria-label", "Site navigation");
    backdrop.hidden = false;
    outside.forEach(function (el) {
      el.inert = true;
    });
    revealCurrent();
    closeButton.focus();
  }

  function close(restoreFocus) {
    if (!isOpen()) return;
    document.body.classList.remove("nav-is-open");
    toggle.setAttribute("aria-expanded", "false");
    sidebar.removeAttribute("role");
    sidebar.removeAttribute("aria-modal");
    sidebar.removeAttribute("aria-label");
    backdrop.hidden = true;
    outside.forEach(function (el) {
      el.inert = false;
    });
    if (restoreFocus) toggle.focus();
  }

  toggle.addEventListener("click", open);
  Array.prototype.forEach.call(document.querySelectorAll("[data-nav-close]"), function (el) {
    el.addEventListener("click", function () {
      close(true);
    });
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && isOpen()) {
      event.preventDefault();
      close(true);
    }
  });
  wide.addEventListener("change", function () {
    if (wide.matches) {
      close(false);
      revealCurrent();
    }
  });
})();
