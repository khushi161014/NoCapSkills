const API_BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      detail = data.detail || detail;
    } catch {
      // ignore JSON parse errors
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  health: () => request("/health"),
  listSkills: () => request("/skills"),
  listRoles: () => request("/roles"),

  parseResume: async ({ file, rawText }) => {
    const formData = new FormData();
    if (file) {
      formData.append("file", file);
    } else if (rawText) {
      formData.append("raw_text", rawText);
    }
    return request("/resumes/parse", {
      method: "POST",
      body: formData,
    });
  },

  createProfile: (payload) =>
    request("/profiles", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  updateProfile: (studentId, payload) =>
    request(`/profiles/${studentId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  getProfile: (studentId) => request(`/profiles/${studentId}`),

  analyzeStudent: (studentId, roleId = null) => {
    const qs = roleId ? `?role_id=${encodeURIComponent(roleId)}` : "";
    return request(`/analyze/${studentId}${qs}`);
  },

  getRoadmap: (studentId, roleId) => request(`/roadmap/${studentId}/${encodeURIComponent(roleId)}`),

  updateProgress: (payload) =>
    request("/progress", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
};
