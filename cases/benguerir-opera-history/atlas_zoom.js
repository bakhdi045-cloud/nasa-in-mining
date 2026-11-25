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

// Frise des étés : remplace la liste « Période » (gardée cachée comme source de vérité de l’atlas archivé).
// Souris : cliquer un été. Clavier : ← → été précédent ou suivant, Début / Fin, Espace pour la lecture automatique.
// Changer d’été conserve la carte choisie (variation, persistance ou qualité) ; la carte, sa légende, les dates
// et le tableau des zones sont redessinés par le code archivé à partir du même été.
(() => {
  "use strict";
  const period = document.getElementById("period");
  const metric = document.getElementById("metric");
  const source = document.getElementById("atlas-data");
  if (!period || !metric || !source) return;
  const data = JSON.parse(source.textContent);
  const summers = Array.from(period.options).map(o => o.value).filter(v => v !== "all" && data.years[v]).sort();
  if (summers.length < 2) return;
  const dayFmt0 = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "long", timeZone: "UTC" });
  const dayFmt = { format: d => dayFmt0.format(d).replace(/^1 /, "1er ") };
  const describe = y => {
    const d = data.years[y].dates;
    return `Été ${y} · ${dayFmt.format(new Date(d[0]))} → ${dayFmt.format(new Date(d[d.length - 1]))}, ${d.length} dates`;
  };

  const css = document.createElement("style");
  css.textContent = `
    .atlas-frise { margin: 0 0 1rem; padding: .8rem 1rem .6rem; border: 1px solid #c1caca; border-radius: .35rem; background: #fff; }
    .atlas-frise__head { display: flex; justify-content: space-between; align-items: flex-end; flex-wrap: wrap; gap: .5rem 1rem; }
    .atlas-frise__now { display: grid; }
    .atlas-frise__now small { color: #495862; }
    .atlas-frise__now output { font-size: 1.15rem; font-weight: 700; }
    .atlas-frise__buttons { display: flex; flex-wrap: wrap; gap: .4rem; }
    .atlas-frise button { font: inherit; min-height: 2.5rem; padding: .3rem .7rem; border: 1px solid #6e7c83; border-radius: .3rem; background: #fff; color: #202b37; cursor: pointer; }
    .atlas-frise button:disabled { opacity: .45; cursor: default; }
    .atlas-frise button[aria-pressed="true"] { background: #154f72; border-color: #154f72; color: #fff; }
    .atlas-frise__track { display: grid; grid-template-columns: repeat(${summers.length}, minmax(0, 1fr)); gap: .35rem; margin-top: .7rem; padding: .3rem; border-radius: .3rem; cursor: pointer; }
    .atlas-frise__track:focus-visible { outline: 3px solid #f0a400; outline-offset: 2px; }
    .atlas-frise__mark { display: grid; place-items: center; min-height: 2.2rem; border: 1px solid #c1caca; border-radius: .3rem; background: #eef2f1; color: #202b37; font-variant-numeric: tabular-nums; user-select: none; }
    .atlas-frise__mark:hover { border-color: #202b37; }
    .atlas-frise__mark.is-active { background: #154f72; border-color: #154f72; color: #fff; font-weight: 700; }
    .atlas-frise__help { margin: .35rem 0 0; color: #495862; font-size: .82rem; }
  `;
  document.head.append(css);

  const box = document.createElement("div");
  box.className = "atlas-frise";
  box.innerHTML = `
    <div class="atlas-frise__head">
      <div class="atlas-frise__now"><small>Période affichée</small><output id="atlas-frise-value" aria-live="polite"></output></div>
      <div class="atlas-frise__buttons" role="group" aria-label="Parcourir les étés">
        <button type="button" data-step="-1">Été précédent</button>
        <button type="button" data-play aria-pressed="false">Lecture automatique</button>
        <button type="button" data-step="1">Été suivant</button>
        <button type="button" data-all aria-pressed="false">Comparaison 2020–2025</button>
      </div>
    </div>
    <div class="atlas-frise__track" role="slider" tabindex="0" aria-label="Été affiché" aria-valuemin="1" aria-valuemax="${summers.length}" aria-describedby="atlas-frise-help"></div>
    <p class="atlas-frise__help" id="atlas-frise-help">Cliquer un été, ou utiliser les flèches ← → ; Espace lance ou arrête la lecture automatique. La carte choisie est conservée d’un été à l’autre.</p>`;
  const label = period.closest("label");
  label.hidden = true;
  label.parentElement.before(box);
  const track = box.querySelector(".atlas-frise__track");
  const value = box.querySelector("output");
  const play = box.querySelector("[data-play]");
  const all = box.querySelector("[data-all]");
  const [prev, next] = box.querySelectorAll("[data-step]");
  let timer = null;
  // the summers are drawn inside the single slider control; a click is read from the summer under the pointer
  const marks = summers.map(y => {
    const b = document.createElement("span");
    b.className = "atlas-frise__mark";
    b.setAttribute("aria-hidden", "true");
    b.textContent = y;
    b.dataset.id = y;
    b.title = describe(y);
    track.append(b);
    return b;
  });
  track.addEventListener("click", event => {
    const mark = event.target.closest("[data-id]");
    if (!mark) return;
    stop();
    choose(mark.dataset.id);
    track.focus();
  });
  let lastSummer = summers.includes(period.value) ? period.value : summers[summers.length - 1];

  function choose(v) {
    if (v === period.value) return;
    const keep = metric.value;
    period.value = v;
    period.dispatchEvent(new Event("change"));          // the archived code rebuilds the map list and redraws
    if (Array.from(metric.options).some(o => o.value === keep) && metric.value !== keep) {
      metric.value = keep;
      metric.dispatchEvent(new Event("change"));
    }
  }
  function sync() {
    const isAll = period.value === "all";
    if (!isAll) lastSummer = period.value;
    const i = summers.indexOf(lastSummer);
    marks.forEach((m, k) => m.classList.toggle("is-active", !isAll && k === i));
    all.setAttribute("aria-pressed", String(isAll));
    value.textContent = isAll ? "Comparaison 2020–2025 (écart et récurrence)" : describe(lastSummer);
    track.setAttribute("aria-valuenow", String(i + 1));
    track.dataset.value = period.value;
    track.setAttribute("aria-valuetext", isAll ? "Comparaison 2020–2025" : `${describe(lastSummer)} (${i + 1} sur ${summers.length})`);
    prev.disabled = !isAll && i <= 0;
    next.disabled = !isAll && i >= summers.length - 1;
  }
  function step(delta) {
    const i = summers.indexOf(lastSummer);
    choose(period.value === "all" ? lastSummer : summers[Math.min(summers.length - 1, Math.max(0, i + delta))]);
  }
  function stop() {
    if (timer) clearInterval(timer);
    timer = null;
    play.setAttribute("aria-pressed", "false");
    play.textContent = "Lecture automatique";
    value.setAttribute("aria-live", "polite");
  }
  function togglePlay() {
    if (timer) { stop(); return; }
    if (period.value === "all" || summers.indexOf(lastSummer) === summers.length - 1) choose(summers[0]);
    play.setAttribute("aria-pressed", "true");
    play.textContent = "Pause";
    value.setAttribute("aria-live", "off");
    timer = setInterval(() => {
      const i = summers.indexOf(lastSummer);
      if (i >= summers.length - 1) { stop(); return; }
      choose(summers[i + 1]);
    }, 2200);
  }
  prev.addEventListener("click", () => { stop(); step(-1); });
  next.addEventListener("click", () => { stop(); step(1); });
  play.addEventListener("click", togglePlay);
  all.addEventListener("click", () => { stop(); choose(period.value === "all" ? lastSummer : "all"); });
  track.addEventListener("keydown", event => {
    if (event.key === " ") { event.preventDefault(); togglePlay(); return; }
    const keys = { ArrowRight: () => step(1), ArrowLeft: () => step(-1), Home: () => choose(summers[0]), End: () => choose(summers[summers.length - 1]) };
    if (!keys[event.key]) return;
    event.preventDefault();
    stop();
    keys[event.key]();
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
  period.addEventListener("change", sync);
  sync();
})();
