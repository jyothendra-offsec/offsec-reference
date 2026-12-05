/* "On this page": highlights the section in view, and folds away on narrow screens. */
(function () {
  "use strict";

  var OSR = window.OSR;
  var toc = document.getElementById("osr-toc");
  if (!toc) return;

  var list = toc.querySelector(".toc-list");
  var title = toc.querySelector(".toc-title");
  var scroller = toc.closest(".doc-toc") || toc;
  var header = document.querySelector(".site-header");
  var wide = window.matchMedia("(min-width: 1280px)");

  /* ---------- Fold below 1280px, where the list sits above the content ---------- */
  var label = title.textContent.trim();
  var expanded = false;
  list.id = list.id || "osr-toc-list";
  var button = document.createElement("button");
  button.type = "button";
  button.className = "toc-toggle";
  button.setAttribute("aria-controls", list.id);
  var buttonLabel = document.createElement("span");
  buttonLabel.textContent = label;
  button.appendChild(buttonLabel);
  button.appendChild(OSR.chevron());
  button.addEventListener("click", function () {
    expanded = !expanded;
    applyMode();
  });

  function applyMode() {
    if (wide.matches) {
      title.textContent = label;
      list.hidden = false;
    } else {
      if (button.parentNode !== title) {
        title.textContent = "";
        title.appendChild(button);
      }
      button.setAttribute("aria-expanded", String(expanded));
      list.hidden = !expanded;
    }
  }
  wide.addEventListener("change", applyMode);
  applyMode();

  /* ---------- Section in view ---------- */
  var entries = [];
  Array.prototype.forEach.call(list.querySelectorAll("a"), function (link) {
    var target = document.getElementById(link.getAttribute("href").slice(1));
    if (target) entries.push({ link: link, target: target });
  });
  if (!entries.length) return;

  var active = null;
  var pending = false;

  function keepVisible(link) {
    if (!wide.matches || scroller.scrollHeight <= scroller.clientHeight) return;
    var top = link.offsetTop;
    var bottom = top + link.offsetHeight;
    if (top < scroller.scrollTop) scroller.scrollTop = top - 16;
    else if (bottom > scroller.scrollTop + scroller.clientHeight) {
      scroller.scrollTop = bottom - scroller.clientHeight + 16;
    }
  }

  function setActive(entry) {
    if (entry === active) return;
    if (active) {
      active.link.classList.remove("is-active");
      active.link.removeAttribute("aria-current");
    }
    active = entry;
    if (entry) {
      entry.link.classList.add("is-active");
      entry.link.setAttribute("aria-current", "location");
      keepVisible(entry.link);
    }
  }

  function update() {
    pending = false;
    var line = (header ? header.offsetHeight : 0) + 32;
    var current = null;
    for (var i = 0; i < entries.length; i++) {
      if (entries[i].target.getBoundingClientRect().top - line > 0) break;
      current = entries[i];
    }
    var doc = document.documentElement;
    if (current && window.innerHeight + window.scrollY >= doc.scrollHeight - 2) {
      current = entries[entries.length - 1];
    }
    setActive(current);
  }

  function schedule() {
    if (pending) return;
    pending = true;
    window.requestAnimationFrame(update);
  }

  window.addEventListener("scroll", schedule, { passive: true });
  window.addEventListener("resize", schedule);
  update();
})();
