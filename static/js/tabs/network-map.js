function initNetworkMapTab() {
    State.maps.map1 = L.map('map1').setView(CAIRO_CENTER, DEFAULT_ZOOM);
    L.tileLayer(TILE_URL, { attribution: '© OpenStreetMap' }).addTo(State.maps.map1);
    
    renderNetworkMap(State.graph);
    updateStatsBar(State.graph);
    State.mapsInitialized.tab1 = true;
}

function renderNetworkMap(graphData) {
    const layers = {
        Neighborhoods: L.layerGroup(),
        Facilities: L.layerGroup(),
        ExistingRoads: L.layerGroup(),
        PotentialRoads: L.layerGroup(),
        BusRoutes: L.layerGroup(),
        MetroLines: L.layerGroup()
    };

    Object.values(graphData.nodes).forEach(n => {
        const popup = `<b>${n.name}</b><br>ID: ${n.id}<br>${n.is_facility ? 'Type: '+n.type : 'Pop: '+n.population}`;
        if (n.is_facility) {
            const icon = L.divIcon({ className: 'facility-marker', iconSize: [12, 12] });
            L.marker([n.y, n.x], {icon}).bindPopup(popup).addTo(layers.Facilities);
        } else {
            const radius = Math.max(5, (n.population / 100000) * 3);
            L.circleMarker([n.y, n.x], {
                radius, color: '#3182ce', fillColor: '#4299e1', fillOpacity: 0.7
            }).bindPopup(popup).addTo(layers.Neighborhoods);
        }
    });

    graphData.edges.forEach(e => {
        const n1 = graphData.nodes[e.from];
        const n2 = graphData.nodes[e.to];
        if(!n1 || !n2) return;
        const latlngs = [[n1.y, n1.x], [n2.y, n2.x]];
        
        if (e.is_potential) {
            L.polyline(latlngs, { color: '#ed8936', weight: 2, dashArray: '5, 5' }).bindPopup(`Potential: ${e.from}-${e.to}`).addTo(layers.PotentialRoads);
        } else {
            L.polyline(latlngs, { color: '#3182ce', weight: 3, opacity: 0.6 }).bindPopup(`Existing: ${e.from}-${e.to}`).addTo(layers.ExistingRoads);
        }
    });

    if (graphData.bus_routes) {
        graphData.bus_routes.forEach(route => {
            const latlngs = route.nodes.filter(nid=>graphData.nodes[nid]).map(nid => [graphData.nodes[nid].y, graphData.nodes[nid].x]);
            L.polyline(latlngs, { color: '#ecc94b', weight: 3, dashArray: '4, 6', opacity: 0.7 }).bindPopup(`Bus Route ${route.id}`).addTo(layers.BusRoutes);
        });
    }
    
    if (graphData.metro_lines) {
        graphData.metro_lines.forEach(line => {
            const latlngs = line.nodes.filter(nid=>graphData.nodes[nid]).map(nid => [graphData.nodes[nid].y, graphData.nodes[nid].x]);
            let color = '#a0aec0';
            if (line.id === 'M1') color = METRO_COLORS.M1;
            if (line.id === 'M2') color = METRO_COLORS.M2;
            if (line.id === 'M3') color = METRO_COLORS.M3;
            L.polyline(latlngs, { color: color, weight: 4, opacity: 0.9 }).bindPopup(`Metro Line ${line.id}`).addTo(layers.MetroLines);
        });
    }

    Object.values(layers).forEach(layer => layer.addTo(State.maps.map1));
    
    L.control.layers(null, {
        "Neighborhoods": layers.Neighborhoods,
        "Facilities": layers.Facilities,
        "Existing Roads": layers.ExistingRoads,
        "Potential Roads": layers.PotentialRoads,
        "Metro Lines": layers.MetroLines,
        "Bus Routes": layers.BusRoutes
    }, {position: 'topright'}).addTo(State.maps.map1);
    
    const legend = L.control({position: 'bottomright'});
    legend.onAdd = function() {
        const div = L.DomUtil.create('div', 'info-legend');
        div.innerHTML = `
            <h4 style="margin:0 0 5px 0;">Legend</h4>
            <div><span class="legend-color" style="background:#4299e1; border-radius:50%;"></span> Neighborhood</div>
            <div><span class="legend-color" style="background:#ed8936;"></span> Facility</div>
            <div><span class="legend-color" style="background:#3182ce; height:3px;"></span> Existing Road</div>
            <div><span class="legend-color" style="border-top:3px dashed #ed8936; background:transparent;"></span> Potential Road</div>
            <div><span class="legend-color" style="background:#e74c3c; height:3px;"></span> Metro M1</div>
            <div><span class="legend-color" style="background:#2ecc71; height:3px;"></span> Metro M2</div>
            <div><span class="legend-color" style="background:#9b59b6; height:3px;"></span> Metro M3</div>
        `;
        return div;
    };
    legend.addTo(State.maps.map1);
}

function updateStatsBar(graphData) {
    let n_count = 0, f_count = 0;
    Object.values(graphData.nodes).forEach(n => {
        if (n.is_facility) f_count++;
        else n_count++;
    });
    document.getElementById('map-stats').innerHTML = `
        <div>🏘️ <span>${n_count}</span> Neighborhoods</div>
        <div>🏢 <span>${f_count}</span> Facilities</div>
        <div>🛣️ <span>${graphData.edges.filter(e=>!e.is_potential).length}</span> Roads</div>
        <div>🚇 <span>${graphData.metro_lines ? graphData.metro_lines.length : 0}</span> Metro Lines</div>
        <div>🚌 <span>${graphData.bus_routes ? graphData.bus_routes.length : 0}</span> Bus Routes</div>
    `;
}
