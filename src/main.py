import base64
import io
import json
import math
import threading
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pulp
from flask import Flask, request, jsonify

app = Flask(__name__)
_stop_event = threading.Event()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_K(n, Q=15, utilization=0.75):
    """Calcule le nombre minimal de véhicules pour un taux d'utilisation donné."""
    avg_demand = (1 + Q // 2) / 2
    return max(2, math.ceil(n * avg_demand / (Q * utilization)))


def generate_instance(n, K, Q, seed=0):
    """Génère une instance CVRP aléatoire."""
    rng = np.random.default_rng(seed)
    coords = rng.uniform(0, 100, size=(n + 1, 2))
    demands = rng.integers(1, Q // 2 + 1, size=n)
    diff = coords[:, None, :] - coords[None, :, :]
    t = np.linalg.norm(diff, axis=2)
    return coords, demands, t


# ---------------------------------------------------------------------------
# PLNE
# ---------------------------------------------------------------------------

def solve_cvrp(coords, demands, t, K, Q, time_limit=180):
    """Résout une instance CVRP avec la formulation PLNE 3-index via PuLP/CBC."""
    n = len(demands)
    V = list(range(n + 1))
    C = list(range(1, n + 1))
    Kset = list(range(K))

    prob = pulp.LpProblem("CVRP", pulp.LpMinimize)

    x = {
        (i, j, k): pulp.LpVariable(f"x_{i}_{j}_{k}", cat="Binary")
        for i in V for j in V for k in Kset if i != j
    }
    u = {
        (i, k): pulp.LpVariable(f"u_{i}_{k}", lowBound=0, cat="Continuous")
        for i in V for k in Kset
    }

    prob += pulp.lpSum(t[i][j] * x[i, j, k] for i in V for j in V for k in Kset if i != j)

    for j in C:
        prob += pulp.lpSum(x[i, j, k] for i in V for k in Kset if i != j) == 1

    for j in V:
        for k in Kset:
            prob += (
                pulp.lpSum(x[i, j, k] for i in V if i != j)
                == pulp.lpSum(x[j, i, k] for i in V if i != j)
            )

    for k in Kset:
        prob += pulp.lpSum(x[0, j, k] for j in C) <= 1

    for k in Kset:
        prob += (
            pulp.lpSum(demands[j - 1] * x[i, j, k] for j in C for i in V if i != j) <= Q
        )

    for k in Kset:
        prob += u[0, k] == 0
    for i in V:
        for j in C:
            if i != j:
                for k in Kset:
                    prob += u[i, k] - u[j, k] + Q * x[i, j, k] <= Q - demands[j - 1]
    for j in C:
        for k in Kset:
            prob += u[j, k] >= demands[j - 1]
            prob += u[j, k] <= Q

    start = time.perf_counter()
    prob.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=time_limit))
    elapsed = time.perf_counter() - start

    routes = []
    for k in Kset:
        route = []
        current = 0
        visited = set()
        while True:
            next_node = next(
                (j for j in V if j != current and j not in visited
                 and (current, j, k) in x and pulp.value(x[current, j, k]) > 0.5),
                None,
            )
            if next_node is None or next_node == 0:
                break
            route.append(next_node)
            visited.add(next_node)
            current = next_node
        if route:
            routes.append(route)

    return {
        "status": pulp.constants.LpSolution[prob.sol_status],
        "routes": routes,
        "cost": pulp.value(prob.objective),
        "time_s": elapsed,
    }


# ---------------------------------------------------------------------------
# SA
# ---------------------------------------------------------------------------

def route_cost(route, t):
    """Calcule le coût total d'une route (aller-retour dépôt)."""
    if not route:
        return 0.0
    cost = t[0][route[0]]
    for a, b in zip(route[:-1], route[1:]):
        cost += t[a][b]
    cost += t[route[-1]][0]
    return float(cost)


def solution_cost(routes, t):
    """Calcule le coût total d'une solution CVRP."""
    return sum(route_cost(r, t) for r in routes)


