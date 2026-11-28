const API_BASE = ((window.__EDUTRACK_CONFIG__ && window.__EDUTRACK_CONFIG__.API_BASE) || "").replace(/\/+$/, "");

const Api = {
  getToken() {
    return localStorage.getItem("sams_token");
  },

  setSession(token, user) {
    localStorage.setItem("sams_token", token);
    localStorage.setItem("sams_user", JSON.stringify(user));
  },

  clearSession() {
    localStorage.removeItem("sams_token");
    localStorage.removeItem("sams_user");
  },

  getStoredUser() {
    const raw = localStorage.getItem("sams_user");
    if (!raw) return null;
    try {
      return JSON.parse(raw);
    } catch {
      return null;
    }
  },

  async request(path, options = {}) {
    const token = this.getToken();
    const headers = {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    };

    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });

    if (res.status === 401 && !path.includes("/api/auth/login")) {
      this.clearSession();
      window.dispatchEvent(new CustomEvent("sams:unauthorized"));
      throw new Error("Session expired. Please sign in again.");
    }

    const contentType = res.headers.get("content-type") || "";
    const isJson = contentType.includes("application/json");
    const data = isJson ? await res.json() : await res.text();

    if (!res.ok) {
      const msg =
        (isJson && (data.detail || data.message)) ||
        (typeof data === "string" && data) ||
        `Request failed (${res.status})`;
      throw new Error(Array.isArray(msg) ? msg.map((e) => e.msg || e).join(", ") : msg);
    }

    return data;
  },

  get(path) {
    return this.request(path, { method: "GET" });
  },

  post(path, body) {
    return this.request(path, { method: "POST", body: JSON.stringify(body) });
  },

  put(path, body) {
    return this.request(path, { method: "PUT", body: JSON.stringify(body) });
  },

  delete(path) {
    return this.request(path, { method: "DELETE" });
  },

  async downloadCsv(path, filename = "attendance_report.csv") {
    const token = this.getToken();
    const res = await fetch(`${API_BASE}${path}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      throw new Error("Failed to export CSV report");
    }
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  },
};
