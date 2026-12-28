export type WorkOrderStatus =
  | "open"
  | "scheduled"
  | "in_progress"
  | "done"
  | "cancelled";

export type Priority = 1 | 2 | 3 | 4;

export interface Technician {
  id: number;
  name: string;
  team: string;
  active: boolean;
}

export interface WorkOrder {
  id: number;
  reference: string;
  title: string;
  description: string;
  customer: string;
  site: string;
  priority: Priority;
  status: WorkOrderStatus;
  assignee_id: number | null;
  assignee: Technician | null;
  due_at: string;
  created_at: string;
  updated_at: string;
  version: number;
  resolution: string | null;
  completed_at: string | null;
}

export interface Summary {
  total: number;
  by_status: Record<WorkOrderStatus, number>;
  unassigned: number;
}

export interface WorkOrderPage {
  items: WorkOrder[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
  summary: Summary;
}

export interface WorkOrderQuery {
  search?: string;
  status?: WorkOrderStatus;
  due_before?: string;
  page: number;
  page_size: number;
}

export interface WorkOrderPatchPayload {
  version: number;
  status?: WorkOrderStatus;
  assignee_id?: number | null;
  resolution?: string | null;
}
