"""
Dynamic Programming Solutions:
1. Vehicle Scheduling — maximize passengers with diminishing returns DP.
2. Road Maintenance — 0/1 Knapsack for budget-constrained maintenance.
"""
import sqlite3

def schedule_vehicles(db_path: str) -> dict:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    c.execute("SELECT route_id, buses_assigned, daily_passengers FROM bus_routes ORDER BY route_id")
    routes = c.fetchall()
    conn.close()
    
    n_routes = len(routes)
    total_buses = 50
    
    def additional_passengers(route, k):
        rate = route["daily_passengers"] / route["buses_assigned"]
        return rate * k * (1 - 0.1 * k)
        
    dp = [[0.0] * (total_buses + 1) for _ in range(n_routes + 1)]
    choice = [[0] * (total_buses + 1) for _ in range(n_routes + 1)]
    
    for i in range(1, n_routes + 1):
        route = routes[i-1]
        for j in range(total_buses + 1):
            max_val = -1
            best_k = 0
            for k in range(min(5, j) + 1):
                val = dp[i-1][j-k] + additional_passengers(route, k)
                if val > max_val:
                    max_val = val
                    best_k = k
            dp[i][j] = max_val
            choice[i][j] = best_k
            
    allocations = []
    rem_buses = total_buses
    for i in range(n_routes, 0, -1):
        k = choice[i][rem_buses]
        route = routes[i-1]
        allocations.append({
            "route_id": route["route_id"],
            "extra_buses": k,
            "additional_passengers": int(round(additional_passengers(route, k))),
            "new_total_buses": route["buses_assigned"] + k
        })
        rem_buses -= k
        
    allocations.reverse()
    
    total_additional = sum(a["additional_passengers"] for a in allocations)
    total_base_passengers = sum(r["daily_passengers"] for r in routes)
    improvement = (total_additional / total_base_passengers) * 100 if total_base_passengers > 0 else 0.0
    
    return {
        "total_extra_buses": total_buses,
        "allocations": allocations,
        "total_additional_passengers": int(total_additional),
        "improvement_percent": round(improvement, 2)
    }

def road_maintenance(db_path: str, budget: int = 500) -> dict:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    c.execute("SELECT from_id, to_id, distance, capacity, condition FROM existing_roads WHERE condition <= 7")
    roads = c.fetchall()
    conn.close()
    
    items = []
    for r in roads:
        cost = int(round(r["distance"] * 20))
        benefit = int(round((10 - r["condition"]) * r["capacity"] / 1000.0))
        items.append({
            "from_id": r["from_id"],
            "to_id": r["to_id"],
            "condition": r["condition"],
            "distance": float(r["distance"]),
            "cost": float(cost),
            "benefit": float(benefit)
        })
        
    n = len(items)
    dp = [[0] * (budget + 1) for _ in range(n + 1)]
    
    for i in range(1, n + 1):
        item = items[i-1]
        w = int(item["cost"])
        v = int(item["benefit"])
        for j in range(budget + 1):
            if w <= j:
                dp[i][j] = max(dp[i-1][j], dp[i-1][j-w] + v)
            else:
                dp[i][j] = dp[i-1][j]
                
    selected = []
    curr_budget = budget
    total_cost = 0.0
    total_benefit = 0.0
    
    for i in range(n, 0, -1):
        if dp[i][curr_budget] != dp[i-1][curr_budget]:
            item = items[i-1]
            selected.append(item)
            curr_budget -= int(item["cost"])
            total_cost += item["cost"]
            total_benefit += item["benefit"]
            
    return {
        "budget": budget,
        "selected_roads": selected,
        "total_cost": float(total_cost),
        "total_benefit": float(total_benefit),
        "roads_maintained": len(selected)
    }
