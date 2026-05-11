function initAnalyticsTab() {
    Object.values(State.charts).forEach(c => c.destroy());
    State.charts = {};
    
    document.getElementById('stat-pass').textContent = "+0";
    document.getElementById('stat-roads').textContent = "0";
    document.getElementById('stat-ints').textContent = "0";

    fetchTransitSchedule().then(data => {
        if (!data.error) {
            document.getElementById('stat-pass').textContent = `+${data.total_additional_passengers || 0}`;
            renderBusChart(data);
        }
    }).catch(console.error);

    fetchRoadMaintenance(500).then(data => {
        if (!data.error) {
            document.getElementById('stat-roads').textContent = `${data.roads_maintained || 0}`;
            renderMaintenanceChart(data, State.graph);
        }
    }).catch(console.error);

    fetchTrafficSignals('morning').then(data => {
        if (!data.error) {
            document.getElementById('stat-ints').textContent = `${data.total_intersections_optimized || 0}`;
            renderSignalsChart(data);
        }
    }).catch(console.error);

    renderTrafficChart(State.graph);
}

function renderBusChart(data) {
    const ctx1 = document.getElementById('chart1').getContext('2d');
    State.charts.chart1 = new Chart(ctx1, {
        type: 'bar',
        data: {
            labels: data.allocations.map(a => a.route_id),
            datasets: [
                { label: 'Current Buses', data: data.allocations.map(a => a.new_total_buses - a.extra_buses), backgroundColor: '#4a5568' },
                { label: 'Optimized Buses', data: data.allocations.map(a => a.new_total_buses), backgroundColor: '#4f8ef7' }
            ]
        },
        options: { responsive: true, maintainAspectRatio: false, color: '#e2e8f0', scales: { y: { beginAtZero: true, grid: { color: '#2d3748' }, ticks: { color: '#e2e8f0' } }, x: { grid: { color: '#2d3748' }, ticks: { color: '#e2e8f0' } } }, plugins: { legend: { labels: { color: '#e2e8f0' } } } }
    });
}

function renderMaintenanceChart(data, graph) {
    const sortedRoads = data.selected_roads.sort((a,b) => b.benefit - a.benefit);
    const labels2 = sortedRoads.map(r => {
        const n1 = graph.nodes[r.from_id]?.name || r.from_id;
        const n2 = graph.nodes[r.to_id]?.name || r.to_id;
        let label = `${n1} → ${n2}`;
        return label.length > 20 ? label.substring(0, 17) + "..." : label;
    });
    const colors2 = sortedRoads.map(r => r.condition <= 5 ? '#e53e3e' : '#dd6b20');
    
    const ctx2 = document.getElementById('chart2').getContext('2d');
    State.charts.chart2 = new Chart(ctx2, {
        type: 'bar',
        data: {
            labels: labels2,
            datasets: [{ label: 'Benefit Score', data: sortedRoads.map(r => r.benefit), backgroundColor: colors2 }]
        },
        options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, color: '#e2e8f0', scales: { x: { grid: { color: '#2d3748' }, ticks: { color: '#e2e8f0' } }, y: { grid: { color: '#2d3748' }, ticks: { color: '#e2e8f0' } } }, plugins: { legend: { display: false }, tooltip: {callbacks: {title: (ctx) => { return sortedRoads[ctx[0].dataIndex] ? `${graph.nodes[sortedRoads[ctx[0].dataIndex].from_id]?.name || ''} → ${graph.nodes[sortedRoads[ctx[0].dataIndex].to_id]?.name || ''}` : ctx[0].label; }}} } }
    });
}

function renderSignalsChart(data) {
    const topIntersections = data.intersections.sort((a,b) => b.total_incoming_flow - a.total_incoming_flow).slice(0, 6);
    const labels3 = topIntersections.map(i => i.node_name.split(' ')[0]);
    
    const datasets3 = [];
    const colors = ['#4299e1', '#48bb78', '#ed8936', '#9f7aea', '#f56565'];
    
    for(let j=0; j<5; j++) {
        const dataLine = topIntersections.map(i => i.signal_timings[j] ? i.signal_timings[j].green_seconds : 0);
        if(dataLine.some(v => v > 0)) {
            datasets3.push({
                label: `Direction ${j+1}`,
                data: dataLine,
                backgroundColor: colors[j % colors.length]
            });
        }
    }

    const ctx3 = document.getElementById('chart3').getContext('2d');
    State.charts.chart3 = new Chart(ctx3, {
        type: 'bar',
        data: { labels: labels3, datasets: datasets3 },
        options: { responsive: true, maintainAspectRatio: false, color: '#e2e8f0', scales: { x: { stacked: true, grid: { color: '#2d3748' }, ticks: { color: '#e2e8f0' } }, y: { stacked: true, grid: { color: '#2d3748' }, ticks: { color: '#e2e8f0' } } }, plugins: { legend: { labels: { color: '#e2e8f0' } } } }
    });
}

function renderTrafficChart(graph) {
    const edgesFlows = [];
    const colors = ['#4299e1', '#48bb78', '#ed8936', '#9f7aea', '#f56565'];
    Object.keys(graph.traffic).forEach(k => {
        const [u, v] = k.split('-');
        if(u < v) {
            const tr = graph.traffic[k];
            const total = tr.morning + tr.afternoon + tr.evening + tr.night;
            const nameU = graph.nodes[u]?.name || u;
            const nameV = graph.nodes[v]?.name || v;
            const label = `${nameU.split(' ')[0]}-${nameV.split(' ')[0]}`;
            edgesFlows.push({ key: label, total, data: [tr.morning, tr.afternoon, tr.evening, tr.night] });
        }
    });
    const topFlows = edgesFlows.sort((a,b) => b.total - a.total).slice(0, 5);

    const ctx4 = document.getElementById('chart4').getContext('2d');
    State.charts.chart4 = new Chart(ctx4, {
        type: 'line',
        data: {
            labels: ['Morning', 'Afternoon', 'Evening', 'Night'],
            datasets: topFlows.map((f, i) => ({
                label: f.key,
                data: f.data,
                borderColor: colors[i % colors.length],
                tension: 0.3,
                fill: false
            }))
        },
        options: { responsive: true, maintainAspectRatio: false, color: '#e2e8f0', scales: { x: { grid: { color: '#2d3748' }, ticks: { color: '#e2e8f0' } }, y: { grid: { color: '#2d3748' }, ticks: { color: '#e2e8f0' } } }, plugins: { legend: { labels: { color: '#e2e8f0' } } } }
    });
}

function destroyChart(id) {
    if(State.charts[id]) State.charts[id].destroy();
}
