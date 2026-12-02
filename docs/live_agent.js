/* Live mode for the shared benchmark v2 visualizer: our agent (A* road paths + GA / SA order of stops)
   drives the vans in real time and re-plans the moment a road closes.

   This file is loaded after the visualizer's own script (vizualizator.html, shared by all teams) and only
   adds to it. Phases:
     1. riders  — before the vans start, customers ride scooters between stations (accelerated). Their trips
                  create exactly the imbalance of the case: every station starts at its target and ends at
                  its "available" count.
     2. vans    — the server plans the trip, the vans drive in real time (1x by default, adjustable).
                  A road closes when you click it, when you press "Random accident", or when a closure of
                  the case reaches its minute. The browser pauses its clock at that minute, the server
                  re-plans the vans still on the road, and every new plan is replayed by the visualizer's
                  copy of the official evaluator with the closures announced so far.
     3. done    — the server checks the whole trip with the official benchmark.py and the real closure
                  times; the solution and the reroute log can be downloaded and loaded into the original
                  vizualizator.html.
*/
"use strict";
(function () {
  const $ = (id) => document.getElementById(id);
  const RIDER_PHASE_MIN = 30;        // simulated minutes of customer rides before the vans start
  const RIDER_PHASE_SEC = 14;        // shown in about 14 real seconds
  const RIDER_KMH = 12;
  const PERIOD_START = { morning: 7 * 60, daytime: 10 * 60, evening: 17 * 60, night: 22 * 60 };
  const L = { on: false, phase: "idle", sid: null, riders: [], riderT: 0, starting: null, server: null,
              pending: [], busy: false, finished: null, plannerStats: null, lastLog: [] };
  window.LIVE = L;

  async function api(path, body) {
    const r = await fetch("/api" + path, body === undefined ? {} : {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const j = await r.json();
    if (!r.ok) throw new Error(j.error || ("HTTP " + r.status));
    return j;
  }
  function toast(msg, ms) {
    const t = $("live-toast"); t.textContent = msg; t.style.display = "block";
    clearTimeout(t._h); t._h = setTimeout(() => { t.style.display = "none"; }, ms || 3500);
  }
  function clock(minFromStart) {
    const base = (caseData && PERIOD_START[caseData.period]) || 0;
    const tot = base + minFromStart, h = Math.floor(tot / 60) % 24, m = Math.floor(tot % 60), s = Math.floor((tot * 60) % 60);
    return String(h).padStart(2, "0") + ":" + String(m).padStart(2, "0") + ":" + String(s).padStart(2, "0");
  }

  /* ------------------------------------------------------------ case list */
  async function loadCaseList() {
    try {
      const list = await api("/v2/cases");
      const groups = {};
      list.forEach(c => { (groups[c.difficulty + " · " + c.period] = groups[c.difficulty + " · " + c.period] || []).push(c); });
      $("sel-case").innerHTML = '<option value="">— choose a case —</option>' + Object.keys(groups).sort().map(g =>
        '<optgroup label="' + g + '">' + groups[g].map(c => '<option value="' + c.id + '">' + c.id + " · " + c.stations +
        " st, " + c.trucks + " vans, " + c.closures + " closures</option>").join("") + "</optgroup>").join("");
      $("live-status").textContent = "Server connected: our agent is ready.";
      const q = new URLSearchParams(location.search);
      if (q.get("case")) { $("sel-case").value = q.get("case"); await pickCase(q.get("case")); if (q.get("planner")) $("sel-planner").value = q.get("planner"); if (q.get("go")) startLive(); }
    } catch (e) {
      $("btn-live").disabled = true;
      $("live-status").innerHTML = "<b>No server.</b> Live mode needs it: run <code>start.bat</code> (or <code>docker compose up</code>) and open http://127.0.0.1:8000/live.html. File replay below still works.";
    }
  }
  async function pickCase(id) {
    if (!id) return;
    stopLive();
    caseData = await api("/v2/cases/" + id);
    solutionData = null; solutionName = "—"; resetView(); initSim(true);
  }
  $("sel-case").onchange = (e) => pickCase(e.target.value).catch(err => toast(err.message));

  /* ------------------------------------------------------------ riders phase */
  function buildRiders() {
    const st = caseData.stations, out = [], period = caseData.period;
    const origins = [], dests = [];
    st.forEach(s => {
      for (let k = 0; k < s.target - s.available; k++) origins.push(s);      // riders took these away
      for (let k = 0; k < s.available - s.target; k++) dests.push(s);        // ...and left them here
    });
    shuffle(origins); shuffle(dests);
    const pairs = origins.map((o, i) => [o, dests[i]]);
    // a few round trips that cancel out, so the city looks busy everywhere
    for (let k = 0; k < Math.round(pairs.length * 0.4); k++) {
      const a = st[Math.floor(Math.random() * st.length)], b = st[Math.floor(Math.random() * st.length)];
      if (a !== b) { pairs.push([a, b]); pairs.push([b, a]); }
    }
    pairs.forEach(([o, d]) => {
      const p = fastestPath(o.node_id, d.node_id, new Set(), period);
      if (!p || !p.edges.length) return;
      const pts = [NODES[o.node_id]].concat(p.edges.map(id => NODES[EDGES[id].to]));
      const dur = p.km / RIDER_KMH * 60;
      const start = Math.random() * Math.max(0.5, RIDER_PHASE_MIN - dur);
      out.push({ from: o.id, to: d.id, pts, km: p.km, start, end: start + dur });
    });
    return out;
  }
  function shuffle(a) { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } }
  function riderAt(r, t) {
    const f = Math.min(1, Math.max(0, (t - r.start) / (r.end - r.start)));
    let total = 0; const seg = [];
    for (let i = 1; i < r.pts.length; i++) { const d = Math.hypot(r.pts[i].x_km - r.pts[i - 1].x_km, r.pts[i].y_km - r.pts[i - 1].y_km); seg.push(d); total += d; }
    let want = f * total;
    for (let i = 0; i < seg.length; i++) {
      if (want <= seg[i] || i === seg.length - 1) {
        const k = seg[i] ? Math.min(1, want / seg[i]) : 1, a = r.pts[i], b = r.pts[i + 1];
        return { x: a.x_km + (b.x_km - a.x_km) * k, y: a.y_km + (b.y_km - a.y_km) * k, path: r.pts.slice(0, i + 1).concat([{ x_km: a.x_km + (b.x_km - a.x_km) * k, y_km: a.y_km + (b.y_km - a.y_km) * k }]) };
      }
      want -= seg[i];
    }
    const z = r.pts[r.pts.length - 1]; return { x: z.x_km, y: z.y_km, path: r.pts };
  }
  const baseLiveAvailable = liveAvailable;
  liveAvailable = function (sid, t) {
    if (L.on && L.phase === "riders") {
      const s = caseData.stations.find(x => x.id === sid); let v = s.target;
      for (const r of L.riders) { if (r.start <= L.riderT && r.from === sid) v--; if (r.end <= L.riderT && r.to === sid) v++; }
      return v;
    }
    return baseLiveAvailable(sid, t);
  };
  const baseShowError = showError;
  showError = function (msg) { baseShowError(L.on && msg && /no solution loaded/i.test(msg) ? null : msg); };
  const baseDraw = draw;
  draw = function () {
    baseDraw();
    if (!(L.on && L.phase === "riders")) return;
    const toPx = getTransform().toPx, vs = view.scale;
    // vans wait at their start nodes until the plan is ready
    caseData.trucks.forEach((t, i) => {
      const n = NODES[t.start_node_id]; if (!n) return;
      const p = toPx(n.x_km, n.y_km), W = Math.max(48, baseRadius() * 4.5) * vs;
      drawTruckIcon(ctx, p.x, p.y, W, truckColor(i), cssVar("--icon-line"), cssVar("--wheel"));
      ctx.font = "bold " + Math.round(11 * vs) + "px sans-serif"; ctx.textAlign = "center"; ctx.fillStyle = truckColor(i);
      ctx.fillText(t.id + " · waiting", p.x, p.y + W * 0.62 * 0.62 + 14 * vs);
    });
    for (const r of L.riders) {
      if (L.riderT < r.start || L.riderT > r.end) continue;
      const p = riderAt(r, L.riderT);
      ctx.strokeStyle = "rgba(124,58,237,0.35)"; ctx.lineWidth = 2 * vs; ctx.beginPath();
      p.path.forEach((q, i) => { const pp = toPx(q.x_km, q.y_km); if (i) ctx.lineTo(pp.x, pp.y); else ctx.moveTo(pp.x, pp.y); });
      ctx.stroke();
      const pp = toPx(p.x, p.y);
      ctx.fillStyle = "#7c3aed"; ctx.beginPath(); ctx.arc(pp.x, pp.y, 4.5 * vs, 0, Math.PI * 2); ctx.fill();
      drawScooterIcon(ctx, pp.x, pp.y - 9 * vs, 7 * vs, "#7c3aed");
    }
  };

  /* ------------------------------------------------------------ server state */
  function applyServer(resp) {
    L.server = resp; L.sid = resp.session_id;
    solutionData = resp.solution; solutionName = "our agent (live)";
    effectiveEvents = resp.closures.map(c => ({ at_minute: c.at_minute, edge_ids: c.edge_ids.slice() }));
    simResult = evaluateV2(caseData, solutionData, effectiveEvents);     // the visualizer's own evaluator
    rerouteLog = resp.reroutes.map(r => Object.assign({}, r)); rerouteName = "our agent (live)";
    attachReroutes(); buildTimelines();
    $("lbl-solution").textContent = solutionName; $("lbl-reroutes").textContent = resp.reroutes.length + " (live)";
    const s = resp.stats || {};
    const what = s.algorithm === "genetic algorithm" ? "GA " + s.generations + " generations × " + s.population
      : s.algorithm === "simulated annealing" ? "SA " + s.iterations + " iterations" : (s.algorithm || "—");
    $("lbl-compute").textContent = what + " · " + (s.seconds != null ? s.seconds.toFixed(2) : "?") + " s";
    renderLog();
    updateUI();
  }
  function renderLog() {
    const r = L.server; if (!r) return;
    const rows = [];
    rows.push('<div class="alloc-row"><span class="alloc-van">plan</span><span class="alloc-zones">' + (r.planner === "ga" ? "A* paths + genetic algorithm" : "A* paths + simulated annealing") +
      " · budget " + r.budget_s.toFixed(1) + " s per re-plan" + (caseData.period === "night" ? " (night: 3× longer)" : "") + "</span></div>");
    r.log.forEach(e => {
      rows.push('<div class="alloc-row"><span class="alloc-van" style="color:var(--red)">' + e.at_minute.toFixed(1) + "m</span><span class=\"alloc-zones\">road closed → " +
        e.vans_on_road + " van(s) on the road re-planned · " + (e.algorithm === "genetic algorithm" ? "GA " + e.generations + " gen" : e.algorithm === "simulated annealing" ? "SA " + e.iterations + " it" : e.algorithm) +
        " · " + (e.seconds || 0).toFixed(2) + " s</span></div>");
    });
    $("live-log").innerHTML = rows.join("");
  }

  /* ------------------------------------------------------------ start / stop */
  async function startLive() {
    if (!caseData) { toast("Choose a case first."); return; }
    stopLive();
    L.on = true; L.phase = "riders"; L.riderT = 0; L.finished = null; L.busy = false;
    solutionData = null; manualClosures = []; initSim(true);
    L.riders = buildRiders();
    L.pending = (caseData.events || []).map(e => ({ at_minute: e.at_minute, edge_ids: e.edge_ids.slice(), fromCase: true }))
      .sort((a, b) => a.at_minute - b.at_minute);
    $("btn-live").textContent = "■ Stop live";
    $("lbl-phase").textContent = "customers ride (×" + Math.round(RIDER_PHASE_MIN * 60 / RIDER_PHASE_SEC) + ")";
    $("live-result").innerHTML = "";
    L.starting = api("/live/start", { case: caseData, planner: $("sel-planner").value })
      .then(resp => { L.ready = resp; })
      .catch(err => { toast("Server: " + err.message, 6000); stopLive(); });
  }
  function stopLive() {
    L.on = false; L.phase = "idle"; L.ready = null; L.server = null; L.sid = null; L.busy = false;
    $("btn-live").textContent = "🔴 Live: our agent"; $("lbl-phase").textContent = "file replay";
    isRunning = false;
  }
  $("btn-live").onclick = () => { if (L.on) { stopLive(); initSim(true); } else startLive(); };

  function beginVans() {
    L.phase = "vans"; applyServer(L.ready); L.ready = null;
    simTime = 0; prevSimTime = -0.001; activeActions = [];
    $("sel-speed").value = $("sel-speed").querySelector('option[value="1"]') ? "1" : $("sel-speed").value;   // real time
    isRunning = true; lastTs = null;
    $("btn-play").textContent = "⏸ Pause";
    $("lbl-phase").textContent = "vans · real time";
    toast("Vans start. Click any road to block it — the agent re-plans on the fly.", 5000);
  }

  /* ------------------------------------------------------------ closures */
  function connectedAfter(ids) {
    // undirected connectivity of all station nodes and van positions without the closed roads
    const closed = new Set([...closedAt(simTime), ...ids]);
    const adj = {};
    caseData.edges.forEach(e => { if (!closed.has(e.id)) { (adj[e.from] = adj[e.from] || []).push(e.to); } });
    const start = caseData.stations[0].node_id, seen = new Set([start]), q = [start];
    while (q.length) { const n = q.pop(); (adj[n] || []).forEach(m => { if (!seen.has(m)) { seen.add(m); q.push(m); } }); }
    return caseData.stations.every(s => seen.has(s.node_id));
  }
  async function closeRoad(ids, why) {
    if (L.busy) { toast("Re-planning in progress — try again in a second."); return; }
    if (!L.on || L.phase !== "vans" || !L.sid) return;
    const now = simTime;
    if (!connectedAfter(ids)) toast("Warning: this closure cuts part of the city off — some stations may become unreachable.", 6000);
    L.busy = true; const wasRunning = isRunning; isRunning = false;
    $("lbl-phase").textContent = "⟳ re-planning…";
    try {
      const resp = await api("/live/" + L.sid + "/close", { edge_ids: ids, at_minute: now });
      simTime = now; applyServer(resp);
      const n = resp.new_reroutes.length;
      toast((why || "Road closed") + " at " + clock(now) + ": " + n + " van route(s) changed · " + $("lbl-compute").textContent, 5000);
    } catch (e) { toast("Re-plan failed: " + e.message, 6000); }
    L.busy = false; isRunning = wasRunning; lastTs = null;
    $("lbl-phase").textContent = "vans · real time";
  }
  // clicks on a road: in live mode they close it now (the original handler would restart from minute 0)
  canvas.parentElement.addEventListener("click", (e) => {
    if (!(L.on && e.target === canvas)) return;
    e.stopPropagation();
    if (drag.moved) { drag.moved = false; return; }
    if (L.phase !== "vans") { toast("Roads can be blocked once the vans are driving."); return; }
    const rect = canvas.getBoundingClientRect(), mx = e.clientX - rect.left, my = e.clientY - rect.top;
    const toPx = getTransform().toPx; let best = null, bestD = 12;
    ROADPAIRS.forEach(pair => {
      const a = NODES[pair.a], b = NODES[pair.b]; if (!a || !b) return;
      const d = distToSeg({ x: mx, y: my }, toPx(a.x_km, a.y_km), toPx(b.x_km, b.y_km));
      if (d < bestD) { bestD = d; best = pair; }
    });
    if (!best) return;
    if (best.ids.every(id => closedAt(simTime).has(id))) { toast("This road is already closed."); return; }
    closeRoad(best.ids, "You blocked " + best.a + "–" + best.b);
  }, true);
  $("btn-accident").onclick = () => {
    if (!(L.on && L.phase === "vans")) { toast("Start the live run first."); return; }
    // a road that some van will enter soon, whose closure keeps the city connected
    const cands = [];
    Object.values(simResult.states || {}).forEach(st => st.traversals.forEach(tv => {
      if (tv.depart_minute > simTime + 0.3 && tv.depart_minute < simTime + 25) {
        const e = EDGES[tv.edge_id], pair = ROADPAIRS.find(p => p.ids.includes(e.id));
        if (pair && !pair.ids.some(id => closedAt(simTime).has(id)) && connectedAfter(pair.ids)) cands.push(pair);
      }
    }));
    if (!cands.length) { toast("No road ahead of the vans can be closed without cutting the city."); return; }
    const p = cands[Math.floor(Math.random() * Math.min(cands.length, 6))];
    closeRoad(p.ids, "💥 Accident on " + p.a + "–" + p.b);
  };

  /* ------------------------------------------------------------ the clock */
  const baseLoop = loop;
  loop = function (ts) {
    if (!L.on) return baseLoop(ts);
    if (lastTs === null) lastTs = ts;
    const dtSec = Math.min(0.1, (ts - lastTs) / 1000); lastTs = ts;
    if (L.phase === "riders") {
      L.riderT = Math.min(RIDER_PHASE_MIN, L.riderT + dtSec * RIDER_PHASE_MIN / RIDER_PHASE_SEC);
      $("lbl-time").textContent = (L.riderT - RIDER_PHASE_MIN).toFixed(1);
      $("lbl-clock").textContent = clock(L.riderT - RIDER_PHASE_MIN);
      if (L.riderT >= RIDER_PHASE_MIN) {
        if (L.ready) beginVans();
        else $("lbl-phase").textContent = "planning the trip…";
      }
    } else if (L.phase === "vans" && isRunning && !L.busy) {
      const speed = parseFloat($("sel-speed").value) || 1;
      const next = simTime + dtSec * speed / 60;                   // 1x = real time: one simulated minute per real minute
      const ev = L.pending[0];
      if (ev && next >= ev.at_minute) {                          // a closure of the case is announced now
        L.pending.shift(); simTime = ev.at_minute;
        closeRoad(ev.edge_ids, "Road closure of the case (" + ev.edge_ids[0] + ")");
      } else {
        simTime = next;
        const ms = simResult.ok ? simResult.metrics.makespan_minutes : 0;
        if (simTime >= ms && !(L.pending.length && L.pending[0].at_minute < ms)) { simTime = ms; finishLive(); }
      }
      updateUI();
      $("lbl-clock").textContent = clock(simTime);
    }
    draw();
    requestAnimationFrame(loop);
  };

  async function finishLive() {
    if (L.phase !== "vans") return;
    L.phase = "done"; isRunning = false; $("btn-play").textContent = "✔ Done"; $("lbl-phase").textContent = "checking with benchmark.py…";
    try {
      const r = await api("/live/" + L.sid + "/finish", {});
      L.finished = r;
      const ev = r.evaluation;
      const ok = ev.ok && ev.complete;
      $("lbl-phase").textContent = ok ? "done ✓" : "done ✗";
      const blob = (o) => URL.createObjectURL(new Blob([JSON.stringify(o, null, 1)], { type: "application/json" }));
      $("live-result").innerHTML =
        '<div class="alloc-row"><span class="alloc-van" style="color:' + (ok ? "var(--green)" : "var(--red)") + '">' + (ok ? "✓" : "✗") + "</span><span class=\"alloc-zones\">Official <code>benchmark.py</code> with the real closure times: " +
        (ev.ok ? "complete " + ev.complete + " · metric 1 " + ev.makespan_minutes.toFixed(1) + " min · metric 2 " + ev.distance_km.toFixed(2) + " km" : "rejected: " + ev.error) + "</span></div>" +
        '<div class="file-row" style="margin-top:8px"><a class="file-btn" download="' + caseData.id + '.live.solution.json" href="' + blob(r.solution) + '">⬇ solution.json</a>' +
        '<a class="file-btn" download="' + caseData.id + '.live.reroutes.json" href="' + blob(r.reroutes) + '">⬇ reroutes.json</a>' +
        '<a class="file-btn" download="' + caseData.id + '.live.case.json" href="' + blob(Object.assign({}, caseData, { events: r.closures })) + '">⬇ case + closures</a></div>' +
        '<div class="empty-note">These three files load into the original vizualizator.html (case + solution + reroute log).</div>';
    } catch (e) { toast("Final check failed: " + e.message, 6000); }
  }

  // play / pause also controls the live clock
  const basePlay = $("btn-play").onclick;
  $("btn-play").onclick = () => {
    if (!L.on) return basePlay();
    if (L.phase === "vans") { isRunning = !isRunning; lastTs = null; $("btn-play").textContent = isRunning ? "⏸ Pause" : "▶ Start"; }
  };
  const baseReset = $("btn-reset").onclick;
  $("btn-reset").onclick = () => { if (L.on) { stopLive(); initSim(true); } else baseReset(); };

  loadCaseList();
})();
