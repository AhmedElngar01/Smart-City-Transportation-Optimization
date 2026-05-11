"""
Cairo Smart Transportation Network Optimization
CSE112 - Design and Analysis of Algorithms
FastAPI Backend Entry Point
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from api.routes import router
import api.routes as api_routes
from algorithms.graph_loader import load_graph
import os

@asynccontextmanager
async def lifespan(app: FastAPI):
    db_path = os.path.join(os.path.dirname(__file__), "data", "cairo_transport.db")
    graph = load_graph(db_path)
    
    # Augment graph with transit lines for the frontend Map Tab 1
    import sqlite3
    from collections import defaultdict
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    c.execute("SELECT line_id, station_id FROM metro_stations ORDER BY line_id, stop_order")
    metro_dict = defaultdict(list)
    for row in c.fetchall():
        metro_dict[row["line_id"]].append(row["station_id"])
    graph["metro_lines"] = [{"id": k, "nodes": v} for k, v in metro_dict.items()]
    
    c.execute("SELECT route_id, stop_id FROM bus_stops ORDER BY route_id, stop_order")
    bus_dict = defaultdict(list)
    for row in c.fetchall():
        bus_dict[row["route_id"]].append(row["stop_id"])
    graph["bus_routes"] = [{"id": k, "nodes": v} for k, v in bus_dict.items()]
    
    conn.close()
    
    api_routes.graph_instance = graph
    yield

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

# Mount static after adding routes so that API routes take precedence if any conflicts
if not os.path.exists(os.path.join(os.path.dirname(__file__), "static")):
    os.makedirs(os.path.join(os.path.dirname(__file__), "static"), exist_ok=True)
    
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def serve_index():
    return FileResponse("static/index.html", media_type="text/html")
