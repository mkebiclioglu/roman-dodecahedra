/* Roman dodecahedra map. Data is built by scripts/build_site.py into site/data/. */

const CONTEXTS = {
  grave:            { label: "Grave",               color: "#D55E00" },
  hoard:            { label: "Hoard",               color: "#E69F00" },
  sanctuary_temple: { label: "Sanctuary / temple",  color: "#CC79A7" },
  military:         { label: "Fort / fortress",     color: "#0072B2" },
  vicus:            { label: "Fort settlement (vicus)", color: "#56B4E9" },
  settlement_town:  { label: "Town",                color: "#009E73" },
  villa_rural:      { label: "Villa / rural",       color: "#7a5c2e" },
  river_water:      { label: "River / water",       color: "#3b6fa0" },
  bath:             { label: "Bath",                color: "#9a8f3a" },
  workshop:         { label: "Workshop",            color: "#9a8f3a" },
  stray_detector:   { label: "Stray / detector",    color: "#8f8f8f" },
  unknown:          { label: "Unknown",             color: "#ffffff" },
};
const SITE_CLASSES = {
  military:         { label: "Forts and fortresses", color: "#1d4f7a", on: false },
  sanctuary:        { label: "Sanctuaries and temples", color: "#8d3f78", on: false },
  town:             { label: "Towns and settlements", color: "#3d6b4f", on: false },
  villa:            { label: "Villas", color: "#7a5c2e", on: false },
  cemetery:         { label: "Cemeteries and tombs", color: "#5b4a3a", on: false },
  road_station:     { label: "Road stations", color: "#6b6b6b", on: false },
  hillfort_oppidum: { label: "Hillforts and oppida", color: "#a0522d", on: false },
};
const TEST_LAYERS = {   // which layers a test is about, switched on when a hypothesis is opened
  T1_military: ["site-military", "walls"], T2_sanctuary: ["site-sanctuary"], T3_roads: ["roads"],
  T4_urban: ["site-town", "site-villa"], T9_extent: ["provinces"],
};
const EVENTS = [
  [122, "Hadrian's Wall"], [193, "civil war"], [235, "3rd-c. crisis"], [260, "limes lost · Gallic Empire"],
  [274, "Aurelian reunites"], [306, "Constantine at Trier"], [355, "Frankish/Alamannic raids"], [406, "Rhine crossing"],
];
const NW_BOUNDS = [[-6.5, 42.5], [21, 56.5]];
const EMPIRE_BOUNDS = [[-10, 30], [45, 58]];

const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const getJSON = (u) => fetch(u).then((r) => (r.ok ? r.json() : null)).catch(() => null);

const [finds, hyps, results] = await Promise.all([
  getJSON("data/dodecahedra.geojson"), getJSON("data/hypotheses.json"), getJSON("data/results.json"),
]);
const objects = finds.features;
const byNo = new Map(objects.map((f) => [f.properties.uid, f]));
$("#n-objects").textContent = results ? `${results.n_objects} known (${objects.length} mapped)` : `${objects.length}`;

/* ---------- map ---------- */
const map = new maplibregl.Map({
  container: "map",
  bounds: NW_BOUNDS,
  maxZoom: 13,
  attributionControl: { compact: true },
  style: {
    version: 8,
    glyphs: "https://demotiles.maplibre.org/font/{fontstack}/{range}.pbf",
    sources: {
      dare: { type: "raster", tiles: ["https://dh.gu.se/tiles/imperium/{z}/{x}/{y}.png"], tileSize: 256, maxzoom: 11,
              attribution: 'Base map <a href="https://dh.gu.se/dare/">DARE</a> (Å. Åhlfeldt, CC BY 4.0) · sites <a href="https://pleiades.stoa.org">Pleiades</a> · roads <a href="https://github.com/AWMC/geodata">AWMC</a>' },
    },
    layers: [
      { id: "bg", type: "background", paint: { "background-color": "#efe9dc" } },
      { id: "dare", type: "raster", source: "dare", paint: { "raster-opacity": 0.9, "raster-saturation": -0.25 } },
    ],
  },
});
map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
map.addControl(new maplibregl.ScaleControl(), "bottom-right");

map.on("load", async () => {
  const L = (n) => `data/layers/${n}.geojson`;
  map.addSource("roads", { type: "geojson", data: L("roads") });
  map.addSource("walls", { type: "geojson", data: L("walls") });
  map.addSource("provinces", { type: "geojson", data: L("province_boundaries") });
  map.addSource("province-labels", { type: "geojson", data: L("province_labels") });
  map.addSource("peoples", { type: "geojson", data: L("peoples") });
  map.addSource("sites", { type: "geojson", data: L("roman_sites") });
  map.addSource("dodeca", { type: "geojson", data: finds, promoteId: "uid" });

  map.addLayer({ id: "density", type: "heatmap", source: "sites", layout: { visibility: "none" },
    paint: { "heatmap-radius": ["interpolate", ["linear"], ["zoom"], 4, 12, 9, 30], "heatmap-opacity": 0.55,
      "heatmap-intensity": ["interpolate", ["linear"], ["zoom"], 4, 0.6, 9, 1.5],
      "heatmap-color": ["interpolate", ["linear"], ["heatmap-density"], 0, "rgba(0,0,0,0)", 0.2, "#fde0c5", 0.5, "#f59e72", 0.8, "#c2410c", 1, "#7c2d12"] } });
  map.addLayer({ id: "provinces", type: "line", source: "provinces", paint: { "line-color": "#7d2614", "line-width": 1.2, "line-dasharray": [3, 2], "line-opacity": 0.7 } });
  map.addLayer({ id: "province-labels", type: "symbol", source: "province-labels",
    layout: { "text-field": ["upcase", ["get", "name"]], "text-font": ["Open Sans Semibold"], "text-size": 11, "text-letter-spacing": 0.15 },
    paint: { "text-color": "#7d2614", "text-halo-color": "#faf7f0", "text-halo-width": 1.5, "text-opacity": 0.8 } });
  map.addLayer({ id: "roads", type: "line", source: "roads",
    paint: { "line-color": "#8a3b12", "line-opacity": 0.55, "line-width": ["case", ["==", ["get", "Major_or_M"], "1"], 1.6, 0.9] } });
  map.addLayer({ id: "walls", type: "line", source: "walls", paint: { "line-color": "#000", "line-width": 2.5 } });
  for (const [k, c] of Object.entries(SITE_CLASSES)) {
    map.addLayer({ id: `site-${k}`, type: "circle", source: "sites", filter: ["==", ["get", "class"], k],
      layout: { visibility: c.on ? "visible" : "none" },
      paint: { "circle-color": c.color, "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 1.6, 9, 4], "circle-opacity": 0.75 } });
  }
  map.addLayer({ id: "peoples", type: "symbol", source: "peoples", layout: { visibility: "none",
      "text-field": ["get", "title"], "text-font": ["Open Sans Semibold"], "text-size": 10, "text-allow-overlap": false },
    paint: { "text-color": "#4a3b2a", "text-halo-color": "#faf7f0", "text-halo-width": 1.2 } });

  map.addLayer({ id: "dodeca", type: "circle", source: "dodeca", paint: {
    "circle-color": ["match", ["get", "find_context"], ...Object.entries(CONTEXTS).flatMap(([k, v]) => [k, v.color]), "#ffffff"],
    "circle-radius": radiusExpr("none"),
    "circle-stroke-color": ["case", ["boolean", ["feature-state", "hl"], false], "#000", "#2b2620"],
    "circle-stroke-width": ["case", ["boolean", ["feature-state", "hl"], false], 3, ["match", ["get", "coord_precision"], ["town", "region"], 0.8, 1.6]],
    "circle-opacity": ["match", ["get", "coord_precision"], "region", 0.55, 0.95],
  } });

  for (const id of ["dodeca", ...Object.keys(SITE_CLASSES).map((k) => `site-${k}`)]) {
    map.on("mouseenter", id, () => (map.getCanvas().style.cursor = "pointer"));
    map.on("mouseleave", id, () => (map.getCanvas().style.cursor = ""));
  }
  map.on("click", "dodeca", (e) => showObject(e.features[0].properties.uid));
  map.on("click", (e) => {
    if (map.queryRenderedFeatures(e.point, { layers: ["dodeca"] }).length) return;
    const ids = Object.keys(SITE_CLASSES).map((k) => `site-${k}`).filter((id) => map.getLayoutProperty(id, "visibility") === "visible");
    const f = ids.length && map.queryRenderedFeatures(e.point, { layers: ids })[0];
    if (f) new maplibregl.Popup({ closeButton: false }).setLngLat(e.lngLat)
      .setHTML(`<strong>${esc(f.properties.title)}</strong><br>${esc(JSON.parse(f.properties.types).join(", "))}<br><a target="_blank" rel="noopener" href="https://pleiades.stoa.org/places/${esc(f.properties.pid)}">Pleiades ${esc(f.properties.pid)}</a>`).addTo(map);
  });
  applyFilter();
});

function radiusExpr(by) {
  // zoom must be the top-level interpolate; data-driven size goes in the stop outputs
  let r = 6;
  if (by !== "none") {
    const [lo, hi] = by === "width_mm" ? [40, 110] : [6, 40];
    r = ["case", ["has", by], ["interpolate", ["linear"], ["get", by], lo, 4, hi, 12], 3];
  }
  return ["interpolate", ["linear"], ["zoom"], 4, ["*", 1, r], 9, ["*", 1.6, r]];
}

/* ---------- layers tab ---------- */
const counts = {};
for (const f of objects) counts[f.properties.find_context] = (counts[f.properties.find_context] || 0) + 1;
$("#context-legend").innerHTML = Object.entries(CONTEXTS).filter(([k]) => counts[k])
  .map(([k, v]) => `<span><i class="dot" style="background:${v.color}"></i>${v.label} <span class="count">${counts[k]}</span></span>`).join("");
$("#site-classes").innerHTML = Object.entries(SITE_CLASSES).map(([k, v]) =>
  `<label class="row"><input type="checkbox" data-layer="site-${k}" ${v.on ? "checked" : ""}><i class="dot" style="background:${v.color}"></i>${v.label}</label>`).join("");
document.addEventListener("change", (e) => {
  const t = e.target;
  if (t.dataset.layer) setVisible(t.dataset.layer, t.checked);
  if (t.name === "base") map.setLayoutProperty("dare", "visibility", t.value === "dare" ? "visible" : "none");
  if (t.id === "size-by") map.setPaintProperty("dodeca", "circle-radius", radiusExpr(t.value));
  if (t.id === "hide-imprecise" || t.id === "show-undated") applyFilter();
});
function setVisible(id, on) {
  const ids = id === "provinces" ? ["provinces", "province-labels"] : [id];
  for (const l of ids) if (map.getLayer(l)) map.setLayoutProperty(l, "visibility", on ? "visible" : "none");
  const box = document.querySelector(`input[data-layer="${id}"]`);
  if (box) box.checked = on;
}

/* ---------- time filter ---------- */
const yearInput = $("#year");
yearInput.addEventListener("input", applyFilter);
function applyFilter() {
  const y = +yearInput.value, all = y >= 420;
  $("#year-out").textContent = all ? "all dates" : `AD ${y}`;
  const f = ["all"];
  if ($("#hide-imprecise").checked) f.push(["!=", ["get", "coord_precision"], "region"]);
  if (!all) {
    const dated = ["all", ["has", "date_from"], ["<=", ["get", "date_from"], y + 25], [">=", ["get", "date_to"], y - 25]];
    f.push($("#show-undated").checked ? ["any", dated, ["!", ["has", "date_from"]]] : dated);
  }
  if (map.getLayer("dodeca")) map.setFilter("dodeca", f.length > 1 ? f : null);
}
$("#events").innerHTML = EVENTS.map(([y, t], i) => `<span class="${i % 2 ? "lo" : ""}" style="left:${((y - 100) / 320) * 100}%">${y} ${esc(t)}</span>`).join("");

/* ---------- tabs ---------- */
function openTab(name) {
  for (const b of document.querySelectorAll(".tabs button")) b.setAttribute("aria-selected", b.dataset.tab === name);
  for (const s of document.querySelectorAll(".tab")) s.hidden = s.id !== `tab-${name}`;
}
for (const b of document.querySelectorAll(".tabs button")) b.addEventListener("click", () => openTab(b.dataset.tab));

/* ---------- object card ---------- */
let highlighted = null;
function highlight(uid) {
  if (highlighted != null) map.setFeatureState({ source: "dodeca", id: highlighted }, { hl: false });
  highlighted = uid;
  if (uid != null && byNo.has(uid)) map.setFeatureState({ source: "dodeca", id: uid }, { hl: true });
  for (const p of document.querySelectorAll(".chart .pt")) p.classList.toggle("hl", p.dataset.uid === String(uid));
}
function showObject(uid) {
  const f = byNo.get(uid); if (!f) return;
  const p = f.properties, ctx = CONTEXTS[p.find_context] || CONTEXTS.unknown;
  const holes = p.hole_diameters_mm ? (typeof p.hole_diameters_mm === "string" ? JSON.parse(p.hole_diameters_mm) : p.hole_diameters_mm) : [];
  const sources = p.sources ? (typeof p.sources === "string" ? JSON.parse(p.sources) : p.sources) : [];
  const row = (k, v) => (v == null || v === "" ? "" : `<dt>${k}</dt><dd>${v}</dd>`);
  $("#object-empty").hidden = true;
  $("#panel").scrollTop = 0;
  $("#object-card").innerHTML = `
    <h3>${esc(p.name)} ${p.g_no ? `<small class="count">G${esc(p.g_no)}</small>` : `<small class="count">post-2021</small>`}</h3>
    ${p.image_url ? `<img src="${esc(p.image_url)}" alt="${esc(p.name)} dodecahedron" loading="lazy">` : ""}
    <dl>
      ${row("Found at", esc(p.place))}
      ${row("Roman site", esc(p.ancient_site))}
      ${row("Location precision", esc(p.coord_precision))}
      ${row("Context", `<i class="dot" style="background:${ctx.color}"></i> ${esc(ctx.label)}`)}
      ${row("Context notes", esc(p.context_notes))}
      ${row("Roman date", p.date_from != null ? `AD ${esc(p.date_from)}–${esc(p.date_to)}${p.date_basis ? ` <span class="count">(${esc(p.date_basis)})</span>` : ""}` : null)}
      ${row("Discovered", esc(p.year_discovered))}
      ${row("Type (Guggenberger)", esc(p.type))}
      ${row("Height", p.height_mm != null ? `${esc(p.height_mm)} mm` : null)}
      ${row("Width", p.width_mm != null ? `${esc(p.width_mm)} mm` : null)}
      ${row("Weight", p.weight_g != null ? `${esc(p.weight_g)} g` : null)}
      ${row("Holes", holes.length ? `${holes.map(esc).join(", ")} mm` : null)}
      ${row("Decoration", esc(p.decoration))}
      ${row("Condition", esc(p.condition))}
      ${row("Museum", esc([p.museum, p.inventory_no].filter(Boolean).join(", ")))}
      ${row("PAS record", p.pas_id ? `<a target="_blank" rel="noopener" href="https://finds.org.uk/database/search/results/q/${encodeURIComponent(p.pas_id)}">${esc(p.pas_id)}</a>` : null)}
      ${row("Notes", esc(p.notes))}
    </dl>
    ${sources.length ? `<h2>Sources</h2><ol class="sources">${sources.map((s) => /^https?:/.test(s) ? `<li><a target="_blank" rel="noopener" href="${esc(s)}">${esc(s)}</a></li>` : `<li>${esc(s)}</li>`).join("")}</ol>` : ""}`;
  highlight(uid);
  openTab("object");
}

/* ---------- hypotheses ---------- */
const testNames = hyps.tests;
const SHORT = {
  T1_military: "Near forts", T2_sanctuary: "Near sanctuaries", T3_roads: "Near roads", T4_urban: "Near towns",
  T5_context: "Find contexts", T6_latitude: "Holes vary with latitude", T7_units: "Holes at Roman units",
  T8_size_spread: "Size spread", T9_extent: "Only in the north-west", T10_date: "Date peak", T11_markings: "Markings",
  T12_wear: "Wear", T13_residue: "Residue",
};
const GLOSS = { "+": "yes", "-": "no", "0": "no difference", ritual: "ritual", practical: "practical", mixed: "mixed",
  nw: "north-west only", empire: "empire-wide", flat: "no peak", crisis: "3rd-c. crisis peak" };
const gloss = (v) => GLOSS[v] ?? v;
const resById = new Map((results?.hypotheses || []).map((h) => [h.id, h]));
const groups = [...new Set(hyps.hypotheses.map((h) => h.group))];
let groupFilter = null;
$("#hyp-filter").innerHTML = ["all", ...groups].map((g) => `<button aria-pressed="${g === "all"}" data-g="${g}">${g}</button>`).join("");
$("#hyp-filter").addEventListener("click", (e) => {
  const g = e.target.dataset.g; if (!g) return;
  groupFilter = g === "all" ? null : g;
  for (const b of e.currentTarget.children) b.setAttribute("aria-pressed", b.dataset.g === g);
  renderHyps();
});
function verdictOf(h) {
  const r = resById.get(h.id);
  if (!r) return { cls: "pending", text: "not yet tested" };
  return { cls: r.verdict, text: `${r.verdict}${r.score != null ? ` · ${r.score > 0 ? "+" : ""}${r.score}` : ""}` };
}
function renderHyps() {
  const list = hyps.hypotheses.filter((h) => !groupFilter || h.group === groupFilter)
    .sort((a, b) => (resById.get(b.id)?.score ?? -99) - (resById.get(a.id)?.score ?? -99));
  $("#hyp-list").innerHTML = list.map((h) => {
    const v = verdictOf(h);
    return `<li data-id="${h.id}"><button aria-expanded="false"><span><span class="hyp-name">${esc(h.name)}</span><br><span class="hyp-group">${esc(h.id)} · ${esc(h.group)}</span></span><span class="verdict v-${v.cls}">${esc(v.text)}</span></button></li>`;
  }).join("");
}
$("#hyp-list").addEventListener("click", (e) => {
  const li = e.target.closest("li"); if (!li || e.target.closest(".hyp-body")) return;
  const wasOpen = li.classList.contains("open");
  for (const o of document.querySelectorAll("#hyp-list li.open")) { o.classList.remove("open"); o.querySelector(".hyp-body")?.remove(); o.firstElementChild.setAttribute("aria-expanded", "false"); }
  if (!wasOpen) openHyp(li);
});
function openHyp(li) {
  const h = hyps.hypotheses.find((x) => x.id === li.dataset.id), r = resById.get(h.id);
  li.classList.add("open"); li.firstElementChild.setAttribute("aria-expanded", "true");
  const tests = results?.tests || {};
  const rows = Object.entries(h.predictions).map(([t, pred]) => {
    const m = r?.matches?.find((x) => x.test === t), obs = tests[t];
    const agree = m?.agree === true ? `<span class="agree-yes">✓ fits</span>` : m?.agree === false ? `<span class="agree-no">✗ conflicts</span>` : `<span class="agree-na">–</span>`;
    const seen = !obs ? "pending" : obs.status === "tested" || obs.status === "literature" ? gloss(obs.effect) + (obs.status === "literature" ? " (lit.)" : "") : obs.status;
    return `<tr title="${esc(testNames[t] || t)}"><td>${esc(SHORT[t] || t)}</td><td>${esc(pred === "0" ? "no claim" : gloss(pred))}</td><td>${esc(seen)}</td><td>${agree}</td></tr>`;
  }).join("");
  const details = Object.keys(h.predictions).filter((t) => tests[t]).map((t) =>
    `<li><strong>${esc(SHORT[t] || t)}.</strong> ${esc(tests[t].observed)}${tests[t].robustness ? `<br><span class="count">Robustness: ${esc(tests[t].robustness.join("; "))}</span>` : ""}</li>`).join("");
  const body = document.createElement("div");
  body.className = "hyp-body";
  body.innerHTML = `<table><tr><th>Test</th><th>Predicted</th><th>Observed</th><th></th></tr>${rows}</table>
    ${details ? `<details><summary>What the data shows</summary><ul class="obs">${details}</ul></details>` : ""}`;
  for (const t of Object.keys(h.predictions)) if (tests[t]?.chart) body.append(chart(tests[t].chart));
  li.append(body);
  // switch on the layers this hypothesis is about
  const want = new Set(Object.keys(h.predictions).flatMap((t) => TEST_LAYERS[t] || []));
  for (const k of Object.keys(SITE_CLASSES)) setVisible(`site-${k}`, want.has(`site-${k}`));
  for (const id of ["roads", "walls", "provinces"]) if (want.has(id)) setVisible(id, true);
  if (h.predictions.T9_extent) map.fitBounds(EMPIRE_BOUNDS, { duration: 800 });
}
renderHyps();

/* ---------- small scatter chart linked to the map ---------- */
function chart(c) {
  const W = 320, H = 200, m = { l: 36, r: 8, t: 18, b: 28 };
  const xs = c.points.map((p) => p.x), ys = c.points.map((p) => p.y);
  const [x0, x1] = [Math.min(...xs), Math.max(...xs)], [y0, y1] = [Math.floor(Math.min(...ys)), Math.max(...ys)];
  const sx = (v) => m.l + ((v - x0) / (x1 - x0 || 1)) * (W - m.l - m.r), sy = (v) => H - m.b - ((v - y0) / (y1 - y0 || 1)) * (H - m.t - m.b);
  const NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("class", "chart"); svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", c.title);
  let html = `<text x="${m.l}" y="12" style="font-weight:600;fill:#2b2620">${esc(c.title)}</text>`;
  html += `<line x1="${m.l}" y1="${H - m.b}" x2="${W - m.r}" y2="${H - m.b}" stroke="#ccc"/><line x1="${m.l}" y1="${m.t}" x2="${m.l}" y2="${H - m.b}" stroke="#ccc"/>`;
  html += `<text x="${W - m.r}" y="${H - 6}" text-anchor="end">${esc(c.x_label)}</text><text x="${m.l + 4}" y="${m.t + 10}">↑ ${esc(c.y_label)}</text>`;
  html += `<text x="${m.l}" y="${H - m.b + 12}">${x0}</text><text x="${W - m.r}" y="${H - m.b + 12}" text-anchor="end">${x1}</text><text x="${m.l - 4}" y="${H - m.b}" text-anchor="end">${y0}</text><text x="${m.l - 4}" y="${m.t + 8}" text-anchor="end">${y1}</text>`;
  if (c.fit) html += `<line x1="${sx(x0)}" y1="${sy(c.fit.a + c.fit.b * x0)}" x2="${sx(x1)}" y2="${sy(c.fit.a + c.fit.b * x1)}" stroke="#8a3b12" stroke-dasharray="4 3"/>`;
  html += c.points.map((p) => `<circle class="pt" data-uid="${esc(p.uid)}" cx="${sx(p.x)}" cy="${sy(p.y)}" r="4" fill="#2b2620" fill-opacity=".6"><title>${esc(p.label)}</title></circle>`).join("");
  if (c.note) html += `<text x="${W - m.r}" y="${m.t + 4}" text-anchor="end">${esc(c.note)}</text>`;
  svg.innerHTML = html;
  svg.addEventListener("mouseover", (e) => { const u = e.target.dataset?.uid; if (u) highlight(u); });
  svg.addEventListener("click", (e) => { const u = e.target.dataset?.uid; if (u) { const f = byNo.get(u); if (f) map.flyTo({ center: f.geometry.coordinates, zoom: 8 }); showObject(u); } });
  return svg;
}
