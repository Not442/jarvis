import hashlib
import secrets
import time
import pyotp
import json
import sqlite3
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, Dict, List, Tuple

DATABASE = "/app/data/jarvis.db"

class Role(str, Enum):
    """User roles with permission levels"""
    ADMIN = "admin"           # Full access
    POWER_USER = "power_user" # Most commands, no system-level
    USER = "user"             # Safe commands only
    VIEWER = "viewer"         # Read-only

class CommandLevel(str, Enum):
    """Command sensitivity levels"""
    SAFE = "safe"             # Everyone
    MODERATE = "moderate"     # USER+ role
    SENSITIVE = "sensitive"   # POWER_USER+ role
    CRITICAL = "critical"     # ADMIN only, requires OTP

# Command classification by sensitivity
COMMAND_LEVELS = {
    # Safe (everyone)
    "list_files": CommandLevel.SAFE,
    "show_files": CommandLevel.SAFE,
    "show_directory": CommandLevel.SAFE,
    "system_time": CommandLevel.SAFE,
    "current_user": CommandLevel.SAFE,
    "help": CommandLevel.SAFE,
    "echo_test": CommandLevel.SAFE,
    "health_test": CommandLevel.SAFE,
    
    # Moderate (USER+)
    "list_processes": CommandLevel.MODERATE,
    "show_tasks": CommandLevel.MODERATE,
    "disk_space": CommandLevel.MODERATE,
    "network_status": CommandLevel.MODERATE,
    "ping_google": CommandLevel.MODERATE,
    "check_network": CommandLevel.MODERATE,
    "system_info": CommandLevel.MODERATE,
    
    # Sensitive (POWER_USER+)
    "environment_variables": CommandLevel.SENSITIVE,
    "list_connections": CommandLevel.SENSITIVE,
    "trace_route": CommandLevel.SENSITIVE,
    "list_all": CommandLevel.SENSITIVE,
    "process_list": CommandLevel.SENSITIVE,
    
    # Critical (ADMIN only, requires OTP)
    "running_apps": CommandLevel.CRITICAL,
    "ps": CommandLevel.CRITICAL,
}

# Permission matrix
ROLE_PERMISSIONS = {
    Role.VIEWER: [CommandLevel.SAFE],
    Role.USER: [CommandLevel.SAFE, CommandLevel.MODERATE],
    Role.POWER_USER: [CommandLevel.SAFE, CommandLevel.MODERATE, CommandLevel.SENSITIVE],
    Role.ADMIN: [CommandLevel.SAFE, CommandLevel.MODERATE, CommandLevel.SENSITIVE, CommandLevel.CRITICAL],
}

def init_auth_db():
    """Initialize authentication database"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            otp_secret TEXT,
            otp_enabled INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            last_login TEXT,
            is_active INTEGER DEFAULT 1
        )
    """)
    
    # OTP sessions (temporary)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS otp_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            otp_code TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            used INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    
    # Audit log
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            command TEXT,
            result TEXT,
            ip_address TEXT,
            timestamp TEXT NOT NULL
        )
    """)
    
    conn.commit()
    conn.close()

def hash_password(password: str) -> str:
    """Hash password with salt"""
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return f"{salt}${hashed.hex()}"

def verify_password(password: str, hash_value: str) -> bool:
    """Verify password against hash"""
    try:
        salt, hashed = hash_value.split('$')
        test_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return test_hash.hex() == hashed
    except Exception:
        return False

def create_user(username: str, password: str, role: Role = Role.USER) -> Tuple[bool, str]:
    """Create new user"""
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
        
        return True, f"User '{username}' created with ID {user_id}. OTP Secret: {otp_secret}"
    except sqlite3.IntegrityError:
        return False, f"User '{username}' already exists"
    except Exception as e:
        return False, str(e)

def authenticate_user(username: str, password: str) -> Optional[Dict]:
    """Authenticate user and return user data"""
    try:
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, username, role, otp_enabled, otp_secret, is_active
            FROM users WHERE username = ?
        """, (username,))
        
        user = cursor.fetchone()
        conn.close()
        
        if not user:
            return None
        
        if not user['is_active']:
            return None
        
        # Verify password separately (fetch hash)
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("SELECT password_hash FROM users WHERE id = ?", (user['id'],))
        result = cursor.fetchone()
        conn.close()
        
        if not result or not verify_password(password, result[0]):
            return None
        
        return {
            "id": user['id'],
            "username": user['username'],
            "role": user['role'],
            "otp_enabled": bool(user['otp_enabled']),
            "otp_secret": user['otp_secret']
        }
    except Exception:
        return None

