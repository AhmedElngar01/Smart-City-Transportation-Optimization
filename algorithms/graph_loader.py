"""
Graph Loader — builds in-memory graph from SQLite database.
Adds virtual edges for isolated facility nodes using haversine distance.
"""
import sqlite3
import math

def load_graph(db_path: str) -> dict:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    nodes = {}
    
    c.execute("SELECT id, name, population, type, x, y FROM neighborhoods")
    for row in c.fetchall():
        nodes[str(row["id"])] = {
            "id": str(row["id"]),
            "name": row["name"],
            "population": row["population"] if row["population"] is not None else 0,
            "type": row["type"],
            "x": float(row["x"]),
            "y": float(row["y"]),
            "is_facility": False
        }
        
    c.execute("SELECT id, name, type, x, y FROM facilities")
    for row in c.fetchall():
        nodes[str(row["id"])] = {
            "id": str(row["id"]),
            "name": row["name"],
            "population": 0,
            "type": row["type"],
            "x": float(row["x"]),
            "y": float(row["y"]),
            "is_facility": True
        }

    edges = []
    adj = {node_id: [] for node_id in nodes}
    
    c.execute("SELECT from_id, to_id, distance, capacity, condition FROM existing_roads")
    for row in c.fetchall():
        u = str(row["from_id"])
        v = str(row["to_id"])
        dist = float(row["distance"])
        cap = int(row["capacity"])
        cond = int(row["condition"])
        
        edges.append({
            "from": u,
            "to": v,
            "distance": dist,
            "capacity": cap,
            "condition": cond,
            "is_potential": False,
            "construction_cost": 0.0
        })
        
        adj[u].append({"to": v, "distance": dist, "capacity": cap, "condition": cond})
        adj[v].append({"to": u, "distance": dist, "capacity": cap, "condition": cond})
        
    c.execute("SELECT from_id, to_id, distance, estimated_capacity, construction_cost FROM potential_roads")
    for row in c.fetchall():
        u = str(row["from_id"])
        v = str(row["to_id"])
        edges.append({
            "from": u,
            "to": v,
            "distance": float(row["distance"]),
            "capacity": int(row["estimated_capacity"]),
            "condition": 10,
            "is_potential": True,
            "construction_cost": float(row["construction_cost"])
        })
        
    traffic = {}
    c.execute("SELECT from_id, to_id, morning_peak, afternoon, evening_peak, night FROM traffic_patterns")
    for row in c.fetchall():
        u = str(row["from_id"])
        v = str(row["to_id"])
        data = {
            "morning": int(row["morning_peak"]),
            "afternoon": int(row["afternoon"]),
            "evening": int(row["evening_peak"]),
            "night": int(row["night"])
        }
        traffic[f"{u}-{v}"] = data
        traffic[f"{v}-{u}"] = data
        
    conn.close()
    
    isolated_facilities = []
    virtual_edges_added = 0
    for node_id, node_data in nodes.items():
        if node_data["is_facility"] and len(adj[node_id]) == 0:
            isolated_facilities.append(node_id)
            
    if isolated_facilities:
        for fac_id in isolated_facilities:
            # compute haversine to all other nodes
            distances = []
            for other_id in nodes:
                if fac_id != other_id:
                    node1 = nodes[fac_id]
                    node2 = nodes[other_id]
                    lat1, lon1 = node1["y"], node1["x"]
                    lat2, lon2 = node2["y"], node2["x"]
                    R = 6371.0
                    dlat = math.radians(lat2 - lat1)
                    dlon = math.radians(lon2 - lon1)
                    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
                    c_val = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
                    dist = R * c_val
                    distances.append((dist, other_id))
            
            distances.sort()
            closest = distances[:2]
            for dist, other_id in closest:
                adj[fac_id].append({
                    "to": other_id, "distance": dist, "capacity": 1000, "condition": 5, "is_virtual": True
                })
                adj[other_id].append({
                    "to": fac_id, "distance": dist, "capacity": 1000, "condition": 5, "is_virtual": True
                })
                virtual_edges_added += 1
                
    return {
        "nodes": nodes,
        "edges": edges,
        "traffic": traffic,
        "adj": adj,
        "isolated_facilities": isolated_facilities,
        "virtual_edges_added": virtual_edges_added
    }

def get_edge_weight(graph: dict, from_id: str, to_id: str, time_period: str = "morning") -> float:
    capacity = None
    distance = None
    
    # Check adj first
    for nxt in graph["adj"].get(from_id, []):
        if nxt["to"] == to_id:
            capacity = nxt["capacity"]
            distance = nxt["distance"]
            break
            
    # Check edges
    if capacity is None:
        for e in graph["edges"]:
            if (e["from"] == from_id and e["to"] == to_id) or (e["from"] == to_id and e["to"] == from_id):
                capacity = e["capacity"]
                distance = e["distance"]
                break
                
    if distance is None:
        raise ValueError(f"Edge {from_id}-{to_id} not found")
        
    key = f"{from_id}-{to_id}"
    if key in graph["traffic"]:
        congestion_ratio = graph["traffic"][key][time_period] / capacity
        return distance * congestion_ratio
    else:
        return distance

def haversine(graph: dict, id1: str, id2: str) -> float:
    node1 = graph["nodes"][id1]
    node2 = graph["nodes"][id2]
    
    lon1, lat1 = node1["x"], node1["y"]
    lon2, lat2 = node2["x"], node2["y"]
    
    R = 6371.0
    
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c
