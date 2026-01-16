// js/api.js
export async function apiFetch(endpoint, method = "GET", body = null, auth = true) {
  const API_URL = "https://proyecto-hc-oo1o.onrender.com";  // tu API

  const headers = { "Content-Type": "application/json" };
  if (auth && localStorage.getItem("token")) {
    headers.Authorization = `Bearer ${localStorage.getItem("token")}`;
  }

  const res = await fetch(`${API_URL}${endpoint.startsWith("/") ? endpoint : "/" + endpoint}`, {

    method,
    headers,
    body: body ? JSON.stringify(body) : null,
  });

  if (!res.ok) throw new Error(await res.text() || res.statusText);
  return res.json();
}
