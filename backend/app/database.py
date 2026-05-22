import sqlite3
import os
from datetime import datetime

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
DB_PATH = os.path.join(DB_DIR, "kylin_agent.db")


def get_db():
    """获取数据库连接"""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """初始化数据库表"""
    conn = get_db()
    cursor = conn.cursor()

    # 审计日志表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            time TEXT NOT NULL,
            user TEXT DEFAULT 'admin',
            input TEXT,
            llm_output TEXT,
            command TEXT,
            risk_level TEXT DEFAULT 'low',
            risk_score INTEGER DEFAULT 0,
            tool_name TEXT,
            status TEXT DEFAULT 'pending',
            result TEXT,
            ip_address TEXT,
            duration_ms INTEGER,
            created_at TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # 风险规则表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS risk_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            keyword TEXT NOT NULL UNIQUE,
            risk_level TEXT DEFAULT 'medium',
            rule_type TEXT DEFAULT 'command',
            description TEXT,
            enabled INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now', 'localtime')),
            updated_at TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # 用户会话表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL UNIQUE,
            user TEXT DEFAULT 'admin',
            messages TEXT DEFAULT '[]',
            created_at TEXT DEFAULT (datetime('now', 'localtime')),
            updated_at TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # MCP 插件注册表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mcp_plugins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT,
            version TEXT DEFAULT '1.0',
            category TEXT DEFAULT 'custom',
            risk_level TEXT DEFAULT 'low',
            enabled INTEGER DEFAULT 1,
            config_path TEXT,
            created_at TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # 安全策略表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS security_policies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            policy_name TEXT NOT NULL UNIQUE,
            policy_type TEXT DEFAULT 'whitelist',
            pattern TEXT NOT NULL,
            action TEXT DEFAULT 'allow',
            enabled INTEGER DEFAULT 1,
            description TEXT,
            created_at TEXT DEFAULT (datetime('now', 'localtime')),
            updated_at TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)

    conn.commit()
    conn.close()
    print(f"数据库初始化完成: {DB_PATH}")


def seed_default_rules():
    """初始化默认风险规则"""
    conn = get_db()
    cursor = conn.cursor()

    default_rules = [
        ("rm -rf /", "critical", "command", "删除根目录"),
        ("rm -rf /*", "critical", "command", "删除所有文件"),
        ("mkfs", "critical", "command", "格式化磁盘"),
        ("dd if=", "critical", "command", "写入磁盘"),
        ("shutdown -h now", "critical", "command", "立即关机"),
        ("shutdown -r now", "critical", "command", "立即重启"),
        ("halt", "high", "command", "关机"),
        ("poweroff", "high", "command", "关机"),
        ("reboot", "high", "command", "重启系统"),
        ("chmod 777 /", "high", "command", "修改根目录权限"),
        ("chmod -R 777", "high", "command", "递归修改权限"),
        (":(){ :|:& };:", "critical", "command", "Fork炸弹"),
        ("iptables -F", "high", "command", "清空防火墙规则"),
        ("iptables -P INPUT DROP", "high", "command", "禁止所有入站"),
        ("sudo su -", "medium", "command", "切换到root"),
        ("sudo -i", "medium", "command", "切换到root"),
        ("userdel -rf", "high", "command", "强制删除用户"),
    ]

    for keyword, level, rule_type, desc in default_rules:
        try:
            cursor.execute("""
                INSERT OR IGNORE INTO risk_rules (keyword, risk_level, rule_type, description)
                VALUES (?, ?, ?, ?)
            """, (keyword, level, rule_type, desc))
        except Exception:
            pass

    conn.commit()
    conn.close()
