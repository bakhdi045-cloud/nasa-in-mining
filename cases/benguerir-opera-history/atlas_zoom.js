(() => {
  "use strict";
  const opticalLink = document.createElement("a");
  opticalLink.href = location.protocol === "file:" ? "optique/index.html" : "/optique";
  opticalLink.textContent = "Images optiques de Benguerir";
  const opticalNav = document.createElement("p");
  opticalNav.append(opticalLink);
  document.querySelector("header").append(opticalNav);
  function ouvrirEteDuRapport() {
    const annee = new URLSearchParams(location.hash.slice(1)).get("ete");
    const periode = document.getElementById("period");
    if (!Array.from(periode.options).some(option => option.value === annee && annee !== "all")) return;
    periode.value = annee;
    periode.dispatchEvent(new Event("change"));
    const carte = document.getElementById("metric");
    carte.value = "persistence";
    carte.dispatchEvent(new Event("change"));
  }
  ouvrirEteDuRapport();
  window.addEventListener("hashchange", ouvrirEteDuRapport);
  const map = document.getElementById("map");
  const viewport = document.createElement("div");
  viewport.className = "map-viewport";
  viewport.tabIndex = 0;
  viewport.setAttribute("role", "region");
  viewport.setAttribute("aria-label", "Carte interactive");
  viewport.setAttribute("aria-describedby", "map-zoom-help");
  map.replaceWith(viewport);
  viewport.append(map);
  map.draggable = false;

  const toolbar = document.createElement("div");
  toolbar.className = "map-zoom-toolbar";
  toolbar.setAttribute("role", "group");
  toolbar.setAttribute("aria-label", "Zoom de la carte");
  viewport.before(toolbar);
  const level = document.createElement("output");
  level.setAttribute("aria-label", "Niveau de zoom");
  const help = document.createElement("small");
  help.id = "map-zoom-help";
  help.textContent = "Molette pour zoomer, glisser pour déplacer la carte. Au clavier : +, − et flèches.";
  viewport.after(help);

  const styles = document.createElement("style");
  styles.textContent = `
    .map-viewport { position: relative; overflow: hidden; height: min(62vh, 38rem); min-height: 14rem; background: #f4f5f3; }
    .map-viewport:focus-visible { outline: 2px solid #154f72; outline-offset: 2px; }
    .map-viewport.zoomed { cursor: grab; }
    .map-viewport.dragging { cursor: grabbing; }
    .map-viewport img { position: absolute; inset: 0 auto auto 0; width: auto; max-width: none; max-height: none; object-fit: fill; transform-origin: top left; user-select: none; pointer-events: none; }
    .map-zoom-toolbar { display: flex; align-items: center; flex-wrap: wrap; gap: .4rem; margin: 0 0 .45rem; }
    .map-zoom-toolbar button { font: inherit; min-height: 2.75rem; min-width: 2.75rem; padding: .35rem .55rem; border: 1px solid #6e7c83; border-radius: .3rem; background: #fff; color: #202b37; cursor: pointer; }
    .map-zoom-toolbar button:disabled { opacity: .45; cursor: default; }
    .map-zoom-toolbar output { margin-inline-start: .35rem; font-variant-numeric: tabular-nums; }
    #map-zoom-help { display: block; margin-top: .4rem; }
  `;
  document.head.append(styles);

  const maxZoom = 8;
  let zoom = 1;
  let width = 0;
  let height = 0;
  let x = 0;
  let y = 0;
  let drag = null;

  function addButton(text, label, action) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = text;
    button.setAttribute("aria-label", label);
    button.addEventListener("click", action);
    toolbar.append(button);
    return button;
  }

  const minus = addButton("−", "Dézoomer", () => changeZoom(zoom / 1.5));
  const plus = addButton("+", "Zoomer", () => changeZoom(zoom * 1.5));
  addButton("Recentrer", "Réinitialiser le zoom", () => changeZoom(1));
  toolbar.append(level);

  function bounded(position, available, extent) {
    return extent <= available ? (available - extent) / 2 : Math.min(0, Math.max(available - extent, position));
  }

  function draw() {
    x = bounded(x, viewport.clientWidth, width * zoom);
    y = bounded(y, viewport.clientHeight, height * zoom);
    map.style.transform = `translate(${x}px, ${y}px) scale(${zoom})`;
    viewport.classList.toggle("zoomed", zoom > 1);
    minus.disabled = zoom <= 1;
    plus.disabled = zoom >= maxZoom;
    level.textContent = Math.round(zoom * 100) + " %";
  }

  function fit() {
    if (!map.naturalWidth || !map.naturalHeight || !viewport.clientWidth) return;
    const centerX = viewport.clientWidth / 2;
    const centerY = viewport.clientHeight / 2;
    const relativeX = width ? (centerX - x) / (width * zoom) : 0.5;
    const relativeY = height ? (centerY - y) / (height * zoom) : 0.5;
    const scale = Math.min(viewport.clientWidth / map.naturalWidth, viewport.clientHeight / map.naturalHeight);
    width = map.naturalWidth * scale;
    height = map.naturalHeight * scale;
    map.style.width = width + "px";
    map.style.height = height + "px";
    x = centerX - relativeX * width * zoom;
    y = centerY - relativeY * height * zoom;
    draw();
  }

  function changeZoom(value, atX = viewport.clientWidth / 2, atY = viewport.clientHeight / 2) {
    const next = Math.min(maxZoom, Math.max(1, value));
    x = atX - (atX - x) * (next / zoom);
    y = atY - (atY - y) * (next / zoom);
    zoom = next;
    draw();
  }

  function localPoint(event) {
    const rect = viewport.getBoundingClientRect();
    return { x: event.clientX - rect.left, y: event.clientY - rect.top };
  }

  viewport.addEventListener("wheel", event => {
    if (!event.deltaY || (zoom === 1 && event.deltaY > 0 && !event.ctrlKey)) return;
    event.preventDefault();
    const point = localPoint(event);
    changeZoom(zoom * (event.deltaY < 0 ? 1.2 : 1 / 1.2), point.x, point.y);
  }, { passive: false });

  viewport.addEventListener("pointerdown", event => {
    if (event.pointerType !== "mouse" || event.button !== 0 || zoom === 1 || drag) return;
    drag = { id: event.pointerId, point: localPoint(event) };
    viewport.setPointerCapture(event.pointerId);
    viewport.classList.add("dragging");
  });
  viewport.addEventListener("pointermove", event => {
    if (drag?.id !== event.pointerId) return;
    const current = localPoint(event);
    x += current.x - drag.point.x;
    y += current.y - drag.point.y;
    drag.point = current;
    draw();
  });
  function release(event) {
    if (drag?.id !== event.pointerId) return;
    drag = null;
    viewport.classList.remove("dragging");
  }
  viewport.addEventListener("lostpointercapture", release);
  viewport.addEventListener("pointerup", release);
  viewport.addEventListener("pointercancel", release);

  viewport.addEventListener("keydown", event => {
    const pan = 48;
    switch (event.key) {
      case "+":
      case "=": changeZoom(zoom * 1.5); break;
      case "-":
      case "−": changeZoom(zoom / 1.5); break;
      case "0":
      case "Home": changeZoom(1); break;
      case "ArrowLeft": if (zoom === 1) return; x += pan; draw(); break;
      case "ArrowRight": if (zoom === 1) return; x -= pan; draw(); break;
      case "ArrowUp": if (zoom === 1) return; y += pan; draw(); break;
      case "ArrowDown": if (zoom === 1) return; y -= pan; draw(); break;
      default: return;
    }
    event.preventDefault();
  });
  map.addEventListener("load", fit);
  new ResizeObserver(fit).observe(viewport);
  draw();
  fit();
})();
