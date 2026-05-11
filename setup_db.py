import os
import sys
import sqlite3
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')

FILE_MAPPING = {
    "Neighborhoods_and_Districts.csv": "Neighborhoods and Districts.csv",
    "Important_Facilities.csv": "Important Facilities.csv",
    "Existing_Roads.csv": "Existing Roads.csv",
    "Potential_New_Roads.csv": "Potential New Roads.csv",
    "Traffic_Flow_Patterns.csv": "Traffic Flow Patterns.csv",
    "Current_Metro_Lines.csv": "Current Metro Lines.csv",
    "Current_Bus_Routes.csv": "Current Bus Routes.csv",
    "Public_Transportation_Demand.csv": "Public Transportation Demand.csv"
}

def get_file_path(filename):
    path_mnt = os.path.join("/mnt/project", filename)
    if os.path.exists(path_mnt):
        return path_mnt
    data_dir_path = os.path.join("data", filename)
    if os.path.exists(data_dir_path):
        return data_dir_path
    if os.path.exists(filename):
        return filename
    alt_filename = FILE_MAPPING.get(filename, filename)
    data_alt = os.path.join("data", alt_filename)
    if os.path.exists(data_alt):
        return data_alt
    if os.path.exists(alt_filename):
        return alt_filename
    raise FileNotFoundError(f"Could not find {filename}")

def init_db(db_name):
    conn = sqlite3.connect(db_name)
    c = conn.cursor()
    
    tables = [
        "neighborhoods", "facilities", "existing_roads", "potential_roads",
        "traffic_patterns", "metro_lines", "metro_stations", "bus_routes",
        "bus_stops", "transit_demand"
    ]
    for table in tables:
        c.execute(f"DROP TABLE IF EXISTS {table}")
        
    c.execute("""
        CREATE TABLE neighborhoods (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            population INTEGER,
            type TEXT,
            x REAL,
            y REAL
        )
    """)
    
    c.execute("""
        CREATE TABLE facilities (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT,
            x REAL,
            y REAL
        )
    """)
    
    c.execute("""
        CREATE TABLE existing_roads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_id TEXT NOT NULL,
            to_id TEXT NOT NULL,
            distance REAL,
            capacity INTEGER,
            condition INTEGER
        )
    """)
    
    c.execute("""
        CREATE TABLE potential_roads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_id TEXT NOT NULL,
            to_id TEXT NOT NULL,
            distance REAL,
            estimated_capacity INTEGER,
            construction_cost REAL
        )
    """)
    
    c.execute("""
        CREATE TABLE traffic_patterns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_id TEXT NOT NULL,
            to_id TEXT NOT NULL,
            morning_peak INTEGER,
            afternoon INTEGER,
            evening_peak INTEGER,
            night INTEGER
        )
    """)
    
    c.execute("""
        CREATE TABLE metro_lines (
            line_id TEXT PRIMARY KEY,
            name TEXT,
            daily_passengers INTEGER
        )
    """)
    
    c.execute("""
        CREATE TABLE metro_stations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            line_id TEXT NOT NULL,
            station_id TEXT NOT NULL,
            stop_order INTEGER
        )
    """)
    
    c.execute("""
        CREATE TABLE bus_routes (
            route_id TEXT PRIMARY KEY,
            buses_assigned INTEGER,
            daily_passengers INTEGER
        )
    """)
    
    c.execute("""
        CREATE TABLE bus_stops (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            route_id TEXT NOT NULL,
            stop_id TEXT NOT NULL,
            stop_order INTEGER
        )
    """)
    
    c.execute("""
        CREATE TABLE transit_demand (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_id TEXT NOT NULL,
            to_id TEXT NOT NULL,
            daily_passengers INTEGER
        )
    """)
    
    conn.commit()
    return conn

def read_csv_find_header(filepath, keyword):
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    start_idx = 0
    for i, line in enumerate(lines):
        if keyword in line:
            start_idx = i
            break
    return pd.read_csv(filepath, skiprows=start_idx)

