from fastapi import APIRouter, Query
from app.services.audit_service import get_audit_logs, get_audit_statistics

router = APIRouter()


@router.get("/audit/logs")
def list_audit_logs(
    risk_level: str = Query(None, description="风险等级筛选"),
    user: str = Query(None, description="操作员检索"),
    start_time: str = Query(None, description="开始时间"),
    end_time: str = Query(None, description="结束时间"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100)
):
    """查询审计日志"""
    return get_audit_logs(
        risk_level=risk_level,
        user=user,
        start_time=start_time,
        end_time=end_time,
        page=page,
        page_size=page_size
    )


@router.get("/audit/statistics")
def audit_statistics():
    """获取审计统计信息"""
    return get_audit_statistics()
