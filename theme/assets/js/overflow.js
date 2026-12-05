/* Code blocks and tables that scroll sideways must be reachable by keyboard, so the
   HTML gives them tabindex="0". Where nothing overflows, take them out of the tab order. */
(function () {
  "use strict";

  var boxes = document.querySelectorAll("pre.code, .table-wrap");
  if (!boxes.length) return;
  var pending = false;

  function update() {
    pending = false;
    Array.prototype.forEach.call(boxes, function (box) {
      if (box.scrollWidth > box.clientWidth + 1) box.setAttribute("tabindex", "0");
      else if (document.activeElement !== box) box.removeAttribute("tabindex");
    });
  }

  window.addEventListener("resize", function () {
    if (pending) return;
    pending = true;
    window.requestAnimationFrame(update);
  });
  update();
})();
