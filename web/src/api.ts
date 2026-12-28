import type {
  Technician,
  WorkOrder,
  WorkOrderPage,
  WorkOrderPatchPayload,
  WorkOrderQuery,
} from "./types";

export class ApiError extends Error {
  status: number;
  detail: string;
  current?: WorkOrder;

  constructor(
    message: string,
    status: number,
    detail: string,
    current?: WorkOrder,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.current = current;
  }
}

export function buildQuery(query: WorkOrderQuery): string {
  const params = new URLSearchParams();
  const search = query.search?.trim();
  if (search) {
    params.set("search", search);
  }
  if (query.status) {
    params.set("status", query.status);
  }
  if (query.due_before) {
    params.set("due_before", query.due_before);
  }
  params.set("page", String(query.page));
  params.set("page_size", String(query.page_size));
  return params.toString();
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
  });
  if (!response.ok) {
    let payload: Record<string, unknown> = {};
    try {
      payload = (await response.json()) as Record<string, unknown>;
    } catch {
      payload = {};
    }
    const rawDetail = payload.detail;
    const detail = typeof rawDetail === "string" ? rawDetail : "request_failed";
    throw new ApiError(
      detail,
      response.status,
      detail,
      payload.current as WorkOrder | undefined,
    );
  }
  return (await response.json()) as T;
}

export function fetchWorkOrders(
  query: WorkOrderQuery,
  signal?: AbortSignal,
): Promise<WorkOrderPage> {
  return request<WorkOrderPage>(`/api/work-orders?${buildQuery(query)}`, {
    signal,
  });
}

export function fetchWorkOrder(
  orderId: number,
  signal?: AbortSignal,
): Promise<WorkOrder> {
  return request<WorkOrder>(`/api/work-orders/${orderId}`, { signal });
}

export function fetchTechnicians(signal?: AbortSignal): Promise<Technician[]> {
  return request<Technician[]>("/api/technicians", { signal });
}

export function patchWorkOrder(
  orderId: number,
  payload: WorkOrderPatchPayload,
): Promise<WorkOrder> {
  return request<WorkOrder>(`/api/work-orders/${orderId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}
