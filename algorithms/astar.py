"""
Shortest Path — A* Algorithm with haversine heuristic.
Includes emergency preemption mode for medical facility routing.
"""
import heapq
from .graph_loader import get_edge_weight, haversine

def astar(graph: dict, source: str, target: str, time_period: str = "morning") -> dict:
    pq = []
    h_start = haversine(graph, source, target)
    heapq.heappush(pq, (h_start, 0.0, 0.0, source, [source]))
    
    g_scores = {n: float('inf') for n in graph["nodes"]}
    g_scores[source] = 0.0
    
    nodes_explored = 0
    
    while pq:
        f_curr, g_curr, d_curr, curr_node, path = heapq.heappop(pq)
        nodes_explored += 1
        
        if g_curr > g_scores[curr_node]:
            continue
            
        if curr_node == target:
            path_names = [graph["nodes"][n]["name"] for n in path]
            return {
                "path": path,
                "path_names": path_names,
                "total_distance": d_curr,
                "total_weight": g_curr,
                "time_period": time_period,
                "nodes_explored": nodes_explored,
                "found": True
            }
            
        for nxt in graph["adj"].get(curr_node, []):
            nxt_node = nxt["to"]
            edge_w = get_edge_weight(graph, curr_node, nxt_node, time_period)
            tentative_g = g_curr + edge_w
            
            if tentative_g < g_scores[nxt_node]:
                g_scores[nxt_node] = tentative_g
                f_score = tentative_g + haversine(graph, nxt_node, target)
                heapq.heappush(pq, (f_score, tentative_g, d_curr + nxt["distance"], nxt_node, path + [nxt_node]))
                
    return {
        "path": [],
        "path_names": [],
        "total_distance": 0.0,
        "total_weight": 0.0,
        "time_period": time_period,
        "nodes_explored": nodes_explored,
        "found": False
    }

def astar_emergency(graph: dict, source: str, target: str) -> dict:
    time_period = "morning"
    pq = []
    h_start = haversine(graph, source, target)
    heapq.heappush(pq, (h_start, 0.0, 0.0, source, [source]))
    
    g_scores = {n: float('inf') for n in graph["nodes"]}
    g_scores[source] = 0.0
    
    nodes_explored = 0
    
    emergency_nodes = set(["F9", "F10"])
    for u in ["F9", "F10"]:
        if u in graph["adj"]:
            for nxt in graph["adj"][u]:
                emergency_nodes.add(nxt["to"])
    
    while pq:
        f_curr, g_curr, d_curr, curr_node, path = heapq.heappop(pq)
        nodes_explored += 1
        
        if g_curr > g_scores[curr_node]:
            continue
            
        if curr_node == target:
            path_names = [graph["nodes"][n]["name"] for n in path]
            return {
                "path": path,
                "path_names": path_names,
                "total_distance": d_curr,
                "total_weight": g_curr,
                "time_period": time_period,
                "nodes_explored": nodes_explored,
                "found": True,
                "emergency": True
            }
            
        for nxt in graph["adj"].get(curr_node, []):
            nxt_node = nxt["to"]
            
            edge_w = nxt["distance"] * 0.1
                
            tentative_g = g_curr + edge_w
            
            if tentative_g < g_scores[nxt_node]:
                g_scores[nxt_node] = tentative_g
                f_score = tentative_g + haversine(graph, nxt_node, target)
                heapq.heappush(pq, (f_score, tentative_g, d_curr + nxt["distance"], nxt_node, path + [nxt_node]))
                
    return {
        "path": [],
        "path_names": [],
        "total_distance": 0.0,
        "total_weight": 0.0,
        "time_period": time_period,
        "nodes_explored": nodes_explored,
        "found": False,
        "emergency": True
    }
