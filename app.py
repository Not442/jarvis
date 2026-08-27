import os
import subprocess
import json
import logging
import sqlite3
from datetime import datetime
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import asyncio
from functools import lru_cache
import hashlib

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize database
DATABASE = "/app/data/jarvis.db"
os.makedirs(os.path.dirname(DATABASE), exist_ok=True)

def init_db():
    """Initialize SQLite database for command history"""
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

# API Key Authentication
API_KEY = os.getenv("JARVIS_API_KEY", "jarvis-default-key-change-in-production")

def verify_api_key(x_api_key: str = Header(None)):
    """Verify API key from header"""
    if x_api_key is None:
        raise HTTPException(status_code=401, detail="API key required (X-API-Key header)")
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API key")
    return x_api_key

# Pydantic Models
class Command(BaseModel):
    command: str
    args: Optional[list] = []
    timeout: Optional[int] = 30

class NLPRequest(BaseModel):
    intent: str
    description: str

class CommandResponse(BaseModel):
    success: bool
    output: str
    error: Optional[str] = None
    exit_code: int
    timestamp: str
    command_id: int

class HistoryEntry(BaseModel):
    id: int
    timestamp: str
    command: str
    exit_code: int
    user_input: Optional[str] = None

# Command Whitelist - Expanded
SAFE_COMMANDS = {
    # System info
    "dir", "ls", "echo", "pwd", "whoami", "date", "calc", "powershell", "cmd",
    # File operations
    "cat", "type", "copy", "cp", "move", "mv", "del", "rm", "mkdir", "rmdir",
    # Network
    "ping", "ipconfig", "ifconfig", "netstat", "tracert", "traceroute",
    # Process
    "tasklist", "ps", "taskkill", "kill",
    # Disk
    "diskutil", "df", "du",
    # Search
    "findstr", "find", "grep",
    # Archive
    "tar", "zip", "unzip",
    # Text processing
    "sort", "wc", "head", "tail"
}

# Intent-to-Command mapping (NLP)
INTENT_MAP = {
    # System Info
    "list_files": "dir",
    "show_directory": "pwd",
    "current_user": "whoami",
    "system_time": "date",
    "system_info": "systeminfo",
    "os_version": "ver",
    
    # Network
    "network_status": "ipconfig",
    "check_network": "ping 8.8.8.8",
    "ping_google": "ping 8.8.8.8",
    "list_connections": "netstat -an",
    "trace_route": "tracert 8.8.8.8",
    "dns_lookup": "ipconfig /all",
    "network_interfaces": "ipconfig /all",
    
    # Disk & Storage
    "disk_space": "df -h",
    "disk_usage": "diskutil list",
    "free_space": "df -h",
    "storage_info": "df -h",
    "check_disk": "df -h",
    
    # Processes
    "list_processes": "tasklist",
    "show_tasks": "tasklist",
    "running_apps": "tasklist",
    "ps": "tasklist",
    "process_list": "tasklist",
    
    # Files
    "show_files": "dir",
    "list_all": "dir /A",
    "find_file": "dir",
    "search_files": "dir",
    "file_list": "dir",
    
    # Time
    "what_time": "date",
    "current_time": "date",
    "date_now": "date",
    "show_time": "date",
    
    # Environment
    "environment_variables": "set",
    "show_env": "set",
    "list_env": "set",
    "env_vars": "set",
    
    # Echo/Test
    "echo_test": "echo Jarvis is online",
    "test_connection": "echo OK",
    "health_test": "echo alive",
    
    # Help
    "help": "echo Available intents: list_files, current_user, network_status, list_processes, disk_space, system_time",
    "show_help": "echo Available intents: list_files, current_user, network_status, list_processes, disk_space, system_time",
    "available_commands": "echo Available intents: list_files, current_user, network_status, list_processes, disk_space, system_time"
}

app = FastAPI(title="Jarvis - Computer Control Agent", version="2.0.0")

