from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db, seed_default_rules
from app.api.chat import router as chat_router
from app.api.command import router as command_router
from app.api.ai_chat import router as ai_chat_router
from app.api.repair import router as repair_router
from app.api.audit import router as audit_router
from app.api.risk_rules import router as risk_rules_router
from app.api.mcp_manage import router as mcp_manage_router
from app.api.security_policy import router as security_policy_router
from app.api.session import router as session_router
from app.websocket.monitor_ws import router as monitor_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时初始化数据库和默认规则
    init_db()
    seed_default_rules()
    print("系统初始化完成")
    yield
    print("系统关闭")


app = FastAPI(lifespan=lifespan)

# 允许前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(chat_router)
app.include_router(command_router)
app.include_router(ai_chat_router)
app.include_router(repair_router)
app.include_router(audit_router)
app.include_router(risk_rules_router)
app.include_router(mcp_manage_router)
app.include_router(security_policy_router)
app.include_router(session_router)
app.include_router(monitor_router)


@app.get("/")
def root():
    return {
        "message": "麒麟安全智能运维 Agent V1.0",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "kylin-agent"
    }
