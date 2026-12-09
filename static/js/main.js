/* HomeGirls KE: small progressive enhancements. Everything works without JS. */
(function () {
  "use strict";

  // Fade-in cards as they scroll into view.
  var targets = document.querySelectorAll(".card, .pathway-card, .info-card, .month-card");
  if ("IntersectionObserver" in window && targets.length) {
    targets.forEach(function (el) { el.classList.add("reveal"); });
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { entry.target.classList.add("is-visible"); io.unobserve(entry.target); }
      });
    }, { threshold: 0.1 });
    targets.forEach(function (el) { io.observe(el); });
  }

  // Close the mobile menu after tapping a link.
  var nav = document.getElementById("mainNav");
  if (nav && window.bootstrap) {
    nav.querySelectorAll(".nav-link, .btn").forEach(function (link) {
      link.addEventListener("click", function () {
        var c = bootstrap.Collapse.getInstance(nav);
        if (c && nav.classList.contains("show")) { c.hide(); }
      });
    });
  }
})();
