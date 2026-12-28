"""FastAPI 应用入口。"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from .config import default_db_path, default_static_dir
from .database import Base, make_engine, make_session_factory
from .models import Technician, WorkOrder
from .schemas import (
    TechnicianOut,
    WorkOrderCreate,
    WorkOrderList,
    WorkOrderOut,
    WorkOrderPatch,
    WorkOrderStatus,
)
from .seed import seed_if_empty
from .services import (
    ServiceError,
    create_work_order,
    list_work_orders,
    update_work_order,
)


def create_app(
    database_url: Optional[str] = None,
    *,
    seed: Optional[bool] = None,
    static_dir: Optional[Path] = None,
) -> FastAPI:
    if database_url is None:
        database_url = os.environ.get("FIELDDESK_DATABASE_URL")
    if database_url is None:
        db_path = default_db_path()
        db_path.parent.mkdir(parents=True, exist_ok=True)
        database_url = f"sqlite:///{db_path.as_posix()}"
    engine = make_engine(database_url)
    Base.metadata.create_all(engine)
    session_factory = make_session_factory(engine)
    if seed is None:
        seed = os.environ.get("FIELDDESK_SEED", "1").lower() not in {"0", "false", "no"}
    if seed:
        seed_if_empty(session_factory)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        engine.dispose()

    app = FastAPI(
        title="FieldDesk API",
        version="1.0.0",
        description="现场派单台：工单筛选、分派、状态流转与版本控制。",
        lifespan=lifespan,
    )
    app.state.engine = engine
    app.state.session_factory = session_factory

    @app.exception_handler(ServiceError)
    async def handle_service_error(_: Request, exc: ServiceError) -> JSONResponse:
        content: dict = {"detail": exc.code}
        if exc.current is not None:
            with session_factory() as session:
                current = session.get(WorkOrder, exc.current.id)
                if current is not None:
                    content["current"] = WorkOrderOut.model_validate(
                        current
                    ).model_dump(mode="json")
        return JSONResponse(status_code=exc.status_code, content=content)

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/api/technicians", response_model=list[TechnicianOut])
    def technicians() -> list[Technician]:
        with session_factory() as session:
            return list(
                session.scalars(
                    select(Technician)
                    .where(Technician.active.is_(True))
                    .order_by(Technician.id.asc())
                ).all()
            )

    @app.get("/api/work-orders", response_model=WorkOrderList)
    def work_orders(
        search: Optional[str] = Query(default=None, max_length=80),
        status_filter: Optional[WorkOrderStatus] = Query(default=None, alias="status"),
        due_before: Optional[date] = Query(default=None),
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=8, ge=1, le=50),
    ) -> WorkOrderList:
        with session_factory() as session:
            items, total, summary = list_work_orders(
                session,
                search=search,
                status=status_filter,
                due_before=due_before,
                page=page,
                page_size=page_size,
            )
            total_pages = (total + page_size - 1) // page_size if total else 0
            return WorkOrderList(
                items=[WorkOrderOut.model_validate(item) for item in items],
                page=page,
                page_size=page_size,
                total=total,
                total_pages=total_pages,
                summary=summary,
            )

    @app.post(
        "/api/work-orders",
        response_model=WorkOrderOut,
        status_code=status.HTTP_201_CREATED,
    )
    def create_order(payload: WorkOrderCreate) -> WorkOrderOut:
        with session_factory() as session:
            order = create_work_order(session, payload)
            return WorkOrderOut.model_validate(order)

    @app.get("/api/work-orders/{order_id}", response_model=WorkOrderOut)
    def get_order(order_id: int) -> WorkOrderOut:
        with session_factory() as session:
            order = session.get(WorkOrder, order_id)
            if order is None:
                raise HTTPException(status_code=404, detail="not_found")
            return WorkOrderOut.model_validate(order)

    @app.patch("/api/work-orders/{order_id}", response_model=WorkOrderOut)
    def patch_order(order_id: int, payload: WorkOrderPatch) -> WorkOrderOut:
        with session_factory() as session:
            order = update_work_order(session, order_id, payload)
            return WorkOrderOut.model_validate(order)

    resolved_static = Path(static_dir) if static_dir is not None else default_static_dir()
    index_file = resolved_static / "index.html"
    if index_file.is_file():
        assets_dir = resolved_static / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        @app.get("/", include_in_schema=False)
        def index() -> FileResponse:
            return FileResponse(index_file)

        @app.get("/{full_path:path}", include_in_schema=False)
        def spa_fallback(full_path: str) -> FileResponse:
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="not_found")
            candidate = (resolved_static / full_path).resolve()
            try:
                candidate.relative_to(resolved_static.resolve())
            except ValueError:
                raise HTTPException(status_code=404, detail="not_found")
            if candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(index_file)
    else:

        @app.get("/", include_in_schema=False)
        def index_missing() -> dict:
            return {
                "service": "FieldDesk API",
                "message": "前端尚未构建，请在 web 目录执行构建命令。",
            }

    return app


app = create_app()