def enable_otp(user_id: int) -> Tuple[bool, str]:
    """Enable OTP for user"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        cursor.execute("SELECT otp_secret FROM users WHERE id = ?", (user_id,))
        result = cursor.fetchone()
        
        if not result:
            return False, "User not found"
        
        otp_secret = result[0]
        
        cursor.execute("""
            UPDATE users SET otp_enabled = 1 WHERE id = ?
        """, (user_id,))
        
        conn.commit()
        conn.close()
        
        totp = pyotp.TOTP(otp_secret)
        qr_uri = totp.provisioning_uri(name=f"jarvis-user-{user_id}", issuer_name="Jarvis")
        
        return True, f"OTP enabled. QR URI: {qr_uri}. Secret: {otp_secret}"
    except Exception as e:
        return False, str(e)

def verify_otp(user_id: int, otp_code: str) -> Tuple[bool, str]:
    """Verify OTP code"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT otp_secret, otp_enabled FROM users WHERE id = ?
        """, (user_id,))
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return False, "User not found"
        
        otp_secret, otp_enabled = result
        
        if not otp_enabled:
            return False, "OTP not enabled for this user"
        
        totp = pyotp.TOTP(otp_secret)
        if totp.verify(otp_code, valid_window=1):  # Allow ±1 time window
            return True, "OTP verified"
        else:
            return False, "Invalid OTP code"
    except Exception as e:
        return False, str(e)

def can_execute_command(user_id: int, intent: str, require_otp: bool = False, otp_code: Optional[str] = None) -> Tuple[bool, str]:
    """Check if user can execute command"""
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
        
        # Get command level
        command_level = COMMAND_LEVELS.get(intent, CommandLevel.MODERATE)
        
        # Check permissions
        allowed_levels = ROLE_PERMISSIONS.get(role, [])
        if command_level not in allowed_levels:
            return False, f"Role '{role.value}' cannot execute '{command_level.value}' command '{intent}'"
        
        # Check if OTP required
        if command_level == CommandLevel.CRITICAL:
            if not otp_code:
                return False, "OTP required for critical commands"
            
            otp_valid, msg = verify_otp(user_id, otp_code)
            if not otp_valid:
                return False, f"OTP verification failed: {msg}"
        
        return True, "Permission granted"
    except Exception as e:
        return False, str(e)

def change_user_role(user_id: int, new_role: Role) -> Tuple[bool, str]:
    """Change user role (admin only)"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE users SET role = ? WHERE id = ?
        """, (new_role.value, user_id))
        
        conn.commit()
        conn.close()
        
        return True, f"User role changed to '{new_role.value}'"
    except Exception as e:
        return False, str(e)

def log_audit(user_id: int, action: str, command: Optional[str] = None, result: Optional[str] = None, ip_address: Optional[str] = None):
    """Log action for audit trail"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO audit_log (user_id, action, command, result, ip_address, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, action, command, result, ip_address, datetime.utcnow().isoformat()))
        
        conn.commit()
        conn.close()
    except Exception:
        pass

def get_user_permissions(user_id: int) -> Dict:
    """Get all permissions for user"""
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
        
        # Get commands for this role
        allowed_commands = [
            cmd for cmd, level in COMMAND_LEVELS.items()
            if level in allowed_levels
        ]
        
        return {
            "role": role.value,
            "allowed_levels": [level.value for level in allowed_levels],
            "allowed_commands": allowed_commands,
            "total_allowed": len(allowed_commands)
        }
    except Exception:
        return {}

# Initialize on import
init_auth_db()

# Export INTENT_MAP for app.py (will be defined in app.py, this is just for typing)
