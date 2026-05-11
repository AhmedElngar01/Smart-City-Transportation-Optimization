# 🚦 Cairo Smart Transportation Network Optimization

> **CSE112 — Design and Analysis of Algorithms**
> A full-stack intelligent transportation system that models Cairo's road network as a weighted graph and applies 6 classical algorithms + ML-driven congestion forecasting to solve real-world urban mobility problems.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Project Structure](#project-structure)
- [Algorithms](#algorithms)
- [Data Layer](#data-layer)
- [ML Model](#ml-model)
- [API Endpoints](#api-endpoints)
- [Installation & Setup](#installation--setup)
- [Running the App](#running-the-app)
- [Tech Stack](#tech-stack)

---

## Overview

Cairo Smart Transportation models 14 neighborhoods, 10 important facilities, 27 existing roads, and 14 potential new roads as a weighted, undirected graph. Edge weights are congestion-aware — calculated from real traffic flow data across 4 time periods (morning peak, afternoon, evening peak, night).

The system exposes all algorithms through a FastAPI REST backend and serves an interactive Leaflet.js map frontend.

---

## Features

- **Shortest Path Routing** — Dijkstra and A* with congestion-weighted edges and time-period selection
- **Emergency Vehicle Routing** — A* in emergency mode ignores congestion, clears intersections via greedy preemption
- **Network Planning** — Kruskal MST with priority boosts for critical facilities and high-population corridors
- **Traffic Signal Optimization** — Greedy proportional green-time allocation per intersection
- **Fleet Scheduling** — Dynamic programming to allocate extra buses across routes with diminishing returns
- **Road Maintenance** — 0/1 Knapsack to select roads for repair within a budget
- **ML Traffic Forecasting** — Random Forest + Gradient Boosting ensemble predicts congestion across 24 hours
- **Congestion Hotspot Ranking** — Identifies the most congested roads during peak hours

---

## Project Structure

```
V1/
├── main.py                  # FastAPI app entry point — graph load at startup
├── setup_db.py              # Converts CSV files → SQLite database
├── requirements.txt
│
├── algorithms/
│   ├── graph_loader.py      # Builds in-memory graph, haversine, edge weights
│   ├── dijkstra.py          # Shortest path — min-heap + congestion weighting + cache
│   ├── astar.py             # A* with haversine heuristic + emergency preemption mode
│   ├── mst.py               # Kruskal MST with Union-Find DSU + priority boosts
│   ├── greedy.py            # Traffic signal timing + emergency signal preemption
│   └── dp.py                # Vehicle scheduling DP + 0/1 Knapsack road maintenance
│
├── api/
│   └── routes.py            # 8 REST API endpoints (FastAPI Router, prefix /api)
│
├── data/
│   ├── cairo_transport.db           # SQLite database (10 normalized tables)
│   ├── Neighborhoods_and_Districts.csv
│   ├── Important_Facilities.csv
│   ├── Existing_Roads.csv
│   ├── Potential_New_Roads.csv
│   ├── Traffic_Flow_Patterns.csv
│   ├── Current_Metro_Lines.csv
│   ├── Current_Bus_Routes.csv
│   └── Public_Transportation_Demand.csv
│
├── ml/
│   ├── traffic_ml_model.py          # Ensemble ML training + 24h forecasting
│   ├── traffic_forecast.csv         # Predicted utilisation per road per hour
│   └── congestion_hotspots.csv      # Ranked congestion hotspots at peak hours
│
└── static/
    └── css/
        ├── variables.css    # CSS custom properties (theme tokens)
        ├── base.css         # Global resets, Leaflet overrides
        ├── components.css   # Tabs, buttons, cards, result panels
        ├── layout.css       # Two-panel grid layout (sidebar + map)
        └── animations.css   # Fade-in, slide-up, spinner keyframes
```

---

## Algorithms

### 1. Dijkstra's Shortest Path — `dijkstra.py`

**Time:** `O((V + E) log V)` | **Space:** `O(V + E)`

Finds the congestion-aware shortest path between two nodes using a min-heap priority queue. Edge weights are computed as `distance × (traffic_flow / capacity)` for the selected time period. Results are cached in `_dijkstra_cache` keyed by `(source, target, time_period)`.

```python
def dijkstra(graph, source, target, time_period="morning"):
    pq = [(0.0, 0.0, source, [source])]
    distances = {n: inf for n in graph["nodes"]}
    while pq:
        curr_w, curr_d, curr_node, path = heapq.heappop(pq)
        if curr_node == target:
            return {"path": path, "total_distance": curr_d, ...}
        for nxt in graph["adj"][curr_node]:
            edge_w = get_edge_weight(graph, curr_node, nxt["to"], time_period)
            if curr_w + edge_w < distances[nxt["to"]]:
                heapq.heappush(pq, (curr_w + edge_w, ...))
```

---

### 2. A\* Search — `astar.py`

**Time:** `O((V + E) log V)` — fewer nodes explored in practice | **Space:** `O(V + E)`

Uses the **haversine great-circle distance** as an admissible heuristic: `f(n) = g(n) + h(n)`. Explores significantly fewer nodes than Dijkstra for Cairo's geographic layout.

**Emergency Mode** (`astar_emergency`): Sets all edge weights to `distance × 0.1`, completely ignoring congestion to find the physically fastest route to hospitals (F9) or fire stations (F10).

---

### 3. Kruskal MST + Union-Find DSU — `mst.py`

**Time:** `O(E log E)` | **Space:** `O(V + E)`

Builds the minimum spanning network using Kruskal's algorithm with a Union-Find Disjoint Set Union (path compression + rank-based merge). Applies **priority weight boosts** before sorting:

- Critical facility edges (F9 = Hospital, F10 = Fire Station): `weight × 0.5`
- Both-endpoint population > 300,000: `weight × 0.7`

Supports `use_potential=True/False` to include or exclude proposed new roads.

---

### 4. Greedy Traffic Signal Optimization — `greedy.py`

**Time:** `O(V × degree)` | **Space:** `O(V)`

For each intersection (degree ≥ 3), allocates green-light time proportionally to incoming traffic flow:

```
green_seconds = max(10, round((flow / total_flow × 120) / 5) × 5)
```

**Emergency Preemption** clears all non-path directions along the emergency route, counting delayed vehicles and estimating response time.

---

### 5. DP Vehicle Scheduling — `dp.py`

**Time:** `O(N × B × K)` | **Space:** `O(N × B)`

Allocates 50 extra buses across N routes to maximize total passenger gain. Uses a diminishing returns model:

```
additional_passengers(route, k) = rate × k × (1 − 0.1k)
```

The DP table `dp[i][j]` tracks the best passenger gain using `i` routes with `j` buses remaining, and a `choice[][]` table enables backtracking to recover the allocation.

---

### 6. DP Road Maintenance (0/1 Knapsack) — `dp.py`

**Time:** `O(N × Budget)` | **Space:** `O(N × Budget)`

Selects roads with `condition ≤ 7` for maintenance within a budget. Each road is evaluated as:

- **Cost** = `distance × 20`
- **Benefit** = `(10 − condition) × capacity / 1000`

Classic 0/1 Knapsack — each road can be selected at most once.

---

## Data Layer

| Dataset | Rows | Key Columns |
|---|---|---|
| `Neighborhoods_and_Districts.csv` | 14 | ID, Name, Population, Type, X, Y |
| `Important_Facilities.csv` | 10 | ID, Name, Type, X, Y |
| `Existing_Roads.csv` | 27 | FromID, ToID, Distance(km), Capacity, Condition |
| `Potential_New_Roads.csv` | 14 | FromID, ToID, Distance, Est. Capacity, Cost |
| `Traffic_Flow_Patterns.csv` | 28 | RoadID, Morning Peak, Afternoon, Evening, Night |
| `Current_Metro_Lines.csv` | 3 | LineID, LineName, Stations |
| `Current_Bus_Routes.csv` | 9 | RouteID, Buses, Daily Passengers |
| `Public_Transportation_Demand.csv` | 17 | OriginID, DestID, DailyDemand, Mode |

All CSVs are loaded into `cairo_transport.db` via `setup_db.py`, which creates 10 normalized SQLite tables: `neighborhoods`, `facilities`, `existing_roads`, `potential_roads`, `traffic_patterns`, `metro_lines`, `metro_stations`, `bus_routes`, `bus_stops`, `transit_demand`.

**Virtual Edges:** Isolated facilities with no road connections are automatically linked to their 2 nearest nodes using the Haversine formula, preventing disconnected graph components.

---

## ML Model

**File:** `ml/traffic_ml_model.py`

### Pipeline

1. **Data Loading** — Merges Traffic, Roads, Neighborhoods, and Demand CSVs
2. **Feature Engineering** — 17 features including population density proxy, capacity per km, `is_freeway`, road condition
3. **Temporal Expansion** — 7-day synthetic dataset with weekday multipliers (Friday = 0.85× morning, Saturday = 0.70×) + ±3% Gaussian noise
4. **Cyclical Encoding** — `sin/cos(hour)` and `sin/cos(day_of_week)` to prevent ordinal bias
5. **Ensemble Training** — RandomForest(200 trees) + GradientBoosting(200, lr=0.05) + Ridge, weighted: `0.45 RF + 0.45 GB + 0.10 Ridge`
6. **24h Forecasting** — Predicts utilisation ratio per road across 15 hourly slots
7. **Hotspot Ranking** — Averages peak-hour (8am, 6pm) predictions, labels roads as Free Flow / Moderate / Heavy / Gridlock

### Congestion Labels

| Label | Utilisation |
|---|---|
| Free Flow | < 0.6 |
| Moderate | 0.6 – 0.8 |
| Heavy | 0.8 – 1.0 |
| Gridlock | ≥ 1.0 |

---

## API Endpoints

Base URL: `http://localhost:8000/api`

| Method | Endpoint | Parameters | Description |
|---|---|---|---|
| GET | `/graph` | — | Full graph: nodes, edges, adj, traffic, metro_lines, bus_routes |
| GET | `/mst` | `use_potential`, `time_period` | Kruskal MST — edges, total cost, disconnected nodes |
| GET | `/shortest-path` | `from`, `to`, `time_period`, `algorithm` | Dijkstra or A* path with distance and weight |
| GET | `/emergency` | `from`, `to` | A* emergency mode — fastest route ignoring congestion |
| GET | `/transit-schedule` | — | DP bus allocation per route with passenger gain |
| GET | `/road-maintenance` | `budget` | 0/1 Knapsack — optimal roads to repair within budget |
| GET | `/traffic-signals` | `time_period` | Greedy signal timing — green seconds per direction |
| GET | `/emergency-preemption` | `from`, `to` | Full preemption: route + signal clearing + delayed count |

**Example:**
```bash
# Shortest path from Maadi (1) to Heliopolis (9), evening, using A*
GET /api/shortest-path?from=1&to=9&time_period=evening&algorithm=astar

# Emergency route to hospital
GET /api/emergency?from=8&to=F9

# Road maintenance within budget of 300 units
GET /api/road-maintenance?budget=300
```

---

## Installation & Setup

### Prerequisites

- Python 3.11+
- pip

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/your-username/cairo-transport-optimization.git
cd cairo-transport-optimization/V1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Build the SQLite database from CSV files
python setup_db.py

# 4. (Optional) Run the ML model to regenerate forecasts
cd ml
python traffic_ml_model.py
cd ..
```

**`requirements.txt`**
```
fastapi
uvicorn[standard]
pandas
numpy
scikit-learn
pytest
```

---

## Running the App

```bash
# Start the FastAPI server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Then open your browser at:

- **Interactive Map:** [http://localhost:8000](http://localhost:8000)
- **API Docs (Swagger):** [http://localhost:8000/docs](http://localhost:8000/docs)
- **API Docs (ReDoc):** [http://localhost:8000/redoc](http://localhost:8000/redoc)

### Startup Sequence

On boot, the app:
1. Loads the full graph into memory via `load_graph()`
2. Augments it with metro lines and bus routes from the database
3. Shares the graph with all API route handlers via `api_routes.graph_instance`
4. Mounts static files and serves the Leaflet.js frontend at `/`

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI + Uvicorn |
| Algorithms | Pure Python (heapq, collections) |
| Database | SQLite (via sqlite3) |
| Data Processing | Pandas + NumPy |
| Machine Learning | scikit-learn (RandomForest, GradientBoosting, Ridge) |
| Frontend Map | Leaflet.js |
| Frontend Styling | Vanilla CSS (custom properties, CSS Grid) |
| Testing | pytest |

---

## Course

**CSE112 — Design and Analysis of Algorithms**
