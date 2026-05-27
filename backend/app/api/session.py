"""
会话管理 API — 支持多轮对话历史
"""
import json
import uuid
import time
from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.database import get_db

router = APIRouter()


class SessionCreate(BaseModel):
    title: str = "新对话"


class MessageAdd(BaseModel):
    role: str  # "user" or "assistant"
    content: str


@router.get("/sessions")
def list_sessions():
    """列出所有会话"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, session_id, user, title, created_at, updated_at FROM user_sessions ORDER BY updated_at DESC"
    )
    rows = cursor.fetchall()
    sessions = []
    for row in rows:
        try:
            msgs = json.loads(
                cursor.execute(
                    "SELECT messages FROM user_sessions WHERE session_id=?",
                    (row["session_id"],)
                ).fetchone()["messages"]
            )
            msg_count = len(msgs)
        except Exception:
            msg_count = 0

        sessions.append({
            "id": row["id"],
            "session_id": row["session_id"],
            "user": row["user"],
            "title": row["title"],
            "message_count": msg_count,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        })
    conn.close()
    return {"sessions": sessions, "total": len(sessions)}


@router.post("/sessions")
def create_session(session: SessionCreate):
    """创建新会话"""
    session_id = str(uuid.uuid4())[:8]
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO user_sessions (session_id, user, title, messages, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
        (session_id, "admin", session.title, json.dumps([], ensure_ascii=False), now, now),
    )
    conn.commit()
    conn.close()
    return {
        "status": "success",
        "session_id": session_id,
        "title": session.title,
        "created_at": now,
    }


@router.get("/sessions/{session_id}")
def get_session(session_id: str):
    """获取单个会话详情"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM user_sessions WHERE session_id=?",
        (session_id,),
    )
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="会话不存在")

    try:
        messages = json.loads(row["messages"])
    except Exception:
        messages = []

    return {
        "session_id": row["session_id"],
        "user": row["user"],
        "title": row["title"],
        "messages": messages,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


@router.post("/sessions/{session_id}/messages")
def add_message(session_id: str, msg: MessageAdd):
    """向会话添加消息"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT messages FROM user_sessions WHERE session_id=?",
        (session_id,),
    )
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="会话不存在")

    try:
        messages = json.loads(row["messages"])
    except Exception:
        messages = []

    messages.append({
        "role": msg.role,
        "content": msg.content,
        "time": datetime.now().strftime("%H:%M:%S"),
    })

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 自动更新标题（取用户第一条消息前30字符）
    title = None
    if len(messages) <= 2:
        first_user_msg = next((m["content"] for m in messages if m["role"] == "user"), None)
        if first_user_msg:
            title = first_user_msg[:30] + ("..." if len(first_user_msg) > 30 else "")

    if title:
        cursor.execute(
            "UPDATE user_sessions SET messages=?, updated_at=?, title=? WHERE session_id=?",
            (json.dumps(messages, ensure_ascii=False), now, title, session_id),
        )
    else:
        cursor.execute(
            "UPDATE user_sessions SET messages=?, updated_at=? WHERE session_id=?",
            (json.dumps(messages, ensure_ascii=False), now, session_id),
        )

    conn.commit()
    conn.close()
    return {"status": "success", "message_count": len(messages)}


@router.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    """删除会话"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM user_sessions WHERE session_id=?", (session_id,))
    conn.commit()
    conn.close()
    return {"status": "success", "message": "会话已删除"}
