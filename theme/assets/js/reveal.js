/* Scroll-triggered reveals for major sections and grid tiles. Pure CSS state
   toggle via IntersectionObserver; no layout is driven by JS, so content is
   already correct and readable if this script never runs. */
(function () {
  "use strict";

  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var targets = document.querySelectorAll(".reveal");
  if (!targets.length) return;

  if (reduceMotion || typeof IntersectionObserver !== "function") {
    targets.forEach(function (el) { el.classList.add("is-revealed"); });
    return;
  }

  var observer = new IntersectionObserver(
    function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-revealed");
        observer.unobserve(entry.target);
      });
    },
    { rootMargin: "0px 0px -10% 0px", threshold: 0.05 }
  );

  targets.forEach(function (el, index) {
    /* Small, capped stagger within each group of siblings already in view. */
    el.style.setProperty("--reveal-delay", Math.min(index % 6, 5) * 40 + "ms");
    observer.observe(el);
  });
})();
