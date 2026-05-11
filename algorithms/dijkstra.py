"""
Shortest Path — Dijkstra's Algorithm with congestion-weighted edges.
Supports time-period based traffic weighting and result caching.
"""
import heapq
from .graph_loader import get_edge_weight

_dijkstra_cache = {}

def dijkstra(graph: dict, source: str, target: str, time_period: str = "morning") -> dict:
    cache_key = (source, target, time_period)
    if cache_key in _dijkstra_cache:
        return _dijkstra_cache[cache_key]
        
    pq = []
    heapq.heappush(pq, (0.0, 0.0, source, [source]))
    
    distances = {n: float('inf') for n in graph["nodes"]}
    distances[source] = 0.0
    
    explored_count = 0
    
    while pq:
        curr_w, curr_d, curr_node, path = heapq.heappop(pq)
        explored_count += 1
        
        if curr_w > distances[curr_node]:
            continue
            
        if curr_node == target:
            path_names = [graph["nodes"][n]["name"] for n in path]
            result = {
                "path": path,
                "path_names": path_names,
                "total_distance": curr_d,
                "total_weight": curr_w,
                "time_period": time_period,
                "found": True,
                "explored_count": explored_count
            }
            _dijkstra_cache[cache_key] = result
            return result
            
        for nxt in graph["adj"].get(curr_node, []):
            nxt_node = nxt["to"]
            edge_w = get_edge_weight(graph, curr_node, nxt_node, time_period)
            new_w = curr_w + edge_w
            
            if new_w < distances[nxt_node]:
                distances[nxt_node] = new_w
                heapq.heappush(pq, (new_w, curr_d + nxt["distance"], nxt_node, path + [nxt_node]))
                
    result = {
        "path": [],
        "path_names": [],
        "total_distance": 0.0,
        "total_weight": 0.0,
        "time_period": time_period,
        "found": False,
        "explored_count": explored_count
    }
    _dijkstra_cache[cache_key] = result
    return result

def dijkstra_all_pairs(graph: dict, time_period: str = "morning") -> dict:
    all_pairs = {}
    for src in graph["nodes"]:
        all_pairs[src] = {}
        for tgt in graph["nodes"]:
            all_pairs[src][tgt] = dijkstra(graph, src, tgt, time_period)
    return all_pairs