def greedy_init(coords, demands, t, K, Q):
    """Construit une solution initiale par heuristique du plus proche voisin."""
    unassigned = set(range(1, len(demands) + 1))
    routes = []

    for _ in range(K):
        if not unassigned:
            routes.append([])
            continue
        route = []
        load = 0
        current = 0

        while unassigned:
            candidates = [c for c in unassigned if load + demands[c - 1] <= Q]
            if not candidates:
                break
            next_c = min(candidates, key=lambda c: t[current][c])
            route.append(next_c)
            load += demands[next_c - 1]
            unassigned.discard(next_c)
            current = next_c

        routes.append(route)

    if unassigned:
        routes[-1].extend(sorted(unassigned))

    return routes


def _relocate(routes, demands, t, Q, rng):
    non_empty = [i for i, r in enumerate(routes) if r]
    if len(non_empty) < 2:
        return None
    src_idx = int(rng.choice(non_empty))
    src_route = routes[src_idx]
    client_pos = int(rng.integers(0, len(src_route)))
    client = src_route[client_pos]
    eligible_dst = [
        i for i in range(len(routes))
        if i != src_idx and sum(demands[c - 1] for c in routes[i]) + demands[client - 1] <= Q
    ]
    if not eligible_dst:
        return None
    dst_idx = int(rng.choice(eligible_dst))
    ins_pos = int(rng.integers(0, len(routes[dst_idx]) + 1))
    new_routes = [list(r) for r in routes]
    new_routes[src_idx].pop(client_pos)
    new_routes[dst_idx].insert(ins_pos, client)
    return new_routes


def _swap(routes, demands, t, Q, rng):
    non_empty = [i for i, r in enumerate(routes) if r]
    if len(non_empty) < 2:
        return None
    indices = [int(i) for i in rng.choice(non_empty, size=2, replace=False)]
    r1_idx, r2_idx = indices[0], indices[1]
    r1, r2 = routes[r1_idx], routes[r2_idx]
    c1_pos = int(rng.integers(0, len(r1)))
    c2_pos = int(rng.integers(0, len(r2)))
    c1, c2 = r1[c1_pos], r2[c2_pos]
    load1_after = sum(demands[c - 1] for c in r1) - demands[c1 - 1] + demands[c2 - 1]
    load2_after = sum(demands[c - 1] for c in r2) - demands[c2 - 1] + demands[c1 - 1]
    if load1_after > Q or load2_after > Q:
        return None
    new_routes = [list(r) for r in routes]
    new_routes[r1_idx][c1_pos] = c2
    new_routes[r2_idx][c2_pos] = c1
    return new_routes


def _two_opt_intra(routes, demands, t, Q, rng):
    eligible = [i for i, r in enumerate(routes) if len(r) >= 2]
    if not eligible:
        return None
    route_idx = int(rng.choice(eligible))
    route = routes[route_idx]
    n = len(route)
    i = int(rng.integers(0, n - 1))
    j = int(rng.integers(i + 1, n))
    new_routes = [list(r) for r in routes]
    new_routes[route_idx][i: j + 1] = route[i: j + 1][::-1]
    return new_routes


_OPERATORS = {"relocate": _relocate, "swap": _swap, "2opt": _two_opt_intra}


def sa_neighbor(routes, demands, t, Q, operator, rng):
    """Génère une solution voisine en appliquant l'opérateur spécifié."""
    return _OPERATORS[operator](routes, demands, t, Q, rng)


def solve_cvrp_sa(coords, demands, t, K, Q, T0=500.0, alpha=0.95, L=100, R=20,
                  max_iter=10_000, seed=0):
    """Résout une instance CVRP par Recuit Simulé."""
    rng = np.random.default_rng(seed)
    operators = list(_OPERATORS.keys())

    current = greedy_init(coords, demands, t, K, Q)
    current_cost = solution_cost(current, t)
    best = [list(r) for r in current]
    best_cost = current_cost

    T = T0
    history = [(0, T, current_cost, best_cost)]
    no_improve_levels = 0
    iteration = 0
    start = time.perf_counter()

    while iteration < max_iter and not _stop_event.is_set():
        improved_this_level = False
        for _ in range(L):
            if iteration >= max_iter or _stop_event.is_set():
                break
            iteration += 1
            op = operators[int(rng.integers(0, len(operators)))]
            neighbor = sa_neighbor(current, demands, t, Q, op, rng)
            if neighbor is None:
                continue
            neighbor_cost = solution_cost(neighbor, t)
            delta = neighbor_cost - current_cost
            if delta < 0 or rng.random() < np.exp(-delta / max(T, 1e-10)):
                current = neighbor
                current_cost = neighbor_cost
                if current_cost < best_cost:
                    best = [list(r) for r in current]
                    best_cost = current_cost
                    improved_this_level = True
            history.append((iteration, T, current_cost, best_cost))
        T = alpha * T
        if improved_this_level:
            no_improve_levels = 0
        else:
            no_improve_levels += 1
        if no_improve_levels >= R:
            current = [list(r) for r in best]
            current_cost = best_cost
            T = T0 / 2.0
            no_improve_levels = 0

    stopped = _stop_event.is_set()
    return {
        "routes": best,
        "cost": best_cost,
        "time_s": time.perf_counter() - start,
        "history": history,
        "stopped": stopped,
    }


