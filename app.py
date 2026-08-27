import os
import subprocess
import json
import logging
import sqlite3
import hashlib
import secrets
import time
import pyotp
from datetime import datetime
from enum import Enum
from fastapi import FastAPI, HTTPException, Depends, Header
from pydantic import BaseModel
from typing import Optional, Dict, Any, List, Tuple
import asyncio

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database
DATABASE = "/app/data/jarvis.db"
os.makedirs(os.path.dirname(DATABASE), exist_ok=True)

# ===== AUTH MODULE =====

class Role(str, Enum):
    ADMIN = "admin"
    POWER_USER = "power_user"
    USER = "user"
    VIEWER = "viewer"

class CommandLevel(str, Enum):
    SAFE = "safe"
    MODERATE = "moderate"
    SENSITIVE = "sensitive"
    CRITICAL = "critical"

COMMAND_LEVELS = {
    "list_files": CommandLevel.SAFE,
    "show_files": CommandLevel.SAFE,
    "show_directory": CommandLevel.SAFE,
    "system_time": CommandLevel.SAFE,
    "current_user": CommandLevel.SAFE,
    "list_processes": CommandLevel.MODERATE,
    "disk_space": CommandLevel.MODERATE,
    "network_status": CommandLevel.MODERATE,
    "environment_variables": CommandLevel.SENSITIVE,
    "list_connections": CommandLevel.SENSITIVE,
    "running_apps": CommandLevel.CRITICAL,
    "ps": CommandLevel.CRITICAL,
}

ROLE_PERMISSIONS = {
    Role.VIEWER: [CommandLevel.SAFE],
    Role.USER: [CommandLevel.SAFE, CommandLevel.MODERATE],
    Role.POWER_USER: [CommandLevel.SAFE, CommandLevel.MODERATE, CommandLevel.SENSITIVE],
    Role.ADMIN: [CommandLevel.SAFE, CommandLevel.MODERATE, CommandLevel.SENSITIVE, CommandLevel.CRITICAL],
}

def init_auth_db():
    """Initialize auth database"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            otp_secret TEXT,
            otp_enabled INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            is_active INTEGER DEFAULT 1
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            command TEXT,
            result TEXT,
            timestamp TEXT NOT NULL
        )
    """)
    
    conn.commit()
    conn.close()

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return f"{salt}${hashed.hex()}"

def verify_password(password: str, hash_value: str) -> bool:
    try:
        salt, hashed = hash_value.split('$')
        test_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return test_hash.hex() == hashed
    except:
        return False

