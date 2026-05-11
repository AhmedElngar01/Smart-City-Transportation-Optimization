function switchTab(tabId) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.navbar button').forEach(el => el.classList.remove('active'));
    
    document.getElementById(tabId).classList.add('active');
    const btn = document.querySelector(`.navbar button[onclick="switchTab('${tabId}')"]`);
    if(btn) btn.classList.add('active');
    
    if (tabId === 'tab1' && !State.mapsInitialized.tab1 && State.graph) initNetworkMapTab();
    if (tabId === 'tab2' && !State.mapsInitialized.tab2) initMSTTab();
    if (tabId === 'tab3' && !State.mapsInitialized.tab3) initRoutePlannerTab();
    if (tabId === 'tab4' && !State.mapsInitialized.tab4) initEmergencyTab();
    if (tabId === 'tab5') initAnalyticsTab();
}

document.addEventListener('DOMContentLoaded', async () => {
    try {
        State.graph = await fetchGraph();
        
        // Populate dropdowns
        const selects = ['route-from', 'route-to', 'em-source'];
        selects.forEach(id => {
            const el = document.getElementById(id);
            if(el) el.innerHTML = buildSelectOptions(State.graph);
        });
        
        const emTarget = document.getElementById('em-target');
        if(emTarget) {
            emTarget.innerHTML = "";
            const nodes = Object.values(State.graph.nodes).sort((a,b) => parseInt(a.id) || 100 - parseInt(b.id) || 100);
            const hospitals = nodes.filter(n => ["F9", "F10"].includes(n.id));
            const others = nodes.filter(n => !["F9", "F10"].includes(n.id));
            [...hospitals, ...others].forEach(n => {
                const opt = document.createElement('option');
                opt.value = n.id;
                opt.textContent = `${n.id} - ${n.name} ${["F9", "F10"].includes(n.id) ? '🏥' : ''}`;
                emTarget.appendChild(opt);
            });
            emTarget.value = "F9";
        }
        
        // Set default active tab
        switchTab('tab1');
    } catch(e) {
        console.error("Failed to initialize app:", e);
    }
});
