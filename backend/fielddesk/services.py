"""工单领域服务。"""

from __future__ import annotations

import uuid
from datetime import date, datetime, time, timedelta
from typing import Optional, Sequence

from sqlalchemy import case, func, or_, select, update
from sqlalchemy.orm import Session
from sqlalchemy.orm import selectinload

from .models import Technician, WorkOrder
from .schemas import WorkOrderCreate, WorkOrderPatch, WorkOrderStatus
from .timeutil import utcnow_naive

STATUS_KEYS: tuple[str, ...] = tuple(item.value for item in WorkOrderStatus)
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    WorkOrderStatus.OPEN.value: {
        WorkOrderStatus.SCHEDULED.value,
        WorkOrderStatus.IN_PROGRESS.value,
        WorkOrderStatus.DONE.value,
        WorkOrderStatus.CANCELLED.value,
    },
    WorkOrderStatus.SCHEDULED.value: {
        WorkOrderStatus.IN_PROGRESS.value,
        WorkOrderStatus.DONE.value,
        WorkOrderStatus.CANCELLED.value,
    },
    WorkOrderStatus.IN_PROGRESS.value: {WorkOrderStatus.DONE.value},
    WorkOrderStatus.DONE.value: set(),
    WorkOrderStatus.CANCELLED.value: set(),
}
TERMINAL_STATUSES = {
    WorkOrderStatus.DONE.value,
    WorkOrderStatus.CANCELLED.value,
}
ASSIGNEE_REQUIRED_STATUSES = {
    WorkOrderStatus.SCHEDULED.value,
    WorkOrderStatus.IN_PROGRESS.value,
    WorkOrderStatus.DONE.value,
}


class ServiceError(Exception):
    """可转换成稳定 API 错误的领域异常。"""

    def __init__(
        self,
        status_code: int,
        code: str,
        *,
        current: Optional[WorkOrder] = None,
    ) -> None:
        super().__init__(code)
        self.status_code = status_code
        self.code = code
        self.current = current


def _filters(
    search: Optional[str],
    status: Optional[WorkOrderStatus],
    due_before: Optional[date],
) -> list:
    conditions = []
    if search and search.strip():
        term = search.strip().lower()
        search_conditions = []
        for column in (WorkOrder.title, WorkOrder.reference, WorkOrder.customer):
            search_conditions.append(
                func.lower(column).contains(term, autoescape=True)
            )
        conditions.append(or_(*search_conditions))
    if status is not None:
        conditions.append(WorkOrder.status == status.value)
    if due_before is not None:
        next_day = datetime.combine(due_before, time.min) + timedelta(days=1)
        conditions.append(WorkOrder.due_at < next_day)
    return conditions


def list_work_orders(
    session: Session,
    *,
    search: Optional[str],
    status: Optional[WorkOrderStatus],
    due_before: Optional[date],
    page: int,
    page_size: int,
) -> tuple[list[WorkOrder], int, dict]:
    conditions = _filters(search, status, due_before)
    summary_columns = [
        func.coalesce(func.count(), 0).label("total"),
        func.coalesce(
            func.sum(case((WorkOrder.assignee_id.is_(None), 1), else_=0)), 0
        ).label("unassigned"),
    ]
    for key in STATUS_KEYS:
        summary_columns.append(
            func.coalesce(
                func.sum(case((WorkOrder.status == key, 1), else_=0)), 0
            ).label(f"status_{key}")
        )
    row = session.execute(
        select(*summary_columns).select_from(WorkOrder).where(*conditions)
    ).one()
    total = int(row.total)
    by_status = {key: int(row._mapping[f"status_{key}"]) for key in STATUS_KEYS}
    summary = {
        "total": total,
        "by_status": by_status,
        "unassigned": int(row.unassigned),
    }
    statement = (
        select(WorkOrder)
        .options(selectinload(WorkOrder.assignee))
        .where(*conditions)
        .order_by(WorkOrder.priority.desc(), WorkOrder.due_at.asc(), WorkOrder.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list(session.scalars(statement).all())
    return items, total, summary


def _require_technician(session: Session, technician_id: Optional[int]) -> None:
    if technician_id is None:
        return
    technician = session.get(Technician, technician_id)
    if technician is None or not technician.active:
        raise ServiceError(422, "unknown_assignee")


def create_work_order(session: Session, payload: WorkOrderCreate) -> WorkOrder:
    _require_technician(session, payload.assignee_id)
    now = utcnow_naive()
    order = WorkOrder(
        reference=f"tmp-{uuid.uuid4().hex}",
        title=payload.title,
        description=payload.description,
        customer=payload.customer,
        site=payload.site,
        priority=payload.priority,
        status=WorkOrderStatus.OPEN.value,
        assignee_id=payload.assignee_id,
        due_at=payload.due_at,
        created_at=now,
        updated_at=now,
        version=1,
        resolution=None,
        completed_at=None,
    )
    session.add(order)
    session.flush()
    order.reference = f"工单-{1000 + order.id:04d}"
    session.commit()
    session.refresh(order)
    return order


def update_work_order(session: Session, order_id: int, payload: WorkOrderPatch) -> WorkOrder:
    order = session.get(WorkOrder, order_id)
    if order is None:
        raise ServiceError(404, "not_found")
    if order.version != payload.version:
        raise ServiceError(409, "version_conflict", current=order)
    if order.status in TERMINAL_STATUSES:
        raise ServiceError(409, "terminal_state", current=order)
    changes = payload.model_dump(exclude_unset=True)
    changes.pop("version", None)
    if "assignee_id" in changes:
        _require_technician(session, changes["assignee_id"])

    requested_status = changes.get("status", order.status)
    if requested_status is None:
        requested_status = order.status
    new_status = WorkOrderStatus(requested_status).value
    if new_status != order.status and new_status not in ALLOWED_TRANSITIONS[order.status]:
        raise ServiceError(409, "invalid_transition", current=order)

    new_assignee = changes.get("assignee_id", order.assignee_id)
    new_resolution = changes.get("resolution", order.resolution)
    if new_status in ASSIGNEE_REQUIRED_STATUSES and new_assignee is None:
        raise ServiceError(409, "assignee_required", current=order)
    if new_status == WorkOrderStatus.DONE.value and not (new_resolution or "").strip():
        raise ServiceError(409, "resolution_required", current=order)

    now = utcnow_naive()
    values: dict = {}
    for key, value in changes.items():
        if key == "status":
            values[key] = new_status
        else:
            values[key] = value
    values["updated_at"] = now
    if new_status == WorkOrderStatus.DONE.value:
        values["completed_at"] = now
    result = session.execute(
        update(WorkOrder)
        .where(WorkOrder.id == order_id, WorkOrder.version == payload.version)
        .values(**values, version=WorkOrder.version + 1)
    )
    if result.rowcount != 1:
        session.rollback()
        current = session.get(WorkOrder, order_id)
        raise ServiceError(409, "version_conflict", current=current)
    session.commit()
    updated = session.get(WorkOrder, order_id)
    if updated is None:
        raise ServiceError(404, "not_found")
    session.refresh(updated)
    return updated
