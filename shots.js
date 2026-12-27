/* Screenshot lightbox.
   Click any screenshot in a .shots grid to open it at full size over the page;
   click it again, click the backdrop, or press Escape to close. One overlay is
   built the first time it is needed and reused after that. */
(function () {
  "use strict";

  var grids = [].slice.call(document.querySelectorAll(".shots"));
  if (!grids.length) return;

  var box = null;
  var img = null;
  var cap = null;
  var lastFocus = null;

  function close() {
    if (!box || box.hidden) return;
    box.hidden = true;
    img.removeAttribute("src");
    cap.textContent = "";
    if (lastFocus && lastFocus.focus) {
      try { lastFocus.focus(); } catch (e) {}
    }
  }

  function build() {
    box = document.createElement("div");
    box.className = "lightbox";
    box.hidden = true;
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.setAttribute("aria-label", "Screenshot, full size");
    img = document.createElement("img");
    img.className = "lightbox-img";
    img.alt = "";
    cap = document.createElement("p");
    cap.className = "lightbox-cap";
    box.appendChild(img);
    box.appendChild(cap);
    box.addEventListener("click", close);
    document.body.appendChild(box);
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" || e.key === "Esc") close();
    });
  }

  function open(source) {
    if (!box) build();
    var fig = source.closest("figure");
    var text = fig ? fig.querySelector("figcaption") : null;
    lastFocus = source;
    img.src = source.currentSrc || source.src;
    img.alt = source.alt || "";
    cap.textContent = text ? text.textContent : "";
    box.hidden = false;
  }

  grids.forEach(function (grid) {
    grid.addEventListener("click", function (e) {
      var node = e.target;
      if (node && node.tagName === "IMG") {
        e.preventDefault();
        open(node);
      }
    });
  });
})();
