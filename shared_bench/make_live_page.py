"""Build docs/live.html from the shared visualizer (vizualizator.html) without changing the original.

python shared_bench/make_live_page.py

- docs/vizualizator.html: an unchanged copy of the shared visualizer (served by our server as well);
- docs/live.html: the same page plus live mode (docs/live_agent.js), where our agent drives the vans in
  real time and re-plans when a road closes.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "shared" / "vizualizator.html"
DOCS = ROOT / "docs"


def rep(s, a, b):
    assert a in s, a[:60]
    return s.replace(a, b, 1)


def main():
    shutil.copyfile(SRC, DOCS / "vizualizator.html")
    s = SRC.read_text(encoding="utf-8")
    s = rep(s, "<title>Scooter Rebalancing Visualizer</title>",
            "<title>Scooter Rebalancing Visualizer · live: our agent</title>\n"
            "<!-- Built by shared_bench/make_live_page.py from the shared visualizer vizualizator.html.\n"
            "     Only additions: the live-mode controls below and docs/live_agent.js. -->")
    s = rep(s, '<div class="brand"><span class="dot"></span>Scooter Rebalancer</div>',
            '<div class="brand"><span class="dot"></span>Scooter Rebalancer <span style="font-weight:500;opacity:.75">· live: our agent</span></div>')
    s = rep(s, '<button id="btn-reset" class="secondary">↺ Reset</button>',
            '<button id="btn-reset" class="secondary">↺ Reset</button>\n'
            '    <button id="btn-live">🔴 Live: our agent</button>\n'
            '    <button id="btn-accident" class="secondary" title="Block a road that a van is about to use">💥 Random accident</button>\n'
            '    <div class="badge">Phase: <b id="lbl-phase">file replay</b></div>\n'
            '    <div class="badge">Clock: <b id="lbl-clock">—</b></div>\n'
            '    <div class="badge">Planner: <b id="lbl-compute">—</b></div>')
    s = rep(s, '  <div class="card">\n    <h3>1 · Benchmark input</h3>',
            '  <div class="card">\n'
            '    <h3>0 · Live: our agent (A* + annealing)</h3>\n'
            '    <div class="file-row"><select id="sel-case" style="flex:1;min-width:0"><option>loading cases…</option></select></div>\n'
            '    <div class="file-row">Order of stops: <select id="sel-planner">'
            '<option value="sa" selected>simulated annealing</option><option value="ga">genetic algorithm</option></select></div>\n'
            '    <div class="empty-note" id="live-status">Connecting to the server…</div>\n'
            '    <div class="empty-note">1) Customers ride (accelerated) and create the imbalance. 2) The vans drive in real time '
            '(speed 1x = real time). Click a road to block it now: the vans on the road are re-planned (A* paths, annealing '
            'or GA for the order; at night 3x more time). Closures of the case are announced when their minute comes. '
            '3) At the end the official benchmark.py checks the whole trip.</div>\n'
            '    <div id="live-log" style="margin-top:6px"></div>\n'
            '    <div id="live-result" style="margin-top:6px"></div>\n'
            '  </div>\n\n'
            '  <div class="card">\n    <h3>1 · Benchmark input</h3>')
    s = rep(s, "</body>",
            '<div id="live-toast" style="display:none;position:fixed;left:50%;bottom:24px;transform:translateX(-50%);'
            'background:#111827;color:#fff;padding:10px 16px;border-radius:10px;z-index:99;max-width:70vw;font:14px sans-serif"></div>\n'
            '<script src="live_agent.js"></script>\n</body>')
    (DOCS / "live.html").write_text(s, encoding="utf-8", newline="\n")
    print("-> docs/live.html, docs/vizualizator.html")


if __name__ == "__main__":
    main()