def log_command(command: str, exit_code: int, output: str, error: str, user_input: str = None):
    """Log command to database"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO command_history (timestamp, command, exit_code, output, error, user_input)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            datetime.utcnow().isoformat(),
            command,
            exit_code,
            output[:500],  # Truncate output
            error[:500],
            user_input
        ))
        conn.commit()
        command_id = cursor.lastrowid
        conn.close()
        return command_id
    except Exception as e:
        logger.error(f"Failed to log command: {str(e)}")
        return None

@app.on_event("startup")
async def startup():
    """Startup event"""
    logger.info(f"Jarvis Agent v2.1.0 starting up with {len(INTENT_MAP)} intents")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "agent": "jarvis",
        "version": "2.1.0",
        "intents_loaded": len(INTENT_MAP),
        "timestamp": datetime.utcnow().isoformat()
    }

@app.post("/execute")
async def execute_command(cmd: Command, api_key: str = Depends(verify_api_key)) -> CommandResponse:
    """Execute a system command safely"""
    try:
        command_name = cmd.command.split()[0].lower()
        
        if command_name not in SAFE_COMMANDS:
            raise HTTPException(
                status_code=403,
                detail=f"Command '{command_name}' is not whitelisted. Allowed: {', '.join(sorted(SAFE_COMMANDS)[:10])}..."
            )
        
        result = await asyncio.to_thread(
            subprocess.run,
            cmd.command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=cmd.timeout
        )
        
        timestamp = datetime.utcnow().isoformat()
        command_id = log_command(cmd.command, result.returncode, result.stdout, result.stderr)
        
        return CommandResponse(
            success=result.returncode == 0,
            output=result.stdout,
            error=result.stderr if result.returncode != 0 else None,
            exit_code=result.returncode,
            timestamp=timestamp,
            command_id=command_id or 0
        )
    
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=408, detail="Command execution timed out")
    except Exception as e:
        logger.error(f"Command execution failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/nlp/intent")
async def process_nlp_intent(req: NLPRequest, api_key: str = Depends(verify_api_key)):
    """Convert natural language intent to command with fuzzy matching"""
    intent = req.intent.lower().strip()
    
    # Exact match first
    if intent in INTENT_MAP:
        command = INTENT_MAP[intent]
    else:
        # Fuzzy matching for typos/variations
        best_match = None
        best_score = 0
        for key in INTENT_MAP.keys():
            score = sum(1 for a, b in zip(intent, key) if a == b) / max(len(intent), len(key))
            if score > best_score and score > 0.6:  # 60% match threshold
                best_score = score
                best_match = key
        
        if best_match:
            intent = best_match
            command = INTENT_MAP[intent]
        else:
            available_intents = sorted(list(INTENT_MAP.keys()))
            raise HTTPException(
                status_code=400,
                detail=f"Unknown intent '{req.intent}'. Available: {available_intents[:15]}... (Total: {len(available_intents)})"
            )
    
    try:
        result = await asyncio.to_thread(
            subprocess.run,
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        timestamp = datetime.utcnow().isoformat()
        command_id = log_command(command, result.returncode, result.stdout, result.stderr, req.description)
        
        return {
            "success": result.returncode == 0,
            "intent": intent,
            "executed_command": command,
            "output": result.stdout[:1000],  # Limit output
            "error": result.stderr[:1000] if result.returncode != 0 else None,
            "timestamp": timestamp,
            "command_id": command_id or 0
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/history")
async def get_command_history(limit: int = 10, api_key: str = Depends(verify_api_key)) -> List[HistoryEntry]:
    """Retrieve command execution history"""
    try:
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, timestamp, command, exit_code, user_input
            FROM command_history
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        conn.close()
        
        return [HistoryEntry(
            id=row['id'],
            timestamp=row['timestamp'],
            command=row['command'],
            exit_code=row['exit_code'],
            user_input=row['user_input']
        ) for row in rows]
    except Exception as e:
        logger.error(f"Failed to retrieve history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/system-info")
async def get_system_info(api_key: str = Depends(verify_api_key)) -> Dict[str, Any]:
    """Get system information"""
    try:
        return {
            "os": os.name,
            "hostname": os.environ.get("COMPUTERNAME", os.environ.get("HOSTNAME", "unknown")),
            "user": os.environ.get("USERNAME", os.environ.get("USER", "unknown")),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to get system info: {str(e)}")
        return {"error": str(e)}

@app.get("/intents")
async def list_all_intents(api_key: str = Depends(verify_api_key)):
    """List all available intents and their mapped commands"""
    intents_by_category = {}
    categories = {
        "System": ["system_time", "system_info", "os_version", "current_user", "show_directory", "environment_variables"],
        "Files": ["list_files", "show_files", "list_all", "find_file", "search_files", "file_list"],
        "Network": ["network_status", "check_network", "ping_google", "list_connections", "trace_route", "dns_lookup", "network_interfaces"],
        "Storage": ["disk_space", "disk_usage", "free_space", "storage_info", "check_disk"],
        "Processes": ["list_processes", "show_tasks", "running_apps", "ps", "process_list"],
        "Time": ["what_time", "current_time", "date_now", "show_time", "system_time"],
        "Testing": ["echo_test", "test_connection", "health_test", "help", "show_help", "available_commands"]
    }
    
    for category, intents in categories.items():
        intents_by_category[category] = {
            intent: INTENT_MAP.get(intent, "N/A") for intent in intents if intent in INTENT_MAP
        }
    
    return {
        "total_intents": len(INTENT_MAP),
        "intents_by_category": intents_by_category
    }

@app.get("/")
async def root():
    """Welcome endpoint"""
    return {
        "agent": "Jarvis v2.1.0",
        "status": "online",
        "description": "Computer control agent with 40+ intents, command execution, NLP intent processing, and command history",
        "endpoints": {
            "health": "/health (GET)",
            "execute": "/execute (POST, requires X-API-Key)",
            "nlp_intent": "/nlp/intent (POST, requires X-API-Key)",
            "intents": "/intents (GET, requires X-API-Key) - list all available intents",
            "history": "/history (GET, requires X-API-Key)",
            "system_info": "/system-info (GET, requires X-API-Key)",
            "docs": "/docs (Swagger UI)"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
