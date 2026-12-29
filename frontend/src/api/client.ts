
import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000",
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  // Let the browser/Axios set the correct multipart boundary.
  if (config.data instanceof FormData) {
    config.headers.delete("Content-Type");
  } else if (config.data && !config.headers.get("Content-Type")) {
    config.headers.set("Content-Type", "application/json");
  }

  return config;
});

export default api;
