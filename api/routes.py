"""
API Routes for Cairo Transportation Optimization System
All endpoints read from in-memory graph loaded at startup.
"""
from fastapi import APIRouter, Query, Response
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from algorithms.mst import kruskal_mst
from algorithms.dijkstra import dijkstra
from algorithms.astar import astar, astar_emergency
from algorithms.dp import schedule_vehicles, road_maintenance
from algorithms.greedy import optimize_traffic_signals, emergency_preemption

router = APIRouter(prefix="/api")

graph_instance = None

def get_graph():
    if graph_instance is None:
        raise RuntimeError("Graph not initialized")
    return graph_instance

def handle_node_validation(g, response, *node_ids):
    for nid in node_ids:
        if nid not in g["nodes"]:
            response.status_code = 404
            return {"error": f"Node {nid} not found", "status": "failed"}
    return None

@router.get("/graph")
def api_graph():
    try:
        g = get_graph()
        return g
    except Exception as e:
        return {"error": str(e), "status": "failed"}

@router.get("/mst")
def api_mst(use_potential: bool = True, time_period: str = "morning"):
    try:
        g = get_graph()
        res = kruskal_mst(g, use_potential=use_potential, time_period=time_period)
        return res
    except Exception as e:
        return {"error": str(e), "status": "failed"}

@router.get("/shortest-path")
def api_shortest_path(response: Response, from_id: str = Query(..., alias="from"), to: str = Query(...), time_period: str = "morning", algorithm: str = "dijkstra"):
    try:
        g = get_graph()
        err = handle_node_validation(g, response, from_id, to)
        if err: return err
        
        if algorithm.lower() == "astar":
            res = astar(g, from_id, to, time_period)
        else:
            res = dijkstra(g, from_id, to, time_period)
        res["algorithm_used"] = algorithm.lower()
        return res
    except Exception as e:
        return {"error": str(e), "status": "failed"}

@router.get("/emergency")
def api_emergency(response: Response, from_id: str = Query("8", alias="from"), to: str = Query("F9")):
    try:
        g = get_graph()
        err = handle_node_validation(g, response, from_id, to)
        if err: return err
        
        res = astar_emergency(g, from_id, to)
        return res
    except Exception as e:
        return {"error": str(e), "status": "failed"}

@router.get("/transit-schedule")
def api_transit_schedule():
    try:
        db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cairo_transport.db")
        res = schedule_vehicles(db_path)
        return res
    except Exception as e:
        return {"error": str(e), "status": "failed"}

@router.get("/road-maintenance")
def api_road_maintenance(budget: int = 500):
    try:
        db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cairo_transport.db")
        res = road_maintenance(db_path, budget)
        return res
    except Exception as e:
        return {"error": str(e), "status": "failed"}

@router.get("/traffic-signals")
def api_traffic_signals(time_period: str = "morning"):
    try:
        g = get_graph()
        res = optimize_traffic_signals(g, time_period)
        return res
    except Exception as e:
        return {"error": str(e), "status": "failed"}

@router.get("/emergency-preemption")
def api_emergency_preemption(response: Response, from_id: str = Query("8", alias="from"), to: str = Query("F9")):
    try:
        g = get_graph()
        err = handle_node_validation(g, response, from_id, to)
        if err: return err
        
        res = emergency_preemption(g, from_id, to)
        return res
    except Exception as e:
        return {"error": str(e), "status": "failed"}
