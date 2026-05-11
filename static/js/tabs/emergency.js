let emPulseInterval = null;

function initEmergencyTab() {
    State.maps.map4 = L.map('map4').setView(CAIRO_CENTER, DEFAULT_ZOOM);
    L.tileLayer(TILE_URL).addTo(State.maps.map4);
    State.mapLayers.emergency = [];
    State.mapsInitialized.tab4 = true;
}

async function dispatchEmergency() {
    showSpinner('loading4');
    hideError('em-error');
    document.getElementById('em-results').style.display = 'none';
    if(State.mapLayers.emergency) State.mapLayers.emergency.forEach(l => State.maps.map4.removeLayer(l));
    State.mapLayers.emergency = [];
    if(emPulseInterval) clearInterval(emPulseInterval);
    
    const from = document.getElementById('em-source').value;
    const to = document.getElementById('em-target').value;
    
    try {
        const data = await fetchEmergencyPreemption(from, to);
        if(data.error) throw new Error(data.error);
        
        document.getElementById('em-results').style.display = 'block';
        
        if(!data.emergency_path || data.emergency_path.length === 0) {
            document.getElementById('em-time').textContent = "-- mins";
            document.getElementById('em-dist').textContent = "No Path Found";
            document.getElementById('em-path').textContent = "None";
            document.getElementById('em-warning').textContent = `WARNING: No path to medical facility ❌`;
            document.querySelector('#em-table tbody').innerHTML = "";
            return;
        }
        
        renderEmergencyResults(data);
        renderPreemptionTable(data);
        
        const latlngs = data.emergency_path.map(id => [State.graph.nodes[id].y, State.graph.nodes[id].x]);
        
        const tgtIcon = L.divIcon({ className: 'hospital-icon', html: '🏥', iconSize: [24, 24], bgPos: [12, 12] });
        const end = L.marker(latlngs[latlngs.length-1], {icon: tgtIcon}).bindPopup("Target Facility");
        const line = L.polyline(latlngs, { color: '#e53e3e', weight: 6 }).bindPopup("Emergency Route");
        
        const pulseCircle = L.circle(latlngs[0], { color: 'red', fillColor: '#f56565', fillOpacity: 0.5, radius: 500 });
        let r = 500;
        let increasing = true;
        emPulseInterval = setInterval(() => {
            r = increasing ? r + 50 : r - 50;
            if(r > 2000) increasing = false;
            if(r < 500) increasing = true;
            pulseCircle.setRadius(r);
        }, 50);
        
        const group = L.featureGroup([pulseCircle, end, line]).addTo(State.maps.map4);
        State.mapLayers.emergency.push(group);
        State.maps.map4.fitBounds(group.getBounds(), {padding: [50, 50]});
        
    } catch(e) {
        showError('em-error', e.message);
    } finally {
        hideSpinner('loading4');
    }
}

function renderEmergencyResults(data) {
    document.getElementById('em-time').textContent = `${data.estimated_response_time_minutes.toFixed(1)} mins`;
    document.getElementById('em-dist').textContent = `Distance: ${data.total_weight.toFixed(2)} km`;
    document.getElementById('em-path').textContent = data.emergency_path_names.join(' → ');
}

function renderPreemptionTable(data) {
    const table = document.querySelector('#em-table tbody');
    table.innerHTML = "";
    let totalD = 0;
    data.preemptions.forEach(p => {
        totalD += p.delayed_vehicles;
        let impactClass = "impact-low";
        let impactText = "Low 🟢";
        if(p.delayed_vehicles > 10000) { impactClass = "impact-high"; impactText = "High 🔴"; }
        else if(p.delayed_vehicles >= 5000) { impactClass = "impact-medium"; impactText = "Medium 🟡"; }
        
        table.innerHTML += `<tr><td>${p.intersection_name}</td><td>${p.delayed_vehicles}</td><td>${p.directions_preempted}</td><td class="${impactClass}">${impactText}</td></tr>`;
    });
    
    document.getElementById('em-warning').textContent = `⚠️ Traffic preempted at ${data.preemptions.length} intersections (${totalD} vehicles delayed)`;
}
