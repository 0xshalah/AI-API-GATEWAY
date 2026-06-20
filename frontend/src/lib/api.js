import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

const ADMIN_TOKEN_KEY = "gw_admin_token";

export const getAdminToken = () => localStorage.getItem(ADMIN_TOKEN_KEY);
export const setAdminToken = (t) => localStorage.setItem(ADMIN_TOKEN_KEY, t);
export const clearAdminToken = () => localStorage.removeItem(ADMIN_TOKEN_KEY);

export const adminClient = axios.create({ baseURL: API });

adminClient.interceptors.request.use((config) => {
  const tok = getAdminToken();
  if (tok) {
    config.headers = config.headers || {};
    config.headers.Authorization = `Bearer ${tok}`;
  }
  return config;
});

adminClient.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err?.response?.status === 401) {
      clearAdminToken();
      if (window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(err);
  }
);

export const adminLogin = async (password) => {
  const { data } = await axios.post(`${API}/admin/login`, { password });
  return data;
};

export const formatErr = (err) => {
  const d = err?.response?.data;
  if (!d) return err?.message || "Unknown error";
  if (typeof d === "string") return d;
  if (d.detail) {
    if (typeof d.detail === "string") return d.detail;
    if (Array.isArray(d.detail))
      return d.detail.map((e) => e?.msg || JSON.stringify(e)).join(" ");
    return JSON.stringify(d.detail);
  }
  if (d.error?.message) return d.error.message;
  return JSON.stringify(d);
};
