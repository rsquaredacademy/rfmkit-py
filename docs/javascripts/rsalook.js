/* rfmkit: small MkDocs-specific behaviours kept outside the vendored
   rsatemplate assets. The 404 page is a standalone rsatemplate layout, so it
   carries its own Theme chip and applies the Material palette itself. */
(function () {
  "use strict";

  function storedIndex() {
    var stored = window.__md_get && window.__md_get("__palette");
    if (stored && typeof stored.index === "number") {
      return stored.index;
    }
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? 1 : 0;
  }

  function applyScheme(index) {
    var scheme = index === 1 ? "slate" : "default";
    document.body.setAttribute("data-md-color-scheme", scheme);
    document.body.setAttribute("data-md-color-primary", "custom");
    document.body.setAttribute("data-md-color-accent", "custom");
  }

  function init404Theme() {
    if (!document.querySelector(".rsa-404-header")) {
      return;
    }
    applyScheme(storedIndex());
  }

  function togglePalette() {
    var inputs = document.querySelectorAll('input[name="__palette"]');
    if (inputs.length) {
      var current = -1;
      Array.prototype.forEach.call(inputs, function (input, index) {
        if (input.checked) {
          current = index;
        }
      });
      var next = inputs[(current + 1) % inputs.length];
      next.click();
      if (!next.checked) {
        next.checked = true;
        next.dispatchEvent(new Event("change", { bubbles: true }));
      }
      return;
    }
    var index = document.body.getAttribute("data-md-color-scheme") === "slate" ? 0 : 1;
    applyScheme(index);
    if (window.__md_set) {
      window.__md_set("__palette", { index: index });
    }
  }

  document.addEventListener("click", function (event) {
    var trigger = event.target.closest("[data-rsa-md-theme-toggle]");
    if (!trigger) {
      return;
    }
    event.preventDefault();
    togglePalette();
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init404Theme);
  } else {
    init404Theme();
  }
})();
