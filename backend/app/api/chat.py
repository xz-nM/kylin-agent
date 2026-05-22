from fastapi import APIRouter
from app.tools.system_tool import get_system_info

router = APIRouter()


@router.get("/system")
def system_info():

    return get_system_info()