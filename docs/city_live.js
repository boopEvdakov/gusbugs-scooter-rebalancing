/* Live van trip on the city map (app.html): real-time routing with road blocks, like live.html on the shared
   benchmark.

   The server runs the full city simulation (all agent features) up to the chosen operation and freezes it.
   Here the clock runs in real time (1x = one minute per minute). A click on a road block, the random-accident
   button, or an incident drawn on the map with the 💥 brush (for this day and hour) announces a block at the
   current minute. The server replays the operation with every announcement: vans on the road stop at the block
   they are in, and the agent re-plans the rest (A* + UCS paths on the new graph; exact search for short
   remainders, GA otherwise; at night the GA gets 3x more generations). Paths on the map are A* paths. */
"use strict";
(function () {
  const LV = { on: false, data: null, t: 0, running: false, busy: false, last: null, pending: [], sid: null, down: null };
  window.CITY_LIVE = LV;
  const pad = (x) => String(Math.floor(x)).padStart(2, "0");
  const clockOf = (m) => { const tot = LV.data.hour * 60 + m; return pad(tot / 60 % 24) + ":" + pad(tot % 60) + ":" + pad((tot * 60) % 60); };

  function body(day, hour) {
    return { map: { ...M, name: $("mapTitle").value || M.name },
      map_id: mapId && !["easy", "medium", "hard"].includes(mapId) ? mapId : undefined,
      settings: settings(), seed: +$("seed").value,
      features: { nn: feat("nn"), aco: feat("aco"), explore: feat("explore"), sa: feat("sa"), events: feat("events"), quiet: feat("quiet"), bonus: feat("bonus") },
      policy_kwargs: { holiday_rules: !!feat("holiday"), use_feedback: !!feat("feedback") }, params: { bonus_rub: +$("bonusRub").value },
      day, hour };
  }

  async function start() {
    if (!M) return toast("Сначала откройте карту");
    if (!apiOk) return toast("Нет связи с API: запустите start.bat", 5000);
    stop(true);
    const day = +$("lvDay").value, hour = +$("lvOp").value;
    $("lvStart").disabled = true; $("lvStatus").textContent = `Симулирую город до дня ${day}, ${pad(hour)}:00…`;
    try {
      const d = await api("POST", "/api/city/live/start", body(day, hour));
      LV.on = true; LV.data = d; LV.sid = d.session_id; LV.t = 0; LV.running = true; LV.busy = false; LV.last = null;
      LV.pending = (d.scheduled || []).map(x => ({ ...x }));
      // incidents drawn with the 💥 brush for this day and hour are announced at their minute (unknown in advance)
      (M.incidents || []).filter(e => e.day === day && e.hour === hour).forEach(e => { if (!LV.pending.some(p => p.minute === e.minute)) LV.pending.push({ minute: e.minute, cells: e.cells, name: e.name }); });
      LV.pending.sort((a, b) => a.minute - b.minute);
      setMode("view"); document.body.classList.add("live"); drawMap();
      $("lvBadge").style.display = "block";
      log(); toast(`Фургоны выехали в ${pad(hour)}:00 · ${d.sheets.length} фург. · клик по кварталу = ДТП сейчас`, 5000);
      $("lvStatus").textContent = `Город просчитан до этой операции за ${d.prepare_s} с. ${d.date}.`;
    } catch (e) { toast("Ошибка: " + e.message, 6000); $("lvStatus").textContent = "Ошибка: " + e.message; }
    $("lvStart").disabled = false;
  }
  function stop(silent) {
    LV.on = false; LV.running = false; LV.data = null; LV.sid = null;
    document.body.classList.remove("live"); $("lvBadge").style.display = "none"; if (M) drawMap();
    if (!silent) { gTop.innerHTML = ""; if (typeof drawResults === "function" && RES) drawResults(); }
  }

  async function block(cells, name) {
    if (!LV.on || !LV.sid) return;
    if (LV.busy) return toast("Идёт перепланирование — секунду");
    const m = LV.t, wasRunning = LV.running;
    LV.busy = true; LV.running = false; $("lvBadgeTxt").textContent = "⟳ перепланирование…";
    try {
      const d = await api("POST", `/api/city/live/${LV.sid}/block`, { cells, minute: m, name: name || "ДТП" });
      LV.data = d; LV.t = m;
      const inc = d.incidents[d.incidents.length - 1] || {};
      toast(`${name || "ДТП"} в ${clockOf(m)}: в пути ${inc.vans_on_road || 0} фург. — маршруты перестроены за ${d.compute_s} с`, 5000);
      log();
    } catch (e) { toast("Не удалось: " + e.message, 5000); }
    LV.busy = false; LV.running = wasRunning; LV.last = null;
  }

  function log() {
    const d = LV.data; if (!d) return;
    const rows = [`<div><b>${pad(d.hour)}:00 · ${d.op.name}</b> · ${d.sheets.length} фург. · ${d.km} км · всё за ${Math.round(d.makespan_min)} мин · нарушений ${d.violations.length}</div>`];
    (d.incidents || []).forEach(inc => {
      const rp = (d.replans || []).filter(x => (inc.where || []).some(w => w.van === x.van && Math.abs(w.minute - x.minute) < 1e-6));
      const how = [...new Set(rp.map(x => x.method))].join(", ") || "—";
      rows.push(`<div>💥 ${clockOf(inc.minute)} ${inc.cells.map(c => "(" + c + ")").join(" ")}: в пути ${inc.vans_on_road} фург., перепланировано (${how})</div>`);
    });
    if (LV.pending.length) rows.push(`<div class="hint">впереди событие карты: ${LV.pending.map(p => clockOf(p.minute)).join(", ")}</div>`);
    $("lvLog").innerHTML = rows.join("");
  }

  // ------------------------------------------------------------------ drawing
  function posAt(sheet, t) {
    for (const leg of sheet.legs) {
      if (t < leg.depart_min) { const [r, c] = leg.cells[0]; return [c * S + S / 2, r * S + S / 2]; }
      if (t <= leg.arrive_min) {
        const ts = leg.times, cs = leg.cells;
        for (let i = 1; i < ts.length; i++) if (t <= ts[i]) {
          const k = ts[i] > ts[i - 1] ? (t - ts[i - 1]) / (ts[i] - ts[i - 1]) : 1;
          return [(cs[i - 1][1] + (cs[i][1] - cs[i - 1][1]) * k) * S + S / 2, (cs[i - 1][0] + (cs[i][0] - cs[i - 1][0]) * k) * S + S / 2];
        }
      }
      if (t < leg.leave_min) { const [r, c] = leg.cells[leg.cells.length - 1]; return [c * S + S / 2, r * S + S / 2]; }
    }
    const L = sheet.legs[sheet.legs.length - 1]; const [r, c] = L.cells[L.cells.length - 1]; return [c * S + S / 2, r * S + S / 2];
  }
  function loadAt(sheet, t) {
    let load = 0;
    if (LV.data.op.name === "deploy") {           // leaves the depot full: what it drops before its first reload
      for (const leg of sheet.legs) { if (leg.action === "reload") break; if (leg.action === "drop") load += leg.qty; }
    }
    for (const leg of sheet.legs) {
      if (leg.arrive_min > t) break;
      if (leg.action === "pick" || leg.action === "reload") load += leg.qty;
      if (leg.action === "drop") load -= leg.qty;
    }
    return Math.max(0, load);
  }
  function drawLive() {
    const d = LV.data; if (!d) return;
    gTop.innerHTML = ""; gRes.innerHTML = "";
    const cx = (c) => c * S + S / 2;
    d.blocked.forEach(([r, c]) => { el("rect", { x: c * S + 3, y: r * S + 3, width: S - 6, height: S - 6, fill: "url(#haz)", opacity: .7 }, gRes); });
    // incidents of this trip that have not happened yet: the agent does not know them, so routes may cross them
    LV.pending.forEach(inc => inc.cells.forEach(([r, c]) => {
      el("circle", { cx: cx(c), cy: cx(r), r: 16, fill: "rgba(134,142,150,.18)", stroke: "#868e96", "stroke-width": 2, "stroke-dasharray": "4 3" }, gTop);
      const t = el("text", { x: cx(c), y: cx(r) + 4, "text-anchor": "middle", "font-size": 10, "font-weight": 700, fill: "#495057" }, gTop);
      t.textContent = "⏳" + clockOf(inc.minute).slice(0, 5);
      const ti = el("title", {}, t); ti.textContent = "ДТП произойдёт в " + clockOf(inc.minute) + ": агент о нём пока не знает";
    }));
    d.announced.forEach(inc => inc.cells.forEach(([r, c]) => {
      el("circle", { cx: cx(c), cy: cx(r), r: 16, fill: "rgba(224,49,49,.25)", stroke: "#e03131", "stroke-width": 3 }, gTop);
      const t = el("text", { x: cx(c), y: cx(r) + 6, "text-anchor": "middle", "font-size": 17 }, gTop); t.textContent = "💥";
    }));
    d.sheets.forEach((sh, k) => {
      const col = VAN_COL[k % VAN_COL.length];
      const done = [], ahead = [];
      sh.legs.forEach(leg => leg.cells.forEach((p, i) => { const pt = [cx(p[1]), cx(p[0])]; (leg.times[i] <= LV.t ? done : ahead).push(pt); }));
      const now = posAt(sh, LV.t);
      if (ahead.length) el("polyline", { points: [now, ...ahead].map(p => p.join(",")).join(" "), fill: "none", stroke: col, "stroke-width": 3, "stroke-dasharray": "6 5", opacity: .65 }, gTop);
      if (done.length) el("polyline", { points: [...done, now].map(p => p.join(",")).join(" "), fill: "none", stroke: col, "stroke-width": 4.5, opacity: .95, "stroke-linejoin": "round" }, gTop);
      sh.legs.forEach(leg => {
        if (leg.action !== "pick" && leg.action !== "drop" || !leg.qty) return;
        const [r, c] = leg.cells[leg.cells.length - 1], doneLeg = leg.arrive_min <= LV.t;
        el("rect", { x: cx(c) - 7, y: cx(r) - 7, width: 14, height: 14, rx: leg.action === "pick" ? 3 : 7, fill: doneLeg ? col : "#fff", stroke: col, "stroke-width": 2.5 }, gTop);
        const t = el("text", { x: cx(c) + 9, y: cx(r) - 8, "font-size": 10, "font-weight": 700, fill: "#212529", stroke: "#fff", "stroke-width": 2.5, "paint-order": "stroke" }, gTop);
        t.textContent = (leg.action === "pick" ? "+" : "−") + leg.qty;
      });
      const g = el("g", { transform: `translate(${now[0]},${now[1]})` }, gTop);
      el("rect", { x: -13, y: -9, width: 26, height: 18, rx: 4, fill: col, stroke: "#fff", "stroke-width": 2 }, g);
      const load = loadAt(sh, LV.t);
      const t = el("text", { y: 4, "text-anchor": "middle", "font-size": 11, "font-weight": 800, fill: "#fff" }, g); t.textContent = load;
    });
    $("lvBadgeTxt").textContent = LV.busy ? "⟳ перепланирование…" : `🔴 LIVE ${clockOf(LV.t)} · ×${$("lvSpeed").value} · ${LV.running ? "едут" : "пауза"}`;
  }

  function tick(ts) {
    if (LV.on && LV.data) {
      if (LV.running && !LV.busy) {
        const dt = LV.last === null ? 0 : Math.min(0.2, (ts - LV.last) / 1000);
        let next = LV.t + dt * (+$("lvSpeed").value) / 60;
        const ev = LV.pending[0];
        if (ev && next >= ev.minute) { LV.pending.shift(); LV.t = ev.minute; block(ev.cells, ev.name || "ДТП карты"); }
        else {
          LV.t = next;
          if (LV.t >= LV.data.makespan_min) { LV.t = LV.data.makespan_min; LV.running = false; finish(); }
        }
      }
      LV.last = ts;
      drawLive();
    }
    requestAnimationFrame(tick);
  }
  function finish() {
    const d = LV.data;
    toast(`Все фургоны вернулись: ${d.km} км, всё за ${Math.round(d.makespan_min)} мин, нарушений ${d.violations.length}`, 6000);
    log();
  }

  // ------------------------------------------------------------------ clicks: block a road now
  $("map").addEventListener("mousedown", (e) => { if (LV.on) LV.down = [e.clientX, e.clientY]; }, true);
  svg.addEventListener("click", (e) => {
    if (!LV.on || !LV.down) return;
    if (Math.hypot(e.clientX - LV.down[0], e.clientY - LV.down[1]) > 5) return;     // it was a pan
    const rc = cellAt(e); if (!rc) return;
    if (LV.data.depots.some(z => LV.data.zones[z][0] === rc[0] && LV.data.zones[z][1] === rc[1])) return toast("Базу перекрыть нельзя");
    block([rc], `ДТП в квартале (${rc})`);
  });
  $("lvAccident").onclick = () => {
    if (!LV.on) return toast("Сначала запустите живой рейс");
    const cand = [];
    LV.data.sheets.forEach(sh => sh.legs.forEach(leg => leg.cells.forEach((p, i) => {
      if (i > 0 && i < leg.cells.length - 1 && leg.times[i] > LV.t + 1 && leg.times[i] < LV.t + 20) cand.push(p);
    })));
    // not a block where a van stands now, and not a stop (so the accident is on the way, not at the target)
    const stops = new Set(); LV.data.sheets.forEach(sh => sh.legs.forEach(l => stops.add(String(l.cells[l.cells.length - 1]))));
    const vans = LV.data.sheets.map(sh => { const p = posAt(sh, LV.t); return [(p[1] - S / 2) / S, (p[0] - S / 2) / S]; });
    const nearVan = (c) => vans.some(([r, q]) => Math.abs(c[0] - r) <= 1.2 && Math.abs(c[1] - q) <= 1.2);
    for (let i = cand.length - 1; i >= 0; i--) if (stops.has(String(cand[i])) || nearVan(cand[i])) cand.splice(i, 1);
    if (!cand.length) return toast("Впереди фургонов нет подходящего квартала");
    const p = cand[Math.floor(Math.random() * cand.length)];
    block([p], `💥 Авария в квартале (${p})`);
  };
  $("lvStart").onclick = start;
  $("lvStop").onclick = () => stop(false);
  $("lvPause").onclick = () => { if (LV.on) { LV.running = !LV.running; LV.last = null; } };
  function fillDays() {
    const n = +$("days").value || 7;
    $("lvDay").innerHTML = Array.from({ length: n }, (_, i) => `<option value="${i}" ${i === 1 ? "selected" : ""}>день ${i}</option>`).join("");
  }
  $("days").addEventListener("input", fillDays); fillDays();
  requestAnimationFrame(tick);
})();