def create_user(username: str, password: str, role: Role) -> Tuple[bool, str]:
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        password_hash = hash_password(password)
        otp_secret = pyotp.random_base32()
        
        cursor.execute("""
            INSERT INTO users (username, password_hash, role, otp_secret, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (username, password_hash, role.value, otp_secret, datetime.utcnow().isoformat()))
        
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        return True, f"User created (ID: {user_id}). OTP Secret: {otp_secret}"
    except sqlite3.IntegrityError:
        return False, f"User '{username}' already exists"
    except Exception as e:
        return False, str(e)

def authenticate_user(username: str, password: str) -> Optional[Dict]:
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, role, otp_enabled, otp_secret, password_hash, is_active FROM users WHERE username = ?", (username,))
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return None
        
        user_id, user, role, otp_enabled, otp_secret, password_hash, is_active = result
        
        if not is_active or not verify_password(password, password_hash):
            return None
        
        return {
            "id": user_id,
            "username": user,
            "role": role,
            "otp_enabled": bool(otp_enabled),
            "otp_secret": otp_secret
        }
    except:
        return None

def enable_otp(user_id: int) -> Tuple[bool, str]:
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("SELECT otp_secret FROM users WHERE id = ?", (user_id,))
        result = cursor.fetchone()
        
        if not result:
            return False, "User not found"
        
        otp_secret = result[0]
        cursor.execute("UPDATE users SET otp_enabled = 1 WHERE id = ?", (user_id,))
        conn.commit()
        conn.close()
        
        totp = pyotp.TOTP(otp_secret)
        qr_uri = totp.provisioning_uri(name=f"jarvis-{user_id}", issuer_name="Jarvis")
        return True, f"OTP enabled. QR: {qr_uri}"
    except Exception as e:
        return False, str(e)

def verify_otp(user_id: int, otp_code: str) -> Tuple[bool, str]:
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("SELECT otp_secret, otp_enabled FROM users WHERE id = ?", (user_id,))
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return False, "User not found"
        
        otp_secret, otp_enabled = result
        if not otp_enabled:
            return False, "OTP not enabled"
        
        totp = pyotp.TOTP(otp_secret)
        if totp.verify(otp_code, valid_window=1):
            return True, "OTP verified"
        return False, "Invalid OTP"
    except Exception as e:
        return False, str(e)

def can_execute_command(user_id: int, intent: str, otp_code: Optional[str] = None) -> Tuple[bool, str]:
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("SELECT role, otp_enabled FROM users WHERE id = ?", (user_id,))
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return False, "User not found"
        
        role_str, otp_enabled = result
        role = Role(role_str)
        command_level = COMMAND_LEVELS.get(intent, CommandLevel.MODERATE)
        allowed_levels = ROLE_PERMISSIONS.get(role, [])
        
        if command_level not in allowed_levels:
            return False, f"Role '{role.value}' cannot execute '{command_level.value}' command"
        
        if command_level == CommandLevel.CRITICAL:
            if not otp_code:
                return False, "OTP required for critical commands"
            otp_valid, msg = verify_otp(user_id, otp_code)
            if not otp_valid:
                return False, f"OTP failed: {msg}"
        
        return True, "Permission granted"
    except Exception as e:
        return False, str(e)

def log_audit(user_id: int, action: str, command: Optional[str] = None, result: Optional[str] = None):
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO audit_log (user_id, action, command, result, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, action, command, result, datetime.utcnow().isoformat()))
        conn.commit()
        conn.close()
    except:
        pass

def get_user_permissions(user_id: int) -> Dict:
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("SELECT role FROM users WHERE id = ?", (user_id,))
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return {}
        
        role = Role(result[0])
        allowed_levels = ROLE_PERMISSIONS.get(role, [])
        allowed_commands = [cmd for cmd, level in COMMAND_LEVELS.items() if level in allowed_levels]
        
        return {
            "role": role.value,
            "allowed_levels": [level.value for level in allowed_levels],
            "allowed_commands": allowed_commands,
            "total": len(allowed_commands)
        }
    except:
        return {}

init_auth_db()

# ===== MAIN APP =====

API_KEY = os.getenv("JARVIS_API_KEY", "jarvis-default-key-change-in-production")

def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS command_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            command TEXT NOT NULL,
            exit_code INTEGER,
            output TEXT,
            error TEXT,
            user_input TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

def verify_api_key(x_api_key: str = Header(None)):
    if x_api_key is None or x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key

def verify_user_session(authorization: str = Header(None)) -> Dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer token required")
    try:
        token = authorization.split(" ")[1]
        user_id = int(token)
        return {"user_id": user_id}
    except:
        raise HTTPException(status_code=401, detail="Invalid token")

# Pydantic Models
class LoginRequest(BaseModel):
    username: str
    password: str

class CreateUserRequest(BaseModel):
    username: str
    password: str
    role: str = "user"

class NLPRequest(BaseModel):
    intent: str
    description: str
    otp_code: Optional[str] = None

class Command(BaseModel):
    command: str
    timeout: Optional[int] = 30

# Intent Map
INTENT_MAP = {
    "list_files": "dir",
    "show_files": "dir",
    "show_directory": "pwd",
    "current_user": "whoami",
    "system_time": "date",
    "disk_space": "df -h",
    "network_status": "ipconfig",
    "list_processes": "tasklist",
    "show_tasks": "tasklist",
    "environment_variables": "set",
    "list_connections": "netstat -an",
    "running_apps": "tasklist",
    "ps": "tasklist",
}

app = FastAPI(title="Jarvis Secure", version="2.2.0")

def log_command(command: str, exit_code: int, output: str, error: str, user_input: str = None):
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO command_history (timestamp, command, exit_code, output, error, user_input)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (datetime.utcnow().isoformat(), command, exit_code, output[:500], error[:500], user_input))
        conn.commit()
        command_id = cursor.lastrowid
        conn.close()
        return command_id
    except:
        return None

# ===== ENDPOINTS =====

@app.post("/auth/register")
async def register_user(req: CreateUserRequest):
    try:
        role = Role(req.role.lower())
    except:
        raise HTTPException(status_code=400, detail=f"Invalid role")
    success, msg = create_user(req.username, req.password, role)
    if not success:
        raise HTTPException(status_code=400, detail=msg)
    return {"success": True, "message": msg}

@app.post("/auth/login")
async def login(req: LoginRequest):
    user = authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    log_audit(user['id'], "LOGIN")
    return {"success": True, "token": str(user['id']), "username": user['username'], "role": user['role']}

@app.post("/auth/otp/enable")
async def enable_otp_endpoint(user_data: Dict = Depends(verify_user_session)):
    success, msg = enable_otp(user_data['user_id'])
    if not success:
        raise HTTPException(status_code=400, detail=msg)
    log_audit(user_data['user_id'], "OTP_ENABLED")
    return {"success": True, "message": msg}

@app.get("/auth/permissions")
async def get_permissions(user_data: Dict = Depends(verify_user_session)):
    perms = get_user_permissions(user_data['user_id'])
    return {"success": True, "permissions": perms}

@app.post("/nlp/intent")
async def execute_intent(req: NLPRequest, user_data: Dict = Depends(verify_user_session)):
    intent = req.intent.lower().strip()
    user_id = user_data['user_id']
    
    if intent not in INTENT_MAP:
        raise HTTPException(status_code=400, detail=f"Unknown intent: {intent}")
    
    can_exec, msg = can_execute_command(user_id, intent, req.otp_code)
    if not can_exec:
        log_audit(user_id, "PERMISSION_DENIED", intent, msg)
        raise HTTPException(status_code=403, detail=msg)
    
    try:
        result = await asyncio.to_thread(
            subprocess.run,
            INTENT_MAP[intent],
            shell=True,
            capture_output=True,
            text=True,
            timeout=30
        )
        command_id = log_command(INTENT_MAP[intent], result.returncode, result.stdout, result.stderr, req.description)
        log_audit(user_id, "COMMAND_EXECUTED", intent, "OK" if result.returncode == 0 else "FAILED")
        
        return {
            "success": result.returncode == 0,
            "intent": intent,
            "output": result.stdout[:1000],
            "error": result.stderr[:500] if result.returncode != 0 else None,
            "command_id": command_id or 0
        }
    except Exception as e:
        log_audit(user_id, "COMMAND_FAILED", intent, str(e))
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health():
    return {"status": "healthy", "agent": "jarvis", "version": "2.2.0"}

@app.get("/")
async def root():
    return {
        "agent": "Jarvis v2.2.0 (Secure)",
        "auth": "Role-based + OTP",
        "endpoints": {
            "register": "/auth/register (POST)",
            "login": "/auth/login (POST)",
            "otp_enable": "/auth/otp/enable (POST + Bearer)",
            "permissions": "/auth/permissions (GET + Bearer)",
            "execute": "/nlp/intent (POST + Bearer)",
            "health": "/health",
            "docs": "/docs"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
