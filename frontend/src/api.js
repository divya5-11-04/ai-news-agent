const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function fetchNewsDigest(topic, language = null) {
  const res = await fetch(`${API_URL}/api/news`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic, language }),
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${res.status})`);
  }

  return res.json();
}
