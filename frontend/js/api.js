// GridSense AI - Authenticated Backend API Client
import { getCurrentUserToken } from "./auth.js";

const DEFAULT_API_BASE = "http://localhost:8000";

export function getApiBaseUrl() {
  try {
    const saved = localStorage.getItem("gridsense_api_url");
    if (saved && saved.trim()) {
      const normalized = saved.trim().replace(/\/+$/, "");
      // Guard against accidentally saving the Go Live static frontend port (5500) as the FastAPI backend
      if (/^https?:\/\/(localhost|127\.0\.0\.1):5500$/i.test(normalized)) {
        localStorage.removeItem("gridsense_api_url");
      } else {
        return normalized;
      }
    }
  } catch (_) {}
  if (window.location.hostname !== "localhost" && window.location.hostname !== "127.0.0.1") {
    // Allow production Hosting + Cloud Run override via window.GRIDSENSE_API_URL if configured
    if (window.GRIDSENSE_API_URL) {
      return String(window.GRIDSENSE_API_URL).replace(/\/+$/, "");
    }
  }
  return DEFAULT_API_BASE;
}

export function setApiBaseUrl(url) {
  const cleaned = (url || DEFAULT_API_BASE).trim().replace(/\/+$/, "");
  try {
    localStorage.setItem("gridsense_api_url", cleaned);
  } catch (_) {}
  return cleaned;
}

async function apiRequest(path, options = {}) {
  const token = await getCurrentUserToken();
  if (!token) {
    throw new Error("No active authentication token. Please sign in again.");
  }

  const headers = new Headers(options.headers || {});
  headers.set("Authorization", `Bearer ${token}`);
  if (!(options.body instanceof FormData) && !headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }

  const url = `${getApiBaseUrl()}/api${path}`;
  let response;
  try {
    response = await fetch(url, { ...options, headers });
  } catch (networkErr) {
    throw new Error(
      `Cannot reach backend API at ${getApiBaseUrl()}. Ensure the FastAPI server is running.`
    );
  }

  let payload = null;
  const text = await response.text();
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch (_) {
      payload = { detail: text };
    }
  }

  if (!response.ok) {
    const detail = payload?.detail;
    if (typeof detail === "string") {
      throw new Error(detail);
    }
    if (detail && typeof detail === "object") {
      const msg = detail.message || "Request validation error.";
      const extra = Array.isArray(detail.errors) ? ` ${detail.errors.join(" ")}` : "";
      throw new Error(`${msg}${extra}`.trim());
    }
    throw new Error(`API request failed (${response.status}).`);
  }

  return payload;
}

export const ApiClient = {
  health() {
    return fetch(`${getApiBaseUrl()}/api/health`).then((r) => r.json());
  },

  syncUser() {
    return apiRequest("/auth/me");
  },

  listBuildings(includeDemo = true) {
    return apiRequest(`/buildings?include_demo=${includeDemo ? "true" : "false"}`);
  },

  loadDemoBuilding() {
    return apiRequest("/buildings/demo/load", { method: "POST" });
  },

  getDashboardBundle(buildingId, { range = "7D", start = "", end = "" } = {}) {
    const params = new URLSearchParams();
    if (range) params.set("range", range);
    if (start) params.set("start", start);
    if (end) params.set("end", end);
    return apiRequest(`/buildings/${encodeURIComponent(buildingId)}/dashboard?${params.toString()}`);
  },

  getReadings(buildingId, { range = "ALL", start = "", end = "", limit = 50, offset = 0 } = {}) {
    const params = new URLSearchParams();
    if (range) params.set("range", range);
    if (start) params.set("start", start);
    if (end) params.set("end", end);
    params.set("limit", String(limit));
    params.set("offset", String(offset));
    return apiRequest(`/buildings/${encodeURIComponent(buildingId)}/readings?${params.toString()}`);
  },

  previewCsv(file) {
    const fd = new FormData();
    fd.append("file", file);
    return apiRequest("/upload/preview", { method: "POST", body: fd });
  },

  uploadCsv({ file, buildingName, buildingType, location, description = "" }) {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("buildingName", buildingName);
    fd.append("buildingType", buildingType || "Commercial / Academic");
    fd.append("location", location || "Unspecified");
    fd.append("description", description);
    return apiRequest("/upload/csv", { method: "POST", body: fd });
  },

  runForecast(buildingId, horizon = 24) {
    return apiRequest(
      `/buildings/${encodeURIComponent(buildingId)}/forecast?horizon=${horizon}`,
      { method: "POST" }
    );
  },

  runAnomalyDetection(buildingId) {
    return apiRequest(`/buildings/${encodeURIComponent(buildingId)}/anomalies/detect`, {
      method: "POST"
    });
  },

  runRecommendations(buildingId) {
    return apiRequest(`/buildings/${encodeURIComponent(buildingId)}/recommendations/generate`, {
      method: "POST"
    });
  }
};
