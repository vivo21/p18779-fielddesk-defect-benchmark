"""FastAPI 请求与响应模型。"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from .timeutil import as_utc_naive, to_utc_iso


class WorkOrderStatus(str, Enum):
    OPEN = "open"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


class TechnicianOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    team: str
    active: bool


class WorkOrderCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=4000)
    customer: str = Field(min_length=1, max_length=80)
    site: str = Field(min_length=1, max_length=80)
    priority: int = Field(default=2, ge=1, le=4)
    due_at: datetime
    assignee_id: Optional[int] = None

    @field_validator("due_at")
    @classmethod
    def normalize_due_at(cls, value: datetime) -> datetime:
        return as_utc_naive(value)


class WorkOrderPatch(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    version: int = Field(ge=1)
    title: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=4000)
    customer: Optional[str] = Field(default=None, min_length=1, max_length=80)
    site: Optional[str] = Field(default=None, min_length=1, max_length=80)
    priority: Optional[int] = Field(default=None, ge=1, le=4)
    due_at: Optional[datetime] = None
    assignee_id: Optional[int] = None
    status: Optional[WorkOrderStatus] = None
    resolution: Optional[str] = Field(default=None, max_length=4000)

    @field_validator("due_at")
    @classmethod
    def normalize_due_at(cls, value: Optional[datetime]) -> Optional[datetime]:
        if value is None:
            return None
        return as_utc_naive(value)


class WorkOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reference: str
    title: str
    description: str
    customer: str
    site: str
    priority: int
    status: WorkOrderStatus
    assignee_id: Optional[int]
    assignee: Optional[TechnicianOut]
    due_at: datetime
    created_at: datetime
    updated_at: datetime
    version: int
    resolution: Optional[str]
    completed_at: Optional[datetime]

    @field_serializer(
        "due_at", "created_at", "updated_at", "completed_at", when_used="json"
    )
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return to_utc_iso(value)


class SummaryOut(BaseModel):
    total: int
    by_status: dict[str, int]
    unassigned: int


class WorkOrderList(BaseModel):
    items: list[WorkOrderOut]
    page: int
    page_size: int
    total: int
    total_pages: int
    summary: SummaryOut
