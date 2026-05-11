const State = {
  graph: null,
  charts: {},          // Chart.js instances keyed by id
  maps: {},            // Leaflet map instances keyed by tab name
  mapLayers: {},       // layer groups per map
  mapsInitialized: {}, // boolean flags per tab
};
