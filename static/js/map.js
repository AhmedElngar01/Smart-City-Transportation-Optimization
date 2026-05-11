function initMap(containerId, tabName) {
    State.maps[tabName] = L.map(containerId).setView(CAIRO_CENTER, DEFAULT_ZOOM);
    L.tileLayer(TILE_URL, { attribution: '© OpenStreetMap' }).addTo(State.maps[tabName]);
    State.mapLayers[tabName] = [];
    State.mapsInitialized[tabName] = true;
    return State.maps[tabName];
}
function clearLayers(tabName) {
    if(State.mapLayers[tabName]) {
        State.mapLayers[tabName].forEach(l => State.maps[tabName].removeLayer(l));
    }
    State.mapLayers[tabName] = [];
}
function drawNodes(map, nodes) {
    // Optional utility not strictly used exactly like this in old code
}
function drawEdges(map, edges, nodes) {
}
function drawMetroLines(map, graph) {
}
function drawBusRoutes(map, graph) {
}
function drawPath(map, path, nodes, color, dashed) {
    const latlngs = path.map(id => [nodes[id].y, nodes[id].x]);
    const line = L.polyline(latlngs, { color: color, weight: dashed ? 2 : 6, dashArray: dashed ? '5, 15' : '' });
    return line;
}
function fitBoundsToNodes(map, nodeIds, nodes) {
    const latlngs = nodeIds.map(id => [nodes[id].y, nodes[id].x]);
    if(latlngs.length > 0) map.fitBounds(L.latLngBounds(latlngs), {padding: [50, 50]});
}
function addPulsingMarker(map, latlng) {
    return L.circle(latlng, { color: 'red', fillColor: '#f56565', fillOpacity: 0.5, radius: 500 });
}
function addHospitalMarker(map, latlng) {
    const icon = L.divIcon({ className: 'hospital-icon', html: '🏥', iconSize: [24, 24], bgPos: [12, 12] });
    return L.marker(latlng, {icon: icon});
}
