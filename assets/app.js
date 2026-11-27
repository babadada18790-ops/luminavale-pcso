/* Luminavale - small progressive-enhancement script.
   No dependencies. The site works with JavaScript disabled. */

(function () {
  "use strict";

  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("site-nav");

  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });

    nav.addEventListener("click", function (event) {
      if (event.target && event.target.tagName === "A" && window.innerWidth < 900) {
        nav.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  var box = document.getElementById("countdown");
  var value = document.getElementById("countdown-value");
  var note = document.getElementById("countdown-note");

  if (!box || !value) {
    return;
  }

  var target = box.getAttribute("data-next");
  var targetMs = target ? Date.parse(target) : NaN;

  function pad(n) {
    return n < 10 ? "0" + n : String(n);
  }

  if (isNaN(targetMs)) {
    value.textContent = "Draw schedule";
    if (note) {
      note.textContent = "Times shown in PHT";
    }
    return;
  }

  function tick() {
    var diff = targetMs - Date.now();

    if (diff <= 0) {
      value.textContent = "Drawing now";
      if (note) {
        note.textContent = "Results appear within minutes of the draw";
      }
      return;
    }

    var hours = Math.floor(diff / 3600000);
    var minutes = Math.floor((diff % 3600000) / 60000);
    var seconds = Math.floor((diff % 60000) / 1000);

    value.textContent = (hours > 0 ? hours + ":" : "") + pad(minutes) + ":" + pad(seconds);

    if (note) {
      note.textContent = hours > 0 ? "hours : minutes : seconds" : "minutes : seconds";
    }

    window.setTimeout(tick, 1000);
  }

  tick();
})();
