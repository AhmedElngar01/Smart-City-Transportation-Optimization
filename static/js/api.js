async function fetchGraph() {
    const res = await fetch(`${API_BASE}/api/graph`);
    return await res.json();
}
async function fetchMST(usePotential, timePeriod) {
    const res = await fetch(`${API_BASE}/api/mst?use_potential=${usePotential}&time_period=${timePeriod}`);
    return await res.json();
}
async function fetchShortestPath(from, to, timePeriod, algorithm) {
    const res = await fetch(`${API_BASE}/api/shortest-path?from=${from}&to=${to}&time_period=${timePeriod}&algorithm=${algorithm}`);
    return await res.json();
}
async function fetchEmergency(from, to) {
    const res = await fetch(`${API_BASE}/api/emergency?from=${from}&to=${to}`);
    return await res.json();
}
async function fetchTransitSchedule() {
    const res = await fetch(`${API_BASE}/api/transit-schedule`);
    return await res.json();
}
async function fetchRoadMaintenance(budget) {
    const res = await fetch(`${API_BASE}/api/road-maintenance?budget=${budget}`);
    return await res.json();
}
async function fetchTrafficSignals(timePeriod) {
    const res = await fetch(`${API_BASE}/api/traffic-signals?time_period=${timePeriod}`);
    return await res.json();
}
async function fetchEmergencyPreemption(from, to) {
    const res = await fetch(`${API_BASE}/api/emergency-preemption?from=${from}&to=${to}`);
    return await res.json();
}
