// ─── Tab 6: ML Forecast ───────────────────────────────────────────────────
// Handles lazy-loading of the iframe when the tab is first opened.

(function () {
    let loaded = false;

    function initMLForecast() {
        if (loaded) return;
        loaded = true;

        const frame = document.getElementById('ml-forecast-frame');
        if (frame) {
            // Force reload in case src wasn't fetched yet
            frame.src = '/static/traffic_prediction_dashboard.html';
        }
    }

    // Hook into the global switchTab used by the rest of the app
    const _originalSwitch = window.switchTab;
    window.switchTab = function (tabId) {
        if (typeof _originalSwitch === 'function') _originalSwitch(tabId);
        if (tabId === 'tab6') initMLForecast();
    };
})();
