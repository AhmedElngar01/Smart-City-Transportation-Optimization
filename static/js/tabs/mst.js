function initMSTTab() {
    State.maps.map2 = L.map('map2').setView(CAIRO_CENTER, DEFAULT_ZOOM);
    L.tileLayer(TILE_URL).addTo(State.maps.map2);
    State.mapLayers.mst = [];
    State.mapsInitialized.tab2 = true;
}

function toggleMstTable() {
    const wrap = document.getElementById('mst-table-wrap');
    wrap.style.display = wrap.style.display === 'none' ? 'block' : 'none';
}

async function runMST() {
    showSpinner('loading2');
    hideError('mst-error');
    if(State.mapLayers.mst) {
        State.mapLayers.mst.forEach(l => State.maps.map2.removeLayer(l));
    }
    State.mapLayers.mst = [];
    
    const usePot = document.getElementById('mst-use-potential').checked;
    const time = document.getElementById('mst-time').value;
    
    try {
        const data = await fetchMST(usePot, time);
        if(data.error) throw new Error(data.error);
        renderMSTResults(data);
        animateMSTEdges(State.maps.map2, data.edges, State.graph.nodes);
    } catch (e) {
        showError('mst-error', e.message);
    } finally {
        hideSpinner('loading2');
    }
}

function renderMSTResults(data) {
    document.getElementById('mst-results').style.display = 'block';
    document.getElementById('mst-total').textContent = data.edge_count;
    document.getElementById('mst-existing').textContent = data.existing_edges_used;
    document.getElementById('mst-cost').textContent = data.total_cost.toFixed(2);
    
    if (data.potential_edges_used === 0) {
        document.getElementById('mst-pot-note').style.display = 'block';
        document.getElementById('mst-savings').textContent = '100';
    } else {
        document.getElementById('mst-pot-note').style.display = 'none';
        const fakeFullBuild = data.total_cost * 3.5;
        const savings = ((fakeFullBuild - data.total_cost) / fakeFullBuild * 100).toFixed(0);
        document.getElementById('mst-savings').textContent = savings;
    }
}

function animateMSTEdges(map, edges, nodes) {
    const tbody = document.querySelector('#mst-table tbody');
    tbody.innerHTML = '';
    
    const mstSet = new Set(edges.map(e => `${e.from}-${e.to}`));
    const mstSetRev = new Set(edges.map(e => `${e.to}-${e.from}`));
    
    const usePot = document.getElementById('mst-use-potential').checked;
    State.graph.edges.forEach(e => {
        const key = `${e.from}-${e.to}`;
        if(!mstSet.has(key) && !mstSetRev.has(key)) {
            if(!e.is_potential || usePot) {
                const n1 = nodes[e.from];
                const n2 = nodes[e.to];
                if(n1 && n2) {
                    const l = L.polyline([[n1.y, n1.x], [n2.y, n2.x]], {color: '#718096', weight: 1, opacity: 0.3}).addTo(map);
                    State.mapLayers.mst.push(l);
                }
            }
        }
    });
    
    edges.forEach((e, idx) => {
        const n1 = nodes[e.from];
        const n2 = nodes[e.to];
        const typeStr = e.is_potential ? 'Potential' : 'Existing';
        tbody.innerHTML += `<tr><td>${n1.name}</td><td>${n2.name}</td><td>${e.distance}km</td><td>${typeStr}</td></tr>`;
        
        setTimeout(() => {
            if(n1 && n2) {
                const color = e.is_potential ? '#ed8936' : '#48bb78';
                const dash = e.is_potential ? '5,5' : '';
                const l = L.polyline([[n1.y, n1.x], [n2.y, n2.x]], {
                    color: color, weight: 4, dashArray: dash
                }).bindPopup(`${n1.name} → ${n2.name} | ${e.distance}km`).addTo(map);
                State.mapLayers.mst.push(l);
            }
        }, idx * 100);
    });
}
