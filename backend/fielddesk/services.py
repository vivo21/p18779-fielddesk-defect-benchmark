"""工单领域服务。"""

from __future__ import annotations

import math
import uuid
from datetime import date, datetime, time, timedelta
from typing import Optional, Sequence

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .models import Technician, WorkOrder
from .schemas import WorkOrderCreate, WorkOrderPatch, WorkOrderStatus
from .timeutil import utcnow_naive

STATUS_KEYS: tuple[str, ...] = tuple(item.value for item in WorkOrderStatus)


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
        pattern = f"%{search.strip()}%"
        conditions.append(
            or_(
                WorkOrder.title.ilike(pattern),
                WorkOrder.reference.ilike(pattern),
                WorkOrder.customer.ilike(pattern),
            )
        )
    if status is not None:
        conditions.append(WorkOrder.status == status.value)
    if due_before is not None:
        cutoff = datetime.combine(due_before, time.min)
        conditions.append(WorkOrder.due_at <= cutoff)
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
    statement = (
        select(WorkOrder)
        .where(*conditions)
        .order_by(WorkOrder.priority.desc(), WorkOrder.due_at.asc(), WorkOrder.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list(session.scalars(statement).all())

    by_status = {key: 0 for key in STATUS_KEYS}
    unassigned = 0
    for item in items:
        by_status[item.status] += 1
        if item.assignee_id is None:
            unassigned += 1
    summary = {
        "total": len(items),
        "by_status": by_status,
        "unassigned": unassigned,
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
    changes = payload.model_dump(exclude_unset=True)
    changes.pop("version", None)
    if "assignee_id" in changes:
        _require_technician(session, changes["assignee_id"])
    for key, value in changes.items():
        if key == "status" and value is not None:
            value = WorkOrderStatus(value).value
        setattr(order, key, value)
    order.updated_at = utcnow_naive()
    order.version += 1
    session.commit()
    session.refresh(order)
    return order
