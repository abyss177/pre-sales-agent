// 管理后台 API 封装（axios + token 注入 + 统一响应解包）
import axios from "axios";

export const TOKEN_KEY = "admin_token";

const http = axios.create({ baseURL: "/api/v1/admin", timeout: 20000 });

http.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

http.interceptors.response.use(
  (res) => {
    const body = res.data;
    if (body && body.code !== 0) {
      return Promise.reject(new Error(body.message || "请求失败"));
    }
    return body.data; // 拦截器已解包，返回业务数据
  },
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem(TOKEN_KEY);
      window.location.href = "/login";
    }
    return Promise.reject(new Error(err.response?.data?.detail || err.message || "网络错误"));
  },
);

// 类型化包装：拦截器已解包，返回业务数据（any，页面用 as 断言具体类型）
function get(url: string, params?: object): Promise<any> {
  return http.get(url, { params }) as Promise<any>;
}
function post(url: string, data?: object): Promise<any> {
  return http.post(url, data) as Promise<any>;
}
function put(url: string, data?: object): Promise<any> {
  return http.put(url, data) as Promise<any>;
}
function del(url: string): Promise<any> {
  return http.delete(url) as Promise<any>;
}

export const authApi = {
  login: (username: string, password: string) => post("/auth/login", { username, password }),
  me: () => get("/auth/me"),
};

export const dashboardApi = {
  stats: () => get("/dashboard/stats"),
  funnel: () => get("/dashboard/funnel"),
  alerts: () => get("/dashboard/alerts"),
};

export const convApi = {
  list: (status = "") => get("/conversations", { status }),
  detail: (id: number) => get(`/conversations/${id}`),
  takeover: (id: number) => post(`/conversations/${id}/takeover`),
  sendMessage: (id: number, message: string) => post(`/conversations/${id}/message`, { message }),
  close: (id: number) => post(`/conversations/${id}/close`),
};

export const knowledgeApi = {
  list: () => get("/knowledge/documents"),
  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return post("/knowledge/upload", form as unknown as Record<string, never>);
  },
  deleteDoc: (id: number) => del(`/knowledge/documents/${id}`),
  chunks: (docId: number) => get(`/knowledge/chunks/${docId}`),
  toggleChunk: (chunkId: number, active: boolean) => put(`/knowledge/chunks/${chunkId}/toggle`, { active }),
  searchTest: (query: string, topK = 5) => post("/knowledge/search-test", { query, top_k: topK }),
};

export const pricingApi = {
  config: () => get("/pricing/config"),
  updateConfig: (id: number, basePrice: number) => put("/pricing/config", { id, base_price: basePrice }),
  promotions: () => get("/pricing/promotions"),
  createPromotion: (data: Record<string, unknown>) => post("/pricing/promotions", data),
  deletePromotion: (id: number) => del(`/pricing/promotions/${id}`),
  quotations: () => get("/pricing/quotations"),
  updateQuotationStatus: (id: number, status: string) =>
    put(`/pricing/quotations/${id}/status`, { status }),
};

export const complianceApi = {
  records: (verdict = "") => get("/compliance/records", { verdict }),
  words: () => get("/compliance/block-words"),
  createWord: (data: Record<string, unknown>) => post("/compliance/block-words", data),
  updateWord: (id: number, data: Record<string, unknown>) => put(`/compliance/block-words/${id}`, data),
  deleteWord: (id: number) => del(`/compliance/block-words/${id}`),
  review: (id: number, status: string) => put(`/compliance/records/${id}/review`, { status }),
};

export const userApi = {
  list: () => get("/users"),
  create: (data: Record<string, unknown>) => post("/users", data),
  update: (id: number, data: Record<string, unknown>) => put(`/users/${id}`, data),
};
