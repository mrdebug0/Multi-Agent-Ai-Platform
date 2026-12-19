const API_BASE = import.meta.env.VITE_API_BASE || "";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      detail = data.detail || detail;
    } catch {
      // Keep default error message
    }
    throw new Error(detail);
  }

  if (response.status === 204) {
    return null;
  }
  return response.json();
}

export const api = {
  health: () => request("/api/health"),
  listTasks: () => request("/api/tasks"),
  getTask: (taskId) => request(`/api/tasks/${taskId}`),
  createTask: (task, provider = null, apiKey = null) =>
    request("/api/tasks", {
      method: "POST",
      body: JSON.stringify({
        task,
        provider: provider || null,
        api_key: apiKey || null,
      }),
    }),
  deleteTask: (taskId) =>
    request(`/api/tasks/${taskId}`, {
      method: "DELETE",
    }),
  ingestDocument: (title, content) =>
    request("/api/memory/documents", {
      method: "POST",
      body: JSON.stringify({ title, content, source: "user_upload" }),
    }),
  searchMemory: (query) => request(`/api/memory/search?q=${encodeURIComponent(query)}`),
};
