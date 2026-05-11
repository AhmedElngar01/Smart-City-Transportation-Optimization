"""
Greedy Optimization Solutions:
1. Traffic Signal Timing — proportional green-light allocation.
2. Emergency Preemption — full signal clearance along emergency route.
"""
from .astar import astar_emergency

def optimize_traffic_signals(graph: dict, time_period: str = "morning") -> dict:
    intersections = []
    for node_id, neighbors in graph["adj"].items():
        if len(neighbors) >= 3:
            total_flow = 0
            edges_flow = []
            for nxt in neighbors:
                nxt_id = nxt["to"]
                key = f"{node_id}-{nxt_id}"
                flow = graph["traffic"].get(key, {}).get(time_period, 0)
                if flow == 0:
                    key = f"{nxt_id}-{node_id}"
                    flow = graph["traffic"].get(key, {}).get(time_period, 0)
                
                total_flow += flow
                edges_flow.append({
                    "from_node": nxt_id,
                    "from_name": graph["nodes"][nxt_id]["name"],
                    "flow": flow
                })
                
            if total_flow == 0:
                continue
                
            edges_flow.sort(key=lambda x: x["flow"], reverse=True)
            
            signal_timings = []
            for ef in edges_flow:
                raw_green = (ef["flow"] / total_flow) * 120
                green_sec = max(10, round(raw_green / 5.0) * 5)
                signal_timings.append({
                    "from_node": ef["from_node"],
                    "from_name": ef["from_name"],
                    "flow": ef["flow"],
                    "green_seconds": int(green_sec)
                })
                
            intersections.append({
                "node_id": node_id,
                "node_name": graph["nodes"][node_id]["name"],
                "total_incoming_flow": total_flow,
                "signal_timings": signal_timings
            })
            
    return {
        "time_period": time_period,
        "intersections": intersections,
        "total_intersections_optimized": len(intersections)
    }

def emergency_preemption(graph: dict, emergency_source: str, emergency_target: str) -> dict:
    astar_res = astar_emergency(graph, emergency_source, emergency_target)
    if not astar_res.get("found", False):
        return {
            "emergency_path": [],
            "emergency_path_names": [],
            "total_weight": 0.0,
            "preemptions": [],
            "total_delayed_vehicles": 0,
            "estimated_response_time_minutes": 0.0
        }
        
    path = astar_res["path"]
    path_set = set(path)
    
    preemptions = []
    total_delayed = 0
    
    for node_id in path:
        neighbors = graph["adj"].get(node_id, [])
        if len(neighbors) >= 3:
            delayed = 0
            dirs_preempted = 0
            for nxt in neighbors:
                nxt_id = nxt["to"]
                if nxt_id not in path_set:
                    key = f"{nxt_id}-{node_id}"
                    flow = graph["traffic"].get(key, {}).get("morning", 0)
                    if flow == 0:
                        key = f"{node_id}-{nxt_id}"
                        flow = graph["traffic"].get(key, {}).get("morning", 0)
                    delayed += flow
                    dirs_preempted += 1
            if dirs_preempted > 0:
                preemptions.append({
                    "intersection_id": node_id,
                    "intersection_name": graph["nodes"][node_id]["name"],
                    "delayed_vehicles": delayed,
                    "directions_preempted": dirs_preempted
                })
                total_delayed += delayed
                
    est_time = (astar_res["total_weight"] / 60.0) * 60.0
    
    return {
        "emergency_path": path,
        "emergency_path_names": astar_res["path_names"],
        "total_weight": astar_res["total_weight"],
        "preemptions": preemptions,
        "total_delayed_vehicles": total_delayed,
        "estimated_response_time_minutes": est_time
    }
