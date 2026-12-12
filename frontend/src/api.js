// Local Vite dev and preview proxy same-origin API paths to FastAPI.
// Set VITE_API_BASE_URL when serving the production assets separately.
export const API_BASE = import.meta.env.VITE_API_BASE_URL || '';
