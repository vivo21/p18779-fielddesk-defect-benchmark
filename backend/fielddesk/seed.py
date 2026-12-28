"""确定性的虚构演示数据。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from .config import default_db_path
from .database import Base, make_engine, make_session_factory
from .models import Technician, WorkOrder

TECHNICIANS = [
    (1, "林知远", "机电一组", True),
    (2, "周岚", "机电一组", True),
    (3, "陈砚秋", "暖通组", True),
    (4, "苏禾", "暖通组", True),
    (5, "顾明川", "电气组", True),
    (6, "叶青", "电气组", True),
]

SEED_ORDERS = [
    {
        "title": "更换 50% 减压阀",
        "description": "云栖站二次供水减压阀渗漏，需携带同规格阀体与密封件。",
        "customer": "青禾物业",
        "site": "云栖站",
        "priority": 3,
        "status": "open",
        "assignee_id": None,
        "due_at": "2027-02-03T09:00:00",
        "resolution": None,
    },
    {
        "title": "更换 50A 减压阀",
        "description": "滨江站减压阀阀后压力偏高，安排停水窗口更换。",
        "customer": "青禾物业",
        "site": "滨江站",
        "priority": 2,
        "status": "open",
        "assignee_id": None,
        "due_at": "2027-02-05T10:00:00",
        "resolution": None,
    },
    {
        "title": "VX-2 型离心泵检修",
        "description": "城北泵房二号泵振动偏大，检查联轴器与轴承。",
        "customer": "澄川水务",
        "site": "城北泵房",
        "priority": 4,
        "status": "scheduled",
        "assignee_id": 1,
        "due_at": "2027-02-01T08:00:00",
        "resolution": None,
    },
    {
        "title": "VX-20 型离心泵保养",
        "description": "按季度计划更换润滑油并记录电机绝缘。",
        "customer": "澄川水务",
        "site": "城北泵房",
        "priority": 3,
        "status": "scheduled",
        "assignee_id": 2,
        "due_at": "2027-02-04T14:00:00",
        "resolution": None,
    },
    {
        "title": "夜班_配电柜巡检",
        "description": "夜间用电高峰巡检低压配电柜，记录母排温度。",
        "customer": "青禾物业",
        "site": "滨江站",
        "priority": 3,
        "status": "in_progress",
        "assignee_id": 5,
        "due_at": "2027-02-02T09:30:00",
        "resolution": None,
    },
    {
        "title": "夜班A配电柜巡检",
        "description": "核对备用回路切换记录，检查指示灯与绝缘垫。",
        "customer": "青禾物业",
        "site": "滨江站",
        "priority": 2,
        "status": "in_progress",
        "assignee_id": 6,
        "due_at": "2027-02-06T11:00:00",
        "resolution": None,
    },
    {
        "title": "冷却塔风机皮带更换",
        "description": "门诊楼屋面冷却塔异响，更换两根同型号皮带。",
        "customer": "松间医院",
        "site": "门诊楼",
        "priority": 2,
        "status": "done",
        "assignee_id": 3,
        "due_at": "2027-01-20T15:00:00",
        "resolution": "已更换皮带并试运行三十分钟，振动恢复正常。",
    },
    {
        "title": "取消的消防水管改道",
        "description": "客户调整装修计划，本次改道不再实施。",
        "customer": "汐月酒店",
        "site": "江湾店",
        "priority": 1,
        "status": "cancelled",
        "assignee_id": None,
        "due_at": "2027-01-18T09:00:00",
        "resolution": "客户取消本次上门。",
    },
    {
        "title": "东港仓卷帘门限位调整",
        "description": "卷帘门下行到底后反弹，调整限位并检查钢丝绳。",
        "customer": "栖岸物流",
        "site": "东港仓",
        "priority": 3,
        "status": "open",
        "assignee_id": None,
        "due_at": "2027-02-07T09:00:00",
        "resolution": None,
    },
    {
        "title": "东港仓照明回路漏保更换",
        "description": "三号仓照明回路偶发跳闸，更换漏电保护器。",
        "customer": "栖岸物流",
        "site": "东港仓",
        "priority": 2,
        "status": "open",
        "assignee_id": None,
        "due_at": "2027-02-09T13:30:00",
        "resolution": None,
    },
    {
        "title": "门诊楼新风机滤网清洗",
        "description": "四层新风机压差报警，拆洗初效与中效滤网。",
        "customer": "松间医院",
        "site": "门诊楼",
        "priority": 2,
        "status": "scheduled",
        "assignee_id": 4,
        "due_at": "2027-02-08T08:30:00",
        "resolution": None,
    },
    {
        "title": "江湾店客房花洒除垢",
        "description": "六层客房水压偏低，逐间检查并清理花洒起泡器。",
        "customer": "汐月酒店",
        "site": "江湾店",
        "priority": 1,
        "status": "scheduled",
        "assignee_id": 3,
        "due_at": "2027-02-10T10:00:00",
        "resolution": None,
    },
    {
        "title": "滨江站消防泵点动测试",
        "description": "月度点动测试，记录启动电流与出口压力。",
        "customer": "青禾物业",
        "site": "滨江站",
        "priority": 3,
        "status": "in_progress",
        "assignee_id": 1,
        "due_at": "2027-02-02T14:00:00",
        "resolution": None,
    },
    {
        "title": "城北泵房屋面排水沟清淤",
        "description": "清理落叶与淤泥，检查落水口是否通畅。",
        "customer": "澄川水务",
        "site": "城北泵房",
        "priority": 1,
        "status": "in_progress",
        "assignee_id": 2,
        "due_at": "2027-02-11T09:00:00",
        "resolution": None,
    },
    {
        "title": "东港仓月台减速带加固",
        "description": "重车碾压导致膨胀螺栓松动，补打化学锚栓。",
        "customer": "栖岸物流",
        "site": "东港仓",
        "priority": 2,
        "status": "done",
        "assignee_id": 5,
        "due_at": "2027-01-22T16:00:00",
        "resolution": "已更换六颗锚栓并做拉拔检查。",
    },
    {
        "title": "门诊楼电梯机房排风扇检修",
        "description": "机房温度偏高，检查排风扇电容与轴承。",
        "customer": "松间医院",
        "site": "门诊楼",
        "priority": 3,
        "status": "done",
        "assignee_id": 6,
        "due_at": "2027-01-24T11:00:00",
        "resolution": "更换启动电容，连续运行观察正常。",
    },
    {
        "title": "江湾店厨房排水管疏通",
        "description": "后厨隔油池出水缓慢，使用高压水枪疏通。",
        "customer": "汐月酒店",
        "site": "江湾店",
        "priority": 2,
        "status": "done",
        "assignee_id": 3,
        "due_at": "2027-01-25T14:30:00",
        "resolution": "已疏通并回收废油，排水恢复顺畅。",
    },
    {
        "title": "云栖站水箱液位计校准",
        "description": "远传液位与现场玻璃管读数相差较大，重新校准。",
        "customer": "青禾物业",
        "site": "云栖站",
        "priority": 2,
        "status": "done",
        "assignee_id": 4,
        "due_at": "2027-01-26T10:00:00",
        "resolution": "两点校准完成，偏差回落至允许范围。",
    },
    {
        "title": "滨江站集水坑浮球更换",
        "description": "浮球开关卡滞，更换后复核高低水位启停。",
        "customer": "青禾物业",
        "site": "滨江站",
        "priority": 4,
        "status": "cancelled",
        "assignee_id": 1,
        "due_at": "2027-01-27T09:00:00",
        "resolution": "现场确认已由原维保单位处理，取消派单。",
    },
    {
        "title": "城北泵房配电室门锁修复",
        "description": "门禁闭锁不到位，调整锁舌与门框间隙。",
        "customer": "澄川水务",
        "site": "城北泵房",
        "priority": 1,
        "status": "cancelled",
        "assignee_id": None,
        "due_at": "2027-01-28T09:00:00",
        "resolution": "客户自行修复，取消上门。",
    },
    {
        "title": "东港仓叉车充电区插座检测",
        "description": "红外测温发现一处插座温升偏高，停电检测接线端子。",
        "customer": "栖岸物流",
        "site": "东港仓",
        "priority": 3,
        "status": "open",
        "assignee_id": None,
        "due_at": "2027-02-12T08:00:00",
        "resolution": None,
    },
    {
        "title": "门诊楼热水循环泵异响排查",
        "description": "夜间循环泵间歇异响，检查联轴器与管道支架。",
        "customer": "松间医院",
        "site": "门诊楼",
        "priority": 4,
        "status": "open",
        "assignee_id": None,
        "due_at": "2027-02-13T09:30:00",
        "resolution": None,
    },
    {
        "title": "江湾店大堂玻璃门地弹簧调整",
        "description": "地弹簧回位偏慢，调整定位螺丝并加注阻尼油。",
        "customer": "汐月酒店",
        "site": "江湾店",
        "priority": 2,
        "status": "open",
        "assignee_id": None,
        "due_at": "2027-02-14T13:00:00",
        "resolution": None,
    },
    {
        "title": "云栖站屋面避雷带紧固",
        "description": "巡查发现两处支架脱焊，补焊并做防腐处理。",
        "customer": "青禾物业",
        "site": "云栖站",
        "priority": 2,
        "status": "open",
        "assignee_id": None,
        "due_at": "2027-02-15T09:00:00",
        "resolution": None,
    },
]


def seed_if_empty(session_factory: sessionmaker[Session]) -> bool:
    with session_factory() as session:
        exists = session.scalar(select(func.count()).select_from(WorkOrder)) or 0
        if exists:
            return False
        for technician_id, name, team, active in TECHNICIANS:
            session.add(
                Technician(id=technician_id, name=name, team=team, active=active)
            )
        session.flush()
        created_base = datetime(2026, 11, 20, 8, 0, 0)
        for index, raw in enumerate(SEED_ORDERS, start=1):
            created_at = created_base.replace(day=min(28, 1 + (index % 28)))
            status = raw["status"]
            completed_at = (
                datetime.fromisoformat(raw["due_at"]) if status == "done" else None
            )
            session.add(
                WorkOrder(
                    id=index,
                    reference=f"工单-{1000 + index:04d}",
                    title=raw["title"],
                    description=raw["description"],
                    customer=raw["customer"],
                    site=raw["site"],
                    priority=raw["priority"],
                    status=status,
                    assignee_id=raw["assignee_id"],
                    due_at=datetime.fromisoformat(raw["due_at"]),
                    created_at=created_at,
                    updated_at=created_at,
                    version=1,
                    resolution=raw["resolution"],
                    completed_at=completed_at,
                )
            )
        session.commit()
        return True


def main() -> None:
    db_path = default_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    engine = make_engine(f"sqlite:///{db_path.as_posix()}")
    Base.metadata.create_all(engine)
    factory = make_session_factory(engine)
    created = seed_if_empty(factory)
    print(f"数据库：{db_path}")
    print("演示数据：已写入" if created else "演示数据：已存在，跳过")


if __name__ == "__main__":
    main()
