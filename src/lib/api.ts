import { fromApiAddress, fromApiOrder, fromApiProduct } from "@/lib/mappers";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface RequestOptions extends RequestInit {
  token?: string;
}

async function request<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
  const { token, ...fetchOptions } = options;
  
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...options.headers as Record<string, string>,
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...fetchOptions,
    headers,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "An error occurred" }));
    throw new Error(error.detail || `HTTP error! status: ${response.status}`);
  }

  return response.json();
}

export const api = {
  auth: {
    register: (data: { phone: string; name?: string; password: string }) =>
      request<{ access_token: string; user: any }>("/api/auth/register", {
        method: "POST",
        body: JSON.stringify(data),
      }),
    login: (data: { phone: string; password: string }) =>
      request<{ access_token: string; user: any }>("/api/auth/login", {
        method: "POST",
        body: JSON.stringify(data),
      }),
    me: (token: string) =>
      request<any>("/api/auth/me", { token }),
  },

  products: {
    list: async (params?: { category?: string; search?: string; skip?: number; limit?: number }) => {
      const searchParams = new URLSearchParams();
      if (params?.category) searchParams.set("category", params.category);
      if (params?.search) searchParams.set("search", params.search);
      if (params?.skip) searchParams.set("skip", String(params.skip));
      if (params?.limit) searchParams.set("limit", String(params.limit));
      const query = searchParams.toString();
      const data = await request<any[]>(`/api/products${query ? `?${query}` : ""}`);
      return data.map(fromApiProduct);
    },
    get: async (id: string) =>
      fromApiProduct(await request<any>(`/api/products/${id}`)),
    categories: () =>
      request<any[]>("/api/products/categories"),
  },

  orders: {
    list: async (token: string, params?: { skip?: number; limit?: number }) => {
      const searchParams = new URLSearchParams();
      if (params?.skip) searchParams.set("skip", String(params.skip));
      if (params?.limit) searchParams.set("limit", String(params.limit));
      const query = searchParams.toString();
      const data = await request<any[]>(`/api/orders${query ? `?${query}` : ""}`, { token });
      return data.map(fromApiOrder);
    },
    get: async (token: string, id: string) =>
      fromApiOrder(await request<any>(`/api/orders/${id}`, { token })),
    create: (token: string, data: any) =>
      request<any>("/api/orders", {
        method: "POST",
        body: JSON.stringify(data),
        token,
      }),
    updateStatus: (token: string, id: string, status: string) =>
      request<any>(`/api/orders/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
        token,
      }),
  },

  payments: {
    initiate: (
      token: string,
      data: { orderId: string; phoneNumber: string }
    ) =>
      request<{
        paymentId: string;
        checkoutRequestId: string;
        amount: number;
        phoneNumber: string;
        reference: string;
        status: string;
      }>("/api/payments/initiate", {
        method: "POST",
        body: JSON.stringify(data),
        token,
      }),
    status: (token: string, orderId: string) =>
      request<{
        orderId: string;
        paymentStatus: string;
        checkoutRequestId: string | null;
        amount: number | null;
        reference: string | null;
        status: string | null;
        mpesaReceiptNo: string | null;
        failureReason: string | null;
        updatedAt: string | null;
      }>(`/api/payments/status?orderId=${encodeURIComponent(orderId)}`, { token }),
    gatewayStatus: (token: string, checkoutRequestId: string) =>
      request<{
        orderId: string;
        paymentStatus: string;
        checkoutRequestId: string | null;
        amount: number | null;
        reference: string | null;
        status: string | null;
        mpesaReceiptNo: string | null;
        failureReason: string | null;
        updatedAt: string | null;
      }>(`/api/payments/gateway-status/${encodeURIComponent(checkoutRequestId)}`, {
        token,
      }),
  },

  addresses: {
    list: async (token: string) => {
      const data = await request<any[]>("/api/addresses", { token });
      return data.map(fromApiAddress);
    },
    create: async (token: string, data: any) =>
      fromApiAddress(await request<any>("/api/addresses", {
        method: "POST",
        body: JSON.stringify(data),
        token,
      })),
    update: async (token: string, id: string, data: any) =>
      fromApiAddress(await request<any>(`/api/addresses/${id}`, {
        method: "PATCH",
        body: JSON.stringify(data),
        token,
      })),
    delete: (token: string, id: string) =>
      request<{ message: string }>(`/api/addresses/${id}`, {
        method: "DELETE",
        token,
      }),
  },

  rider: {
    profile: (token: string) =>
      request<any>("/api/riders/me", { token }),
    createProfile: (token: string, data: { name: string; phone: string }) =>
      request<any>("/api/riders", {
        method: "POST",
        body: JSON.stringify(data),
        token,
      }),
    toggleOnline: (token: string, isOnline: boolean) =>
      request<any>("/api/riders/me/status", {
        method: "PATCH",
        body: JSON.stringify({ is_online: isOnline }),
        token,
      }),
    updateLocation: (token: string, data: { latitude: number; longitude: number }) =>
      request<any>("/api/riders/me/location", {
        method: "PATCH",
        body: JSON.stringify(data),
        token,
      }),
    getAvailableOrders: (token: string) =>
      request<any[]>("/api/riders/orders/available", { token }),
    getMyOrders: (token: string) =>
      request<any[]>("/api/riders/orders/my", { token }),
    acceptOrder: (token: string, orderId: string) =>
      request<any>(`/api/riders/orders/${orderId}/accept`, {
        method: "POST",
        token,
      }),
    updateOrderStatus: (token: string, orderId: string, status: string) =>
      request<any>(`/api/riders/orders/${orderId}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
        token,
      }),
  },

  seller: {
    orders: (token: string) =>
      request<any[]>("/api/orders/seller/me", { token }),
    products: (token: string) =>
      request<any[]>("/api/products/seller/me", { token }),
    createProduct: (token: string, data: any) =>
      request<any>("/api/products", {
        method: "POST",
        body: JSON.stringify(data),
        token,
      }),
  },
};

export type Api = typeof api;