# ---------------------------------------------------------------------------
# Plots
# ---------------------------------------------------------------------------

COLORS = [
    "#FF6B2B", "#2B7FFF", "#2BBF6B", "#BF2B7F", "#BFB22B",
    "#2BBFBF", "#7F2BBF", "#FF2B2B", "#2BFF8B", "#FF9F2B",
]


def fig_to_b64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=110)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode()


def plot_solution_web(coords, demands, routes, title="Solution CVRP"):
    """Retourne une figure matplotlib de la solution CVRP."""
    fig, ax = plt.subplots(figsize=(7, 6))

    ax.scatter(*coords[0], marker="*", s=400, c="#FF6B2B", zorder=5, label="Dépôt")
    ax.annotate("Dépôt", coords[0], textcoords="offset points",
                xytext=(8, 5), fontsize=9, color="#333", fontweight="bold")

    for i in range(1, len(coords)):
        ax.scatter(*coords[i], c="#555", s=80, zorder=4)
        ax.annotate(f"{i} (q={demands[i-1]})", coords[i],
                    textcoords="offset points", xytext=(4, 3),
                    fontsize=7, color="#444")

    for k, route in enumerate(routes):
        color = COLORS[k % len(COLORS)]
        full = [0] + route + [0]
        for a, b in zip(full[:-1], full[1:]):
            ax.annotate(
                "", xy=coords[b], xytext=coords[a],
                arrowprops=dict(arrowstyle="->", color=color, lw=1.8, alpha=0.85),
            )
        load = sum(demands[c - 1] for c in route)
        ax.plot([], [], color=color, lw=2.5, label=f"Véhicule {k+1} - charge {load}")

    ax.legend(loc="upper left", fontsize=8)
    ax.set_title(title, fontsize=11, pad=10)
    ax.grid(True, alpha=0.2)
    fig.tight_layout()
    return fig


def plot_convergence_web(history, title="Convergence - Recuit Simulé"):
    """Retourne une figure matplotlib de la courbe de convergence SA."""
    iters = [h[0] for h in history]
    temps = [h[1] for h in history]
    curr_costs = [h[2] for h in history]
    best_costs = [h[3] for h in history]

    fig, ax1 = plt.subplots(figsize=(9, 4))
    ax1.plot(iters, curr_costs, alpha=0.3, color="steelblue", linewidth=0.6, label="Coût courant")
    ax1.plot(iters, best_costs, color="#2BBF6B", linewidth=1.8, label="Meilleur coût")
    ax1.set_xlabel("Itération")
    ax1.set_ylabel("Coût")
    ax1.legend(loc="upper right", fontsize=9)

    ax2 = ax1.twinx()
    ax2.plot(iters, temps, color="#FF6B2B", linewidth=1.0, alpha=0.7, linestyle="--",
             label="Température")
    ax2.set_ylabel("Température T", color="#FF6B2B")
    ax2.tick_params(axis="y", labelcolor="#FF6B2B")

    ax1.set_title(title, fontsize=11)
    ax1.grid(True, alpha=0.2)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Routes Flask
# ---------------------------------------------------------------------------

