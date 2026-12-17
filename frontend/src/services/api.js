import axios from "axios";

const api = axios.create({
  baseURL: "/api",
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const isAdmin = config.url?.startsWith("/admin/");

  const token = sessionStorage.getItem(
    isAdmin ? "admin_token" : "customer_token"
  );

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const url = error.config?.url || "";

    if (
      error.response?.status === 401 &&
      url.startsWith("/admin/") &&
      url !== "/admin/login"
    ) {
      sessionStorage.removeItem("admin_token");
      window.location.replace("/admin/login");
    }

    return Promise.reject(error);
  }
);

export default api;