def main():
    db_name = "data/cairo_transport.db"
    conn = init_db(db_name)
    
    # 1. neighborhoods
    df = pd.read_csv(get_file_path('Neighborhoods_and_Districts.csv'))
    df = df.rename(columns={
        'ID': 'id', 'Name': 'name', 'Population': 'population',
        'Type': 'type', 'X-coordinate': 'x', 'Y-coordinate': 'y'
    })
    df['id'] = df['id'].astype(str)
    df.to_sql('neighborhoods', conn, if_exists='append', index=False)
    
    # 2. facilities
    df = pd.read_csv(get_file_path('Important_Facilities.csv'))
    df = df.rename(columns={
        'ID': 'id', 'Name': 'name', 'Type': 'type',
        'X-coordinate': 'x', 'Y-coordinate': 'y'
    })
    df['id'] = df['id'].astype(str)
    df.to_sql('facilities', conn, if_exists='append', index=False)
    
    # 3. existing_roads
    df = pd.read_csv(get_file_path('Existing_Roads.csv'))
    df = df.rename(columns={
        'FromID': 'from_id', 'ToID': 'to_id', 'Distance(km)': 'distance',
        'Current Capacity(vehicles/hour)': 'capacity', 'Condition(1-10)': 'condition'
    })
    df['from_id'] = df['from_id'].astype(str)
    df['to_id'] = df['to_id'].astype(str)
    df.to_sql('existing_roads', conn, if_exists='append', index=False)
    
    # 4. potential_roads
    df = pd.read_csv(get_file_path('Potential_New_Roads.csv'))
    df = df.rename(columns={
        'FromID': 'from_id', 'ToID': 'to_id', 'Distance(km)': 'distance',
        'Estimated Capacity(vehicles/hour)': 'estimated_capacity',
        'Construction Cost(Million EGP)': 'construction_cost'
    })
    df['from_id'] = df['from_id'].astype(str)
    df['to_id'] = df['to_id'].astype(str)
    df['estimated_capacity'] = df['estimated_capacity'].astype(str).str.replace(',', '').astype(int)
    df['construction_cost'] = df['construction_cost'].astype(str).str.replace(',', '').astype(float)
    df.to_sql('potential_roads', conn, if_exists='append', index=False)
    
    # 5. traffic_patterns
    df = read_csv_find_header(get_file_path('Traffic_Flow_Patterns.csv'), 'RoadID')
    df = df.dropna(subset=['RoadID'])
    # Skip rows where RoadID is empty string
    df = df[df['RoadID'].str.strip() != '']
    df[['from_id', 'to_id']] = df['RoadID'].str.split('-', expand=True)
    df['from_id'] = df['from_id'].astype(str)
    df['to_id'] = df['to_id'].astype(str)
    df = df.rename(columns={
        'Morning Peak(veh/h)': 'morning_peak', 'Afternoon(veh/h)': 'afternoon',
        'Evening Peak(veh/h)': 'evening_peak', 'Night(veh/h)': 'night'
    })
    df = df[['from_id', 'to_id', 'morning_peak', 'afternoon', 'evening_peak', 'night']]
    for col in ['morning_peak', 'afternoon', 'evening_peak', 'night']:
        df[col] = df[col].astype(int)
    df.to_sql('traffic_patterns', conn, if_exists='append', index=False)
    
    # 6 & 7. metro_lines and metro_stations
    df = pd.read_csv(get_file_path('Current_Metro_Lines.csv'))
    df_lines = df[['LineID', 'Name', 'Daily Passengers']].rename(columns={
        'LineID': 'line_id', 'Name': 'name', 'Daily Passengers': 'daily_passengers'
    })
    df_lines['line_id'] = df_lines['line_id'].astype(str)
    df_lines.to_sql('metro_lines', conn, if_exists='append', index=False)
    
    stations_list = []
    for idx, row in df.iterrows():
        stations = str(row['Stations(comma-separated IDs)']).split(',')
        for order, st in enumerate(stations):
            if st.strip():
                stations_list.append({
                    'line_id': str(row['LineID']),
                    'station_id': str(st.strip()),
                    'stop_order': order
                })
    df_stations = pd.DataFrame(stations_list)
    df_stations.to_sql('metro_stations', conn, if_exists='append', index=False)
    
    # 8 & 9. bus_routes and bus_stops
    df = pd.read_csv(get_file_path('Current_Bus_Routes.csv'))
    df_routes = df[['RouteID', 'Buses Assigned', 'Daily Passengers']].rename(columns={
        'RouteID': 'route_id', 'Buses Assigned': 'buses_assigned', 'Daily Passengers': 'daily_passengers'
    })
    df_routes['route_id'] = df_routes['route_id'].astype(str)
    df_routes.to_sql('bus_routes', conn, if_exists='append', index=False)
    
    stops_list = []
    for idx, row in df.iterrows():
        stops = str(row['Stops(comma-separated IDs)']).split(',')
        for order, st in enumerate(stops):
            if st.strip():
                stops_list.append({
                    'route_id': str(row['RouteID']),
                    'stop_id': str(st.strip()),
                    'stop_order': order
                })
    df_stops = pd.DataFrame(stops_list)
    df_stops.to_sql('bus_stops', conn, if_exists='append', index=False)
    
    # 10. transit_demand
    df = read_csv_find_header(get_file_path('Public_Transportation_Demand.csv'), 'FromID')
    df = df.rename(columns={
        'FromID': 'from_id', 'ToID': 'to_id', 'Daily Passengers': 'daily_passengers'
    })
    df['from_id'] = df['from_id'].astype(str)
    df['to_id'] = df['to_id'].astype(str)
    df = df[['from_id', 'to_id', 'daily_passengers']]
    df.to_sql('transit_demand', conn, if_exists='append', index=False)
    
    print("✅ Database created successfully: data/cairo_transport.db")

if __name__ == "__main__":
    main()
