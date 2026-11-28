// Runtime API configuration for static/Netlify deployments.
// Leave API_BASE empty ("") when served by FastAPI locally or via Netlify /api/* proxy.
// Set API_BASE (e.g. "https://api.yourdomain.com") when calling a separate backend directly.
window.__EDUTRACK_CONFIG__ = window.__EDUTRACK_CONFIG__ || {
  API_BASE: "",
};
