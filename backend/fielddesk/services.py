"""工单领域服务。"""

from __future__ import annotations

import uuid
from datetime import date, datetime, time, timedelta
from typing import Optional, Sequence

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import joinedload
from sqlalchemy.orm import Session

from .models import Technician, WorkOrder
from .schemas import WorkOrderCreate, WorkOrderPatch, WorkOrderStatus
from .timeutil import utcnow_naive

STATUS_KEYS: tuple[str, ...] = tuple(item.value for item in WorkOrderStatus)
TRANSITIONS = {
    WorkOrderStatus.OPEN.value: ["scheduled", "cancelled"],
    WorkOrderStatus.SCHEDULED.value: ["in_progress", "cancelled"],
    WorkOrderStatus.IN_PROGRESS.value: ["done"],
    WorkOrderStatus.DONE.value: [],
    WorkOrderStatus.CANCELLED.value: [],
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
        term = search.strip()
        escaped = (
            term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        )
        pattern = f"%{escaped}%"
        conditions.append(
            or_(
                WorkOrder.title.ilike(pattern, escape="\\"),
                WorkOrder.reference.ilike(pattern, escape="\\"),
                WorkOrder.customer.ilike(pattern, escape="\\"),
            )
        )
    if status is not None:
        conditions.append(WorkOrder.status == status.value)
    if due_before is not None:
        after_day = datetime.combine(due_before + timedelta(days=1), time.min)
        conditions.append(WorkOrder.due_at < after_day)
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
    total = session.scalar(
        select(func.count()).select_from(WorkOrder).where(*conditions)
    ) or 0
    grouped = session.execute(
        select(WorkOrder.status, func.count())
        .where(*conditions)
        .group_by(WorkOrder.status)
    ).all()
    by_status = {key: 0 for key in STATUS_KEYS}
    for row_status, row_count in grouped:
        by_status[row_status] = int(row_count)
    unassigned = session.scalar(
        select(func.count())
        .select_from(WorkOrder)
        .where(*conditions, WorkOrder.assignee_id.is_(None))
    ) or 0
    statement = (
        select(WorkOrder)
        .options(joinedload(WorkOrder.assignee))
        .where(*conditions)
        .order_by(WorkOrder.priority.desc(), WorkOrder.due_at.asc(), WorkOrder.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list(session.scalars(statement).all())
    summary = {
        "total": total,
        "by_status": by_status,
        "unassigned": int(unassigned),
    }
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
    if payload.version != order.version:
        raise ServiceError(409, "version_conflict", current=order)
    if order.status in {WorkOrderStatus.DONE.value, WorkOrderStatus.CANCELLED.value}:
        raise ServiceError(409, "terminal_state", current=order)

    changes = payload.model_dump(exclude_unset=True)
    changes.pop("version", None)
    if "assignee_id" in changes:
        _require_technician(session, changes["assignee_id"])

    target_status = (
        WorkOrderStatus(changes["status"]).value
        if changes.get("status") is not None
        else order.status
    )
    if target_status != order.status and target_status not in TRANSITIONS[order.status]:
        raise ServiceError(409, "invalid_transition", current=order)

    target_assignee = changes.get("assignee_id", order.assignee_id)
    target_resolution = changes.get("resolution", order.resolution)
    if target_status in {"scheduled", "in_progress", "done"} and target_assignee is None:
        raise ServiceError(409, "assignee_required", current=order)
    if target_status == "done":
        if target_resolution is None or not target_resolution.strip():
            raise ServiceError(409, "resolution_required", current=order)

    now = utcnow_naive()
    values = dict(changes)
    if "status" in values:
        values["status"] = target_status
    values["updated_at"] = now
    if target_status == "done":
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
