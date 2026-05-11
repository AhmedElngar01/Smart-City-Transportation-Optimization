function initRoutePlannerTab() {
    State.maps.map3 = L.map('map3').setView(CAIRO_CENTER, DEFAULT_ZOOM);
    L.tileLayer(TILE_URL).addTo(State.maps.map3);
    State.mapLayers.route = [];
    State.mapsInitialized.tab3 = true;
}

function drawRoute(data, startColor, endColor) {
    if(!data.found) return null;
    const nodes = data.path.map(id => State.graph.nodes[id]);
    const latlngs = nodes.map(n => [n.y, n.x]);
    
    const start = L.marker(latlngs[0]).bindPopup("Start: " + data.path_names[0]);
    const end = L.marker(latlngs[latlngs.length-1]).bindPopup("End: " + data.path_names[data.path_names.length-1]);
    
    const group = L.featureGroup([start, end]).addTo(State.maps.map3);
    
    for(let i=0; i<latlngs.length-1; i++) {
        const ratio = i / (latlngs.length - 1 || 1);
        const r = Math.floor(40 + ratio * 180);
        const g = Math.floor(180 - ratio * 140);
        const b = Math.floor(100 - ratio * 50);
        const segmentColor = `rgb(${r},${g},${b})`;
        
        L.polyline([latlngs[i], latlngs[i+1]], {
            color: segmentColor, weight: 5
        }).addTo(group);
    }
    
    L.polyline(latlngs, {
        color: 'rgba(255,255,255,0.8)', weight: 3, dashArray: '1, 15', className: 'path-astar'
    }).addTo(group);
    
    for(let i=1; i<latlngs.length-1; i++) {
        const icon = L.divIcon({ className: 'inter-node', iconSize: [8, 8] });
        L.marker(latlngs[i], {icon}).bindPopup(data.path_names[i]).addTo(group);
    }
    
    State.mapLayers.route.push(group);
    return group;
}

function drawComparisonRoute(data, color, dashClass) {
    if(!data.found) return null;
    const latlngs = data.path.map(id => [State.graph.nodes[id].y, State.graph.nodes[id].x]);
    const line = L.polyline(latlngs, { color: color, weight: 6, opacity: 0.6 }).addTo(State.maps.map3);
    const animLine = L.polyline(latlngs, { color: 'white', weight: 2, dashArray: '5, 15', className: dashClass }).addTo(State.maps.map3);
    const group = L.featureGroup([line, animLine]).addTo(State.maps.map3);
    State.mapLayers.route.push(group);
    return group;
}

async function findRoute() {
    showSpinner('loading3');
    hideError('route-error');
    document.getElementById('route-compare-res').style.display = 'none';
    if(State.mapLayers.route) State.mapLayers.route.forEach(l => State.maps.map3.removeLayer(l));
    State.mapLayers.route = [];
    
    const from = document.getElementById('route-from').value;
    const to = document.getElementById('route-to').value;
    const time = document.getElementById('route-time').value;
    const algo = document.querySelector('input[name="algorithm"]:checked').value;
    
    try {
        const data = await fetchShortestPath(from, to, time, algo);
        if(data.error) throw new Error(data.error);
        
        document.getElementById('route-results').style.display = 'block';
        
        if(!data.found) {
            document.getElementById('route-summary').innerHTML = `<h4 style="color:#fc8181">Route Not Found ❌</h4>`;
            return;
        }
        
        renderJourneySummary(data, algo);
        const group = drawRoute(data);
        if(group) State.maps.map3.fitBounds(group.getBounds(), {padding: [50, 50]});
        
    } catch(e) {
        showError('route-error', e.message);
    } finally {
        hideSpinner('loading3');
    }
}

function renderJourneySummary(data, algo) {
    const ratio = data.total_weight / (data.total_distance || 1);
    let congStr = "Low 🟢";
    if(ratio >= 1.2 && ratio <= 1.5) congStr = "Medium 🟡";
    if(ratio > 1.5) congStr = "High 🔴";
    
    const html = `
        <h4>🗺️ Journey Summary</h4>
        <div style="font-size:13px; margin-bottom:10px;"><b>Route:</b> ${data.path_names.join(' → ')}</div>
        <div><b>Algorithm:</b> ${data.algorithm_used.toUpperCase()} ${algo==='astar'? `(Explored: ${data.nodes_explored})`:''}</div>
        <div><b>⏱️ Est. Travel Time:</b> ${(data.total_distance / 40 * 60).toFixed(0)} mins</div>
        <div><b>🚦 Congestion Level:</b> ${congStr}</div>
    `;
    document.getElementById('route-summary').innerHTML = html;
}

async function compareRoutes() {
    showSpinner('loading3');
    hideError('route-error');
    if(State.mapLayers.route) State.mapLayers.route.forEach(l => State.maps.map3.removeLayer(l));
    State.mapLayers.route = [];
    
    const from = document.getElementById('route-from').value;
    const to = document.getElementById('route-to').value;
    const time = document.getElementById('route-time').value;
    
    try {
        const [resDijk, resAst] = await Promise.all([
            fetchShortestPath(from, to, time, 'dijkstra'),
            fetchShortestPath(from, to, time, 'astar')
        ]);
        
        if(resDijk.error) throw new Error(resDijk.error);
        if(resAst.error) throw new Error(resAst.error);
        
        document.getElementById('route-results').style.display = 'block';
        document.getElementById('route-summary').innerHTML = `<h4>Comparison Mode Active</h4>`;
        document.getElementById('route-compare-res').style.display = 'block';
        
        renderComparisonTable(resDijk, resAst);
        
        const g1 = drawComparisonRoute(resDijk, '#3182ce', 'path-dijkstra');
        const g2 = drawComparisonRoute(resAst, '#48bb78', 'path-astar');
        
        if(g1 && g2) {
            const bounds = g1.getBounds().extend(g2.getBounds());
            State.maps.map3.fitBounds(bounds, {padding: [50, 50]});
        }
        
    } catch(e) {
        showError('route-error', e.message);
    } finally {
        hideSpinner('loading3');
    }
}

function renderComparisonTable(resDijk, resAst) {
    const exp1 = resDijk.explored_count || 999;
    const exp2 = resAst.nodes_explored || 999;
    const expHtml = `<td><span class="${exp1<=exp2?'better-val':''}">${exp1===999?'N/A':exp1}</span></td><td><span class="${exp2<=exp1?'better-val':''}">${exp2===999?'N/A':exp2}</span></td>`;
    
    const w1 = resDijk.total_weight || 0;
    const w2 = resAst.total_weight || 0;
    const wHtml = `<td><span class="${w1<=w2?'better-val':''}">${w1.toFixed(2)}</span></td><td><span class="${w2<=w1?'better-val':''}">${w2.toFixed(2)}</span></td>`;
    
    const l1 = resDijk.path ? resDijk.path.length : 0;
    const l2 = resAst.path ? resAst.path.length : 0;
    const lHtml = `<td><span class="${l1<=l2?'better-val':''}">${l1} nodes</span></td><td><span class="${l2<=l1?'better-val':''}">${l2} nodes</span></td>`;
    
    const tbody = document.querySelector('#compare-table tbody');
    tbody.innerHTML = `
        <tr><td>Nodes Explored</td>${expHtml}</tr>
        <tr><td>Total Weight</td>${wHtml}</tr>
        <tr><td>Path Length</td>${lHtml}</tr>
    `;
}
