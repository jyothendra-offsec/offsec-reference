/* Copy buttons on code blocks. They copy exactly what the block shows. */
(function () {
  "use strict";

  var OSR = window.OSR;
  var RESET_AFTER_MS = 2000;

  function legacyCopy(text) {
    return new Promise(function (resolve, reject) {
      var previous = document.activeElement;
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.top = "0";
      area.style.left = "-9999px";
      document.body.appendChild(area);
      area.select();
      var ok = false;
      try {
        ok = document.execCommand("copy");
      } catch (e) {
        ok = false;
      }
      document.body.removeChild(area);
      if (previous && previous.focus) previous.focus({ preventScroll: true });
      if (ok) resolve();
      else reject(new Error("copy failed"));
    });
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).catch(function () {
        return legacyCopy(text);
      });
    }
    return legacyCopy(text);
  }

  function showResult(button, ok) {
    window.clearTimeout(button.osrTimer);
    button.textContent = ok ? "Copied" : "Failed";
    button.classList.toggle("is-copied", ok);
    button.classList.toggle("is-failed", !ok);
    OSR.announce(ok ? "Code copied to the clipboard." : "Copy failed. Select the code and copy it by hand.");
    button.osrTimer = window.setTimeout(function () {
      button.textContent = "Copy";
      button.classList.remove("is-copied", "is-failed");
    }, RESET_AFTER_MS);
  }

  Array.prototype.forEach.call(document.querySelectorAll(".code-copy"), function (button) {
    var block = button.closest(".code-block");
    var code = block && block.querySelector("pre code");
    if (!code) return;
    button.hidden = false;
    button.addEventListener("click", function () {
      copyText(code.textContent.replace(/\n$/, "")).then(
        function () {
          showResult(button, true);
        },
        function () {
          showResult(button, false);
        }
      );
    });
  });
})();
