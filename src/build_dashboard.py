#!/usr/bin/env python3
"""Build a static results dashboard."""
import json
import sys
from pathlib import Path

STATS_PATH    = Path("results/stats.json")
MISMATCH_PATH = Path("results/mismatches.json")
OUT_PATH      = Path("results/dashboard.html")


def build_html(stats: dict, mismatches: list) -> str:
    runtimes = stats["runtimes"]
    corpus   = stats["corpus_breakdown"]
    timing   = stats["timing_ms"]
    status   = stats["status_by_runtime"]
    val_cats = stats["validation_error_categories"]
    trap_cats= stats["trap_categories"]


    corpus_labels = list(corpus.keys())
    corpus_ok     = [corpus[t]["ok"]      for t in corpus_labels]
    corpus_trap   = [corpus[t]["trap"]    for t in corpus_labels]
    corpus_valerr = [corpus[t]["val_err"] for t in corpus_labels]
    corpus_error  = [corpus[t].get("error", 0) for t in corpus_labels]


    all_statuses = sorted({s for rt in runtimes for s in status[rt]})
    STATUS_COLORS = {"ok": "#22c55e", "trap": "#f97316", "validation_error": "#ef4444",
                     "runtime_error": "#7c3aed", "timeout": "#94a3b8"}

    status_datasets = []
    for st in all_statuses:
        status_datasets.append({
            "label": st,
            "data":  [status[rt].get(st, 0) for rt in runtimes],
            "backgroundColor": STATUS_COLORS.get(st, "#64748b"),
        })


    timing_mean   = [timing[rt]["mean_ms"]   for rt in runtimes]
    timing_median = [timing[rt]["median_ms"] for rt in runtimes]
    timing_max    = [timing[rt]["max_ms"]    for rt in runtimes]


    wt_vcats = val_cats.get("wasmtime", {})
    vc_labels = list(wt_vcats.keys())
    vc_values = list(wt_vcats.values())


    trap_combined: dict = {}
    for rt in runtimes:
        for cat, cnt in trap_cats.get(rt, {}).items():
            trap_combined[cat] = trap_combined.get(cat, 0) + cnt
    tc_labels = list(trap_combined.keys())
    tc_values = list(trap_combined.values())

    agreement_pct = round(stats["agreement_rate"] * 100, 1)
    n_mismatches  = stats["n_mismatches"]
    n_critical    = stats["n_critical_mismatches"]


    mismatch_rows = ""
    if mismatches:
        for m in mismatches[:50]:
            sev   = m.get("severity", "normal")
            badge = (f'<span class="badge badge-critical">critical</span>'
                     if sev == "critical"
                     else f'<span class="badge badge-normal">normal</span>')
            path  = Path(m.get("wasm_path", "")).name
            sigs  = "; ".join(
                f"{rt}: {sig}" for rt, sig in m.get("signatures", {}).items()
            )
            mismatch_rows += (
                f"<tr><td>{path}</td><td>{badge}</td>"
                f"<td style='font-size:0.8em;color:#94a3b8'>{sigs}</td></tr>\n"
            )
    else:
        mismatch_rows = (
            "<tr><td colspan='3' style='text-align:center;color:#22c55e'>"
            "No mismatches detected</td></tr>"
        )


    j = lambda o: json.dumps(o)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Wasm Differential Tester Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{background:#0f172a;color:#e2e8f0;font-family:'Segoe UI',system-ui,sans-serif;padding:24px}}
  h1{{font-size:1.6rem;margin-bottom:4px;color:#f8fafc}}
  .subtitle{{color:#94a3b8;font-size:.9rem;margin-bottom:28px}}
  .kpi-row{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:16px;margin-bottom:28px}}
  .kpi{{background:#1e293b;border-radius:12px;padding:20px;text-align:center;border:1px solid #334155}}
  .kpi-val{{font-size:2rem;font-weight:700;color:#38bdf8}}
  .kpi-val.green{{color:#22c55e}}.kpi-val.red{{color:#ef4444}}.kpi-val.orange{{color:#f97316}}
  .kpi-label{{font-size:.8rem;color:#94a3b8;margin-top:4px}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:20px;margin-bottom:20px}}
  .card{{background:#1e293b;border-radius:12px;padding:20px;border:1px solid #334155}}
  .card h2{{font-size:1rem;color:#cbd5e1;margin-bottom:16px;border-bottom:1px solid #334155;padding-bottom:8px}}
  canvas{{max-height:280px}}
  table{{width:100%;border-collapse:collapse;font-size:.85rem}}
  th{{text-align:left;color:#94a3b8;padding:6px 8px;border-bottom:1px solid #334155}}
  td{{padding:6px 8px;border-bottom:1px solid #1e293b}}
  .badge{{padding:2px 8px;border-radius:20px;font-size:.75rem;font-weight:600}}
  .badge-critical{{background:#7c1d1d;color:#fca5a5}}
  .badge-normal{{background:#1e3a5f;color:#93c5fd}}
  .full-width{{grid-column:1/-1}}
  footer{{color:#475569;font-size:.75rem;margin-top:24px;text-align:center}}
</style>
</head>
<body>
<h1>Wasm Differential Tester - Campaign Dashboard</h1>
<p class="subtitle">{stats['total_wasm_files']} modules - {stats['total_records']} invocations - {len(runtimes)} runtimes</p>

<div class="kpi-row">
  <div class="kpi">
    <div class="kpi-val">{stats['total_wasm_files']}</div>
    <div class="kpi-label">Wasm modules tested</div>
  </div>
  <div class="kpi">
    <div class="kpi-val">{stats['total_records']}</div>
    <div class="kpi-label">Runtime invocations</div>
  </div>
  <div class="kpi">
    <div class="kpi-val {'green' if agreement_pct == 100 else 'orange'}">{agreement_pct}%</div>
    <div class="kpi-label">Agreement rate</div>
  </div>
  <div class="kpi">
    <div class="kpi-val {'green' if n_mismatches == 0 else 'red'}">{n_mismatches}</div>
    <div class="kpi-label">Mismatches</div>
  </div>
  <div class="kpi">
    <div class="kpi-val {'green' if n_critical == 0 else 'red'}">{n_critical}</div>
    <div class="kpi-label">Critical mismatches</div>
  </div>
  <div class="kpi">
    <div class="kpi-val">{len(runtimes)}</div>
    <div class="kpi-label">Runtimes</div>
  </div>
</div>

<div class="grid">

  <div class="card">
    <h2>Status Distribution by Runtime</h2>
    <canvas id="statusChart"></canvas>
  </div>

  <div class="card">
    <h2>Corpus Coverage</h2>
    <canvas id="corpusChart"></canvas>
  </div>

  <div class="card">
    <h2>Runtime Performance (ms)</h2>
    <canvas id="timingChart"></canvas>
  </div>

  <div class="card">
    <h2>Validation Error Subcategories (wasmtime)</h2>
    <canvas id="valcatChart"></canvas>
  </div>

  <div class="card">
    <h2>Trap Subcategories (all runtimes)</h2>
    <canvas id="trapcatChart"></canvas>
  </div>

  <div class="card full-width">
    <h2>Mismatches ({n_mismatches})</h2>
    <table>
      <thead><tr><th>Module</th><th>Severity</th><th>Signatures</th></tr></thead>
      <tbody>{mismatch_rows}</tbody>
    </table>
  </div>

</div>

<footer>Generated by <code>src/build_dashboard.py</code></footer>

<script>
const RUNTIME_COLORS = {{"chrome":"#4285f4","firefox":"#ff6611","wasmer":"#7c3aed","wasmtime":"#0ea5e9"}};
const runtimes = {j(runtimes)};

new Chart(document.getElementById('statusChart'), {{
  type: 'bar',
  data: {{
    labels: runtimes,
    datasets: {j(status_datasets)}
  }},
  options: {{
    plugins: {{legend: {{labels: {{color:'#cbd5e1'}}}}}},
    scales: {{
      x: {{stacked:true, ticks:{{color:'#94a3b8'}}, grid:{{color:'#1e293b'}}}},
      y: {{stacked:true, ticks:{{color:'#94a3b8'}}, grid:{{color:'#334155'}}}}
    }}
  }}
}});

new Chart(document.getElementById('corpusChart'), {{
  type: 'bar',
  data: {{
    labels: {j(corpus_labels)},
    datasets: [
      {{label:'ok',       data:{j(corpus_ok)},     backgroundColor:'#22c55e'}},
      {{label:'trap',     data:{j(corpus_trap)},   backgroundColor:'#f97316'}},
      {{label:'val_err',  data:{j(corpus_valerr)}, backgroundColor:'#ef4444'}},
      {{label:'error',    data:{j(corpus_error)},  backgroundColor:'#64748b'}},
    ]
  }},
  options: {{
    indexAxis: 'y',
    plugins: {{legend: {{labels: {{color:'#cbd5e1'}}}}}},
    scales: {{
      x: {{stacked:true, ticks:{{color:'#94a3b8'}}, grid:{{color:'#334155'}}}},
      y: {{stacked:true, ticks:{{color:'#94a3b8'}}, grid:{{color:'#1e293b'}}}}
    }}
  }}
}});

new Chart(document.getElementById('timingChart'), {{
  type: 'bar',
  data: {{
    labels: runtimes,
    datasets: [
      {{label:'mean',   data:{j(timing_mean)},   backgroundColor:'#38bdf8'}},
      {{label:'median', data:{j(timing_median)}, backgroundColor:'#818cf8'}},
      {{label:'max',    data:{j(timing_max)},    backgroundColor:'#f472b6'}},
    ]
  }},
  options: {{
    plugins: {{legend: {{labels: {{color:'#cbd5e1'}}}}}},
    scales: {{
      x: {{ticks:{{color:'#94a3b8'}}, grid:{{color:'#1e293b'}}}},
      y: {{ticks:{{color:'#94a3b8'}}, grid:{{color:'#334155'}}}}
    }}
  }}
}});

new Chart(document.getElementById('valcatChart'), {{
  type: 'doughnut',
  data: {{
    labels: {j(vc_labels)},
    datasets: [{{
      data: {j(vc_values)},
      backgroundColor: ['#38bdf8','#818cf8','#f472b6','#fb923c','#34d399','#a78bfa']
    }}]
  }},
  options: {{
    plugins: {{legend: {{labels: {{color:'#cbd5e1'}}}}}}
  }}
}});

new Chart(document.getElementById('trapcatChart'), {{
  type: 'doughnut',
  data: {{
    labels: {j(tc_labels)},
    datasets: [{{
      data: {j(tc_values)},
      backgroundColor: ['#f97316','#ef4444','#a78bfa','#34d399','#38bdf8']
    }}]
  }},
  options: {{
    plugins: {{legend: {{labels: {{color:'#cbd5e1'}}}}}}
  }}
}});
</script>
</body>
</html>
"""
    return html


def main() -> None:
    if not STATS_PATH.exists():
        raise SystemExit(f"Missing {STATS_PATH}. Run src/statistical_report.py first.")
    if not MISMATCH_PATH.exists():
        raise SystemExit(f"Missing {MISMATCH_PATH}. Run src/analyze_campaign.py first.")

    stats     = json.loads(STATS_PATH.read_text(encoding="utf-8"))
    mismatches= json.loads(MISMATCH_PATH.read_text(encoding="utf-8"))

    html = build_html(stats, mismatches)
    OUT_PATH.write_text(html, encoding="utf-8")
    print(f"Wrote: {OUT_PATH}")
    print(f"  Open in browser: {OUT_PATH.resolve()}")


if __name__ == "__main__":
    main()