HTML = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<title>CVRP Solver</title>
<style>
  :root { --orange: #FF6B2B; --bg: #f4f4f4; --card: #ffffff; --border: #e0e0e0; --text: #1a1a1a; --muted: #777; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: var(--bg); color: var(--text); font-family: 'Segoe UI', sans-serif; font-size: 14px; }
  header { background: #fff; border-bottom: 2px solid var(--orange); padding: 18px 32px; display: flex; align-items: center; gap: 14px; box-shadow: 0 1px 4px rgba(0,0,0,.06); }
  header h1 { font-size: 20px; font-weight: 600; letter-spacing: .5px; }
  header span.tag { background: var(--orange); color: #fff; font-size: 10px; font-weight: 700; padding: 2px 8px; border-radius: 99px; text-transform: uppercase; }
  main { max-width: 900px; margin: 32px auto; padding: 0 24px; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 24px; margin-bottom: 24px; box-shadow: 0 1px 3px rgba(0,0,0,.05); }
  .card h2 { font-size: 13px; text-transform: uppercase; letter-spacing: 1px; color: var(--orange); margin-bottom: 18px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); gap: 14px; }
  label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 5px; }
  input[type=number], input[type=text] {
    width: 100%; background: #fafafa; border: 1px solid var(--border); border-radius: 6px;
    color: var(--text); padding: 8px 10px; font-size: 14px; outline: none; transition: border .2s;
  }
  input:focus { border-color: var(--orange); }
  .methods { display: flex; gap: 12px; margin-bottom: 6px; }
  .method-btn { flex: 1; padding: 10px; border: 2px solid var(--border); border-radius: 8px;
    background: #fafafa; color: var(--muted); cursor: pointer; font-size: 14px; font-weight: 600;
    text-align: center; transition: all .2s; user-select: none; }
  .method-btn.active { border-color: var(--orange); color: var(--orange); background: #fff4ef; }
  #sa-params { display: block; }
  #plne-params { display: none; }
  #btn-solve {
    width: 100%; padding: 14px; background: var(--orange); color: #fff;
    border: none; border-radius: 8px; font-size: 15px; font-weight: 700;
    cursor: pointer; letter-spacing: .5px; transition: opacity .2s;
  }
  #btn-solve:disabled { opacity: .5; cursor: not-allowed; }
  #btn-stop { display:none; width:100%; margin-top:10px; padding:11px; background:#fff; color:#c0392b;
    border:2px solid #e74c3c; border-radius:8px; font-size:14px; font-weight:700; cursor:pointer; transition:background .2s; }
  #btn-stop:hover { background:#fff0f0; }
  .progress-wrap { margin-top: 14px; height: 6px; background: #ede0db; border-radius: 99px; overflow: hidden; display: none; }
  .progress-bar { height: 100%; width: 30%; background: var(--orange); border-radius: 99px; animation: slide 1.2s linear infinite; }
  @keyframes slide { 0%{transform:translateX(-100%)} 100%{transform:translateX(400%)} }
  .plne-warning { display:none; margin-top:10px; padding:8px 12px; background:#fff8f0; border:1px solid #ffd5a0;
    border-radius:6px; font-size:12px; color:#b05800; }
  #results { display: none; }
  .stats { display: flex; gap: 20px; flex-wrap: wrap; margin-bottom: 18px; }
  .stat { background: #fff4ef; border: 1px solid #ffd5c2; border-radius: 8px; padding: 12px 18px; min-width: 140px; }
  .stat .val { font-size: 22px; font-weight: 700; color: var(--orange); }
  .stat .lbl { font-size: 11px; color: var(--muted); margin-top: 2px; }
  .routes-list { font-size: 12px; color: var(--muted); line-height: 1.8; margin-bottom: 14px; }
  .routes-list b { color: var(--text); }
  img.graph { width: 100%; border-radius: 8px; margin-top: 4px; border: 1px solid var(--border); }
  #error-box { display:none; background:#fff0f0; border:1px solid #f5a0a0; border-radius:8px;
    padding:12px 16px; color:#c0392b; font-size:13px; margin-top:14px; }
</style>
</head>
<body>
<header>
  <h1>CVRP Solver</h1>
  <span class="tag">Présentation</span>
</header>
<main>
  <div class="card">
    <h2>Paramètres de l'instance</h2>
    <div class="grid">
      <div><label>Clients (n)</label><input type="number" id="n" value="8" min="2" max="30"></div>
      <div><label>Capacité véhicule (Q)</label><input type="number" id="Q" value="15" min="5" max="50"></div>
      <div><label>Véhicules (K, vide = auto)</label><input type="number" id="K" placeholder="auto" min="1" max="20"></div>
      <div><label>Seed</label><input type="number" id="seed" value="0" min="0"></div>
    </div>
  </div>

  <div class="card">
    <h2>Méthode de résolution</h2>
    <div class="methods">
      <div class="method-btn active" id="btn-sa" onclick="setMethod('SA')">Recuit Simulé (SA)</div>
      <div class="method-btn" id="btn-plne" onclick="setMethod('PLNE')">PLNE (exact)</div>
    </div>

    <div id="sa-params">
      <div class="grid" style="margin-top:14px">
        <div><label>T₀ - température initiale</label><input type="number" id="T0" value="500" min="1"></div>
        <div><label>α - refroidissement</label><input type="number" id="alpha" value="0.95" min="0.01" max="0.999" step="0.01"></div>
        <div><label>L - iter/palier</label><input type="number" id="L" value="100" min="1"></div>
        <div><label>R - paliers sans amélio.</label><input type="number" id="R" value="20" min="1"></div>
        <div><label>max_iter - budget total</label><input type="number" id="max_iter" value="10000" min="100"></div>
      </div>
    </div>
    <div id="plne-params">
      <div class="grid" style="margin-top:14px">
        <div><label>Limite de temps (s)</label><input type="number" id="time_limit" value="60" min="5" max="600"></div>
      </div>
      <div class="plne-warning" id="plne-warning">&#9888; PLNE est limité à <strong>12 clients maximum</strong>. Au-delà, le temps de résolution explose.</div>
    </div>
  </div>

  <div class="card">
    <button id="btn-solve" onclick="solve()">Résoudre</button>
    <button id="btn-stop" onclick="stopSolve()">&#x25A0; Arrêter</button>
    <div class="progress-wrap" id="progress-wrap"><div class="progress-bar"></div></div>
    <div id="error-box"></div>
  </div>

  <div class="card" id="results">
    <h2>Résultats</h2>
    <div class="stats" id="stats"></div>
    <div class="routes-list" id="routes-list"></div>
    <img class="graph" id="img-solution" src="" alt="Solution">
    <img class="graph" id="img-convergence" src="" alt="Convergence" style="margin-top:16px;display:none">
  </div>
</main>

<script>
  let currentMethod = 'SA';

  function setMethod(m) {
    currentMethod = m;
    document.getElementById('btn-sa').classList.toggle('active', m === 'SA');
    document.getElementById('btn-plne').classList.toggle('active', m === 'PLNE');
    document.getElementById('sa-params').style.display = m === 'SA' ? 'block' : 'none';
    document.getElementById('plne-params').style.display = m === 'PLNE' ? 'block' : 'none';
    const nInput = document.getElementById('n');
    const warn = document.getElementById('plne-warning');
    if (m === 'PLNE') {
      nInput.max = 12;
      if (parseInt(nInput.value) > 12) nInput.value = 12;
      warn.style.display = 'block';
    } else {
      nInput.max = 30;
      warn.style.display = 'none';
    }
  }

  function v(id) { return document.getElementById(id).value; }
  function vi(id) { const val = v(id); return val === '' ? null : parseInt(val); }
  function vf(id) { return parseFloat(v(id)); }

  function setLoading(on) {
    document.getElementById('btn-solve').disabled = on;
    document.getElementById('btn-stop').style.display = on && currentMethod === 'SA' ? 'block' : 'none';
    document.getElementById('progress-wrap').style.display = on ? 'block' : 'none';
  }

  async function stopSolve() {
    await fetch('/stop', { method: 'POST' });
  }

  async function solve() {
    const errBox = document.getElementById('error-box');
    errBox.style.display = 'none';

    const n = vi('n'), Q = vi('Q'), seed = vi('seed') ?? 0;
    const K = vi('K');

    if (currentMethod === 'PLNE' && n > 12) {
      errBox.textContent = 'PLNE est limité à 12 clients maximum.';
      errBox.style.display = 'block';
      return;
    }

    const params = { n, Q, seed, K, method: currentMethod };
    if (currentMethod === 'SA') {
      params.T0 = vf('T0');
      params.alpha = vf('alpha');
      params.L = vi('L');
      params.R = vi('R');
      params.max_iter = vi('max_iter');
    } else {
      params.time_limit = vi('time_limit');
    }

    setLoading(true);
    document.getElementById('results').style.display = 'none';

    try {
      const resp = await fetch('/solve', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(params),
      });
      const data = await resp.json();

      if (data.error) throw new Error(data.error);

      const stoppedBadge = data.stopped ? ' <span style="font-size:11px;color:#c0392b">(arrêté)</span>' : '';
      const statsEl = document.getElementById('stats');
      statsEl.innerHTML = `
        <div class="stat"><div class="val">${data.cost.toFixed(1)}</div><div class="lbl">Coût total</div></div>
        <div class="stat"><div class="val">${data.time_s.toFixed(2)} s</div><div class="lbl">Temps d'exécution</div></div>
        <div class="stat"><div class="val">${data.routes.length}</div><div class="lbl">Routes utilisées</div></div>
        <div class="stat"><div class="val">${data.status}${stoppedBadge}</div><div class="lbl">Statut</div></div>
      `;

      const routesEl = document.getElementById('routes-list');
      routesEl.innerHTML = data.routes.map((r, i) =>
        `<div>Véhicule ${i+1} : <b>dépôt → ${r.join(' → ')} → dépôt</b></div>`
      ).join('');

      document.getElementById('img-solution').src = 'data:image/png;base64,' + data.img_solution;

      const imgConv = document.getElementById('img-convergence');
      if (data.img_convergence) {
        imgConv.src = 'data:image/png;base64,' + data.img_convergence;
        imgConv.style.display = 'block';
      } else {
        imgConv.style.display = 'none';
      }

      document.getElementById('results').style.display = 'block';
    } catch (e) {
      errBox.textContent = 'Erreur : ' + e.message;
      errBox.style.display = 'block';
    } finally {
      setLoading(false);
    }
  }
</script>
</body>
</html>
"""


@app.get("/")
def index():
    return HTML, 200, {"Content-Type": "text/html; charset=utf-8"}


@app.post("/stop")
def stop():
    _stop_event.set()
    return jsonify({"ok": True})


@app.post("/solve")
def solve():
    _stop_event.clear()
    try:
        params = request.get_json(force=True)

        n = int(params["n"])
        Q = int(params["Q"])
        seed = int(params.get("seed", 0))
        K_raw = params.get("K")
        K = int(K_raw) if K_raw else get_K(n, Q)
        method = params.get("method", "SA")

        if method == "PLNE" and n > 12:
            return jsonify({"error": "PLNE est limité à 12 clients maximum."}), 400

        coords, demands, t = generate_instance(n, K, Q, seed)

        if method == "PLNE":
            time_limit = int(params.get("time_limit", 60))
            res = solve_cvrp(coords, demands, t, K, Q, time_limit)
            img_conv = None
            res.setdefault("status", "Solution Found")
            res["stopped"] = False
        else:
            T0 = float(params.get("T0", 500))
            alpha = float(params.get("alpha", 0.95))
            L = int(params.get("L", 100))
            R = int(params.get("R", 20))
            max_iter = int(params.get("max_iter", 10_000))
            res = solve_cvrp_sa(coords, demands, t, K, Q, T0, alpha, L, R, max_iter, seed)
            status_label = "Arrêté" if res.get("stopped") else "Solution SA"
            res["status"] = status_label
            fig_conv = plot_convergence_web(
                res["history"],
                title=f"Convergence SA — n={n}, K={K}, T0={T0}, alpha={alpha}"
            )
            img_conv = fig_to_b64(fig_conv)

        routes = res["routes"]
        cost = res["cost"]
        if cost is None:
            return jsonify({"error": f"Pas de solution trouvée ({res['status']})"})

        fig_sol = plot_solution_web(
            coords, demands, routes,
            title=f"CVRP — {method} | n={n}, K={K}, Q={Q}, seed={seed} | coût={cost:.1f}"
        )
        img_sol = fig_to_b64(fig_sol)

        return jsonify({
            "status": res["status"],
            "cost": float(cost),
            "time_s": float(res["time_s"]),
            "routes": routes,
            "img_solution": img_sol,
            "img_convergence": img_conv,
            "stopped": res.get("stopped", False),
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=False, port=5000)
