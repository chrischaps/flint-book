// Diagrams in the book are Mermaid, written in the page as a ```mermaid block.
//
// mdBook renders such a block as <pre><code class="language-mermaid">, so with
// no preprocessor the page builds with plain `mdbook build`, and with scripts
// off (or in the Markdown itself, on GitHub or in an agent's context) the
// reader still has the diagram's source, which is written to be read.
// This script draws each block in the book's colours and redraws them when
// the reader changes mdBook's theme.
//
// A node's role is a class in the diagram's source (`class render kernel`);
// theme/css/custom.css colours the roles: kernel, pkg, host, file, gpu, you.
(function () {
    "use strict";
    if (typeof mermaid === "undefined") return;

    var LIGHT_THEMES = ["light", "rust"];
    var FONT =
        '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Oxygen, Ubuntu, Cantarell, sans-serif';

    function isLight() {
        var cl = document.documentElement.classList;
        return LIGHT_THEMES.some(function (t) { return cl.contains(t); });
    }

    function variables(light) {
        return light
            ? {
                  background: "#ffffff",
                  primaryColor: "#f7f3ee",
                  primaryTextColor: "#2a2a2a",
                  primaryBorderColor: "#b9691c",
                  secondaryColor: "#f0f0f0",
                  tertiaryColor: "#fafafa",
                  lineColor: "#777777",
                  textColor: "#2a2a2a",
                  clusterBkg: "#fbfaf8",
                  clusterBorder: "#d6cfc6",
                  edgeLabelBackground: "#ffffff",
                  titleColor: "#7a4a14",
                  noteBkgColor: "#fff6e9",
                  noteTextColor: "#2a2a2a",
                  noteBorderColor: "#b9691c",
                  actorBkg: "#f7f3ee",
                  actorBorder: "#b9691c",
                  actorTextColor: "#2a2a2a",
                  actorLineColor: "#aaaaaa",
                  signalColor: "#555555",
                  signalTextColor: "#2a2a2a",
                  labelBoxBkgColor: "#f7f3ee",
                  labelBoxBorderColor: "#b9691c",
                  labelTextColor: "#2a2a2a",
                  loopTextColor: "#7a4a14",
                  activationBkgColor: "#f3e3d0",
                  activationBorderColor: "#b9691c",
                  sequenceNumberColor: "#ffffff",
                  fontFamily: FONT,
                  fontSize: "15px",
              }
            : {
                  background: "#1a1a1a",
                  primaryColor: "#262321",
                  primaryTextColor: "#e8e8e8",
                  primaryBorderColor: "#E8913A",
                  secondaryColor: "#222222",
                  tertiaryColor: "#1e1e1e",
                  lineColor: "#8c8c8c",
                  textColor: "#d4d4d4",
                  clusterBkg: "#1d1d1d",
                  clusterBorder: "#3a3a3a",
                  edgeLabelBackground: "#1a1a1a",
                  titleColor: "#F0A050",
                  noteBkgColor: "#2b2218",
                  noteTextColor: "#e8e8e8",
                  noteBorderColor: "#C47830",
                  actorBkg: "#262321",
                  actorBorder: "#E8913A",
                  actorTextColor: "#e8e8e8",
                  actorLineColor: "#555555",
                  signalColor: "#aaaaaa",
                  signalTextColor: "#d4d4d4",
                  labelBoxBkgColor: "#262321",
                  labelBoxBorderColor: "#C47830",
                  labelTextColor: "#e8e8e8",
                  loopTextColor: "#F0A050",
                  activationBkgColor: "#3a2c1c",
                  activationBorderColor: "#E8913A",
                  sequenceNumberColor: "#141414",
                  fontFamily: FONT,
                  fontSize: "15px",
              };
    }

    // Each block's source is kept, so a theme change can draw it again.
    function collect() {
        var blocks = document.querySelectorAll("pre > code.language-mermaid");
        Array.prototype.forEach.call(blocks, function (code) {
            var pre = code.parentElement;
            var figure = document.createElement("div");
            figure.className = "flint-diagram";
            figure.setAttribute("data-source", code.textContent);
            pre.parentElement.replaceChild(figure, pre);
        });
    }

    // A diagram wider than the page's column is shrunk to fit, and its text
    // with it. Such a diagram opens at its drawn size over the page on a click
    // (or Enter), and closes on another click or Escape.
    function naturalWidth(svg) {
        return svg ? parseFloat(svg.style.maxWidth) || 0 : 0;
    }

    function markZoomable(figure) {
        var svg = figure.querySelector("svg");
        var shrunk = svg && naturalWidth(svg) > svg.getBoundingClientRect().width + 1;
        figure.classList.toggle("flint-diagram-zoomable", !!shrunk);
        if (shrunk) {
            figure.setAttribute("tabindex", "0");
            figure.setAttribute("role", "button");
            figure.setAttribute("aria-label", "Diagram. Press Enter to show it larger.");
            figure.setAttribute("title", "Click to enlarge");
        } else {
            ["tabindex", "role", "aria-label", "title"].forEach(function (a) { figure.removeAttribute(a); });
        }
    }

    function setZoom(figure, on) {
        var svg = figure.querySelector("svg");
        if (!svg) return;
        figure.classList.toggle("flint-diagram-zoomed", on);
        svg.style.width = on ? naturalWidth(svg) + "px" : "";
        figure.setAttribute("title", on ? "Click to close" : "Click to enlarge");
    }

    function toggleZoom(figure) {
        if (!figure.classList.contains("flint-diagram-zoomable")) return;
        setZoom(figure, !figure.classList.contains("flint-diagram-zoomed"));
    }

    function listenForZoom() {
        document.addEventListener("click", function (e) {
            var figure = e.target.closest && e.target.closest(".flint-diagram");
            if (figure) toggleZoom(figure);
        });
        document.addEventListener("keydown", function (e) {
            var open = document.querySelector(".flint-diagram-zoomed");
            var focused = document.activeElement;
            if (e.key === "Escape" && open) {
                setZoom(open, false);
            } else if (e.key === "Enter" && focused && focused.classList.contains("flint-diagram")) {
                toggleZoom(focused);
            }
        });
    }

    var drawn = 0;
    function draw() {
        var light = isLight();
        mermaid.initialize({
            startOnLoad: false,
            securityLevel: "strict",
            theme: "base",
            themeVariables: variables(light),
            // wrappingWidth: Mermaid breaks a label line past this many pixels (200 by
            // default, which stacks a sentence into a tall, narrow box). Pages break
            // their own lines with <br/>.
            flowchart: { curve: "basis", htmlLabels: true, padding: 14, nodeSpacing: 36, rankSpacing: 46, wrappingWidth: 440 },
            sequence: { mirrorActors: false, messageMargin: 34, boxMargin: 8, useMaxWidth: true, actorMargin: 30, width: 132 },
        });
        var figures = document.querySelectorAll(".flint-diagram");
        Array.prototype.forEach.call(figures, function (figure) {
            var source = figure.getAttribute("data-source");
            var id = "flint-diagram-" + drawn++;
            mermaid
                .render(id, source)
                .then(function (out) {
                    figure.innerHTML = out.svg;
                    figure.classList.remove("flint-diagram-failed");
                    markZoomable(figure);
                })
                .catch(function (err) {
                    // A diagram that doesn't parse is shown as its source, as it
                    // would be with scripts off, and named in the console.
                    figure.classList.add("flint-diagram-failed");
                    figure.innerHTML = "";
                    var pre = document.createElement("pre");
                    pre.textContent = source;
                    figure.appendChild(pre);
                    console.error("flint-diagrams: " + id + " did not render:", err);
                    var stray = document.getElementById("d" + id);
                    if (stray) stray.remove();
                });
        });
    }

    function start() {
        collect();
        if (!document.querySelector(".flint-diagram")) return;
        draw();
        listenForZoom();
        var light = isLight();
        new MutationObserver(function () {
            if (isLight() !== light) {
                light = isLight();
                draw();
            }
        }).observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", start);
    } else {
        start();
    }
})();
