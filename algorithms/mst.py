"""
Minimum Spanning Tree — Kruskal's Algorithm with Union-Find (DSU).
Applies priority boosts for critical facilities and high-population nodes.
"""
from .graph_loader import get_edge_weight

class DSU:
    def __init__(self, nodes):
        self.parent = {n: n for n in nodes}
        self.rank = {n: 0 for n in nodes}
        
    def find(self, i):
        if self.parent[i] == i:
            return i
        self.parent[i] = self.find(self.parent[i])
        return self.parent[i]
        
    def union(self, i, j):
        root_i = self.find(i)
        root_j = self.find(j)
        if root_i != root_j:
            if self.rank[root_i] < self.rank[root_j]:
                self.parent[root_i] = root_j
            elif self.rank[root_i] > self.rank[root_j]:
                self.parent[root_j] = root_i
            else:
                self.parent[root_j] = root_i
                self.rank[root_i] += 1
            return True
        return False

def kruskal_mst(graph: dict, use_potential: bool = True, time_period: str = "morning") -> dict:
    edges = []
    
    for e in graph["edges"]:
        if not use_potential and e["is_potential"]:
            continue
            
        u, v = e["from"], e["to"]
        weight = get_edge_weight(graph, u, v, time_period)
        
        node_u = graph["nodes"][u]
        node_v = graph["nodes"][v]
        
        u_crit = u in ("F9", "F10") or node_u["type"] == "Government"
        v_crit = v in ("F9", "F10") or node_v["type"] == "Government"
        if u_crit or v_crit:
            weight *= 0.5
            
        if node_u["population"] > 300000 and node_v["population"] > 300000:
            weight *= 0.7
            
        edges.append({
            "from": u,
            "to": v,
            "distance": e["distance"],
            "weight": weight,
            "is_potential": e["is_potential"],
            "construction_cost": e["construction_cost"]
        })
        
    edges.sort(key=lambda x: x["weight"])
    
    dsu = DSU(graph["nodes"].keys())
    
    mst_edges = []
    total_distance = 0.0
    total_cost = 0.0
    existing_used = 0
    potential_used = 0
    
    for e in edges:
        if dsu.union(e["from"], e["to"]):
            mst_edges.append(e)
            total_distance += e["distance"]
            if e["is_potential"]:
                total_cost += e["construction_cost"]
                potential_used += 1
            else:
                existing_used += 1
                
    mst_nodes = set()
    for e in mst_edges:
        mst_nodes.add(e["from"])
        mst_nodes.add(e["to"])
        
    disconnected_nodes = [n for n in graph["nodes"] if n not in mst_nodes]
        
    return {
        "edges": mst_edges,
        "total_distance": total_distance,
        "total_cost": total_cost,
        "node_count": len(mst_nodes),
        "edge_count": len(mst_edges),
        "existing_edges_used": existing_used,
        "potential_edges_used": potential_used,
        "disconnected_nodes": disconnected_nodes
    }
