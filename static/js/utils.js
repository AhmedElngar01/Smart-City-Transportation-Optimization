function getNodeName(nodeId) {
    return State.graph?.nodes[nodeId]?.name || nodeId;
}
function formatNumber(n) {
    return n.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}
function getCongestionLevel(ratio) {
    if (ratio > 1.5) return { label: "High", color: "#fc8181", emoji: "🔴" };
    if (ratio >= 1.2) return { label: "Medium", color: "#f6e05e", emoji: "🟡" };
    return { label: "Low", color: "#68d391", emoji: "🟢" };
}
function buildSelectOptions(graph) {
    const nodes = Object.values(graph.nodes).sort((a,b) => parseInt(a.id) || 100 - parseInt(b.id) || 100);
    let html = "";
    nodes.forEach(n => {
        html += `<option value="${n.id}">${n.id} - ${n.name}</option>`;
    });
    return html;
}
function interpolateColor(c1, c2, t) {
    // Basic interpolation not strictly needed for logic, we use standard colors
    return '#4f8ef7';
}
function showSpinner(elementId) {
    document.getElementById(elementId).classList.add('active');
}
function hideSpinner(elementId) {
    document.getElementById(elementId).classList.remove('active');
}
function showError(elementId, msg) {
    const el = document.getElementById(elementId);
    el.textContent = msg;
    el.style.display = 'block';
}
function hideError(elementId) {
    document.getElementById(elementId).style.display = 'none';
}
