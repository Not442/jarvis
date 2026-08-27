# Authentication & Security Guide - Jarvis v2.2.0

## Overview

Jarvis v2.2.0 includes layered security:
1. **Role-Based Access Control (RBAC)** — 4 user roles with different permission levels
2. **Command Classification** — Commands classified by sensitivity level
3. **OTP Authentication** — Two-factor authentication for critical commands
4. **Audit Logging** — All actions logged for compliance

## User Roles

| Role | Commands | Critical (OTP) | Use Case |
|------|----------|---|----------|
| **VIEWER** | Safe only | ✗ | Read-only access |
| **USER** | Safe + Moderate | ✗ | Regular users |
| **POWER_USER** | Safe + Moderate + Sensitive | ✗ | Advanced users |
| **ADMIN** | All including Critical | ✓ | Full access with 2FA |

## Command Sensitivity Levels

### SAFE (everyone can execute)
```
list_files, show_files, show_directory, system_time, current_user, help
```

### MODERATE (USER+ role)
```
list_processes, show_tasks, disk_space, network_status, ping_google, system_info
```

### SENSITIVE (POWER_USER+ role)
```
environment_variables, list_connections, trace_route, list_all, process_list
```

### CRITICAL (ADMIN only, requires OTP)
```
running_apps, ps
```

## Setup & Usage

### 1. Register a User

```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "alice",
    "password": "secure-password-min-12-chars",
    "role": "user"
  }'

# Response:
{
  "success": true,
  "message": "User 'alice' created with ID 1. OTP Secret: JBSWY3DP...",
  "role": "user"
}
```

### 2. Login

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "alice",
    "password": "secure-password-min-12-chars"
  }'

# Response:
{
  "success": true,
  "token": "1",
  "username": "alice",
  "role": "user",
  "otp_enabled": false
}
```

**Save the token!** Use it as: `Authorization: Bearer 1`

### 3. Check Permissions

```bash
curl http://localhost:8000/auth/permissions \
  -H "Authorization: Bearer 1"

# Response:
{
  "success": true,
  "permissions": {
    "role": "user",
    "allowed_levels": ["safe", "moderate"],
    "allowed_commands": ["list_files", "show_files", "disk_space", ...],
    "total_allowed": 15
  }
}
```

### 4. Execute Commands

**Safe command (no OTP needed):**
```bash
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer 1" \
  -H "Content-Type: application/json" \
  -d '{
    "intent": "list_files",
    "description": "show me files"
  }'
```

**Sensitive command (POWER_USER+ role):**
```bash
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer 1" \
  -H "Content-Type: application/json" \
  -d '{
    "intent": "environment_variables",
    "description": "show environment"
  }'

# If user is POWER_USER, succeeds
# If user is USER, gets: 403 - "Role 'user' cannot execute 'sensitive' command"
```

**Critical command (ADMIN + OTP required):**
```bash
# First, enable OTP
curl -X POST http://localhost:8000/auth/otp/enable \
  -H "Authorization: Bearer 1"

# Response includes OTP secret and QR code
# Scan QR in authenticator (Google Authenticator, Authy, etc.)

# Now execute critical command with OTP
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer 1" \
  -H "Content-Type: application/json" \
  -d '{
    "intent": "running_apps",
    "description": "list running processes",
    "otp_code": "123456"
  }'

# Without OTP: 403 - "OTP required for critical commands"
# With invalid OTP: 403 - "OTP verification failed"
# With valid OTP: execution succeeds
```

## Creating Users with Different Roles

```bash
# Create viewer (read-only)
curl -X POST http://localhost:8000/auth/register \
  -d '{"username": "viewer1", "password": "pass123", "role": "viewer"}'

# Create power user
curl -X POST http://localhost:8000/auth/register \
  -d '{"username": "admin1", "password": "pass123", "role": "power_user"}'

# Create admin
curl -X POST http://localhost:8000/auth/register \
  -d '{"username": "admin", "password": "pass123", "role": "admin"}'
```

## OTP Setup (2FA)

### For Google Authenticator:

1. **Enable OTP:**
```bash
curl -X POST http://localhost:8000/auth/otp/enable \
  -H "Authorization: Bearer 1"
```

2. **Copy the QR URI from response**

3. **Open Google Authenticator app**
   - Tap "+"
   - Select "Scan QR code"
   - Scan the QR code from Jarvis

4. **Use 6-digit code from app for critical commands**

### Supported Authenticators:
- Google Authenticator
- Microsoft Authenticator
- Authy
- FreeOTP
- 1Password
- Bitwarden

## Audit Logging

All actions are logged to audit_log table:
- User login/logout
- Permission denied attempts
- Commands executed (success/fail)
- OTP enable/verify events
- Role changes

View audit log via database:
```bash
docker exec jarvis-agent sqlite3 /app/data/jarvis.db \
  "SELECT timestamp, action, command FROM audit_log ORDER BY timestamp DESC LIMIT 20;"
```

## Security Best Practices

### Passwords
- ✓ Min 12 characters
- ✓ Use random passwords
- ✓ Hashed with PBKDF2-SHA256 + salt
- ✗ Never store plaintext

### OTP
- ✓ Time-based (TOTP) - synced with authenticator
- ✓ 30-second window
- ✓ ±1 time window for clock skew
- ✗ One-time use per code

### Token Management
- ✓ Use Bearer token in Authorization header
- ✗ Don't include token in URLs or logs
- ✓ Rotate regularly (logout/login)

### Command Execution
- ✓ Whitelist all commands before allowing
- ✓ Classify by sensitivity level
- ✓ Log all executions with user ID
- ✓ Require OTP for critical ops
- ✗ Never allow shell injection

## Testing Scenarios

### Scenario 1: USER executing MODERATE command
```bash
# Should succeed (USER role has MODERATE permission)
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer 1" \
  -d '{"intent": "disk_space", "description": "check disk"}'
```

### Scenario 2: USER executing SENSITIVE command
```bash
# Should fail (USER role lacks SENSITIVE permission)
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer 1" \
  -d '{"intent": "environment_variables", "description": "show env"}'

# Response: 403 - "Role 'user' cannot execute 'sensitive' command"
```

### Scenario 3: ADMIN executing CRITICAL without OTP
```bash
# Should fail
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer 3" \
  -d '{"intent": "running_apps", "description": "list apps"}'

# Response: 403 - "OTP required for critical commands"
```

### Scenario 4: ADMIN executing CRITICAL with OTP
```bash
# Should succeed
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer 3" \
  -d '{
    "intent": "running_apps",
    "description": "list apps",
    "otp_code": "123456"
  }'

# Response: 200 - command executed
```

## Multi-User Setup Example

```bash
# Create users
curl -X POST http://localhost:8000/auth/register \
  -d '{"username": "alice", "password": "alice-pass", "role": "user"}'   # ID: 1

curl -X POST http://localhost:8000/auth/register \
  -d '{"username": "bob", "password": "bob-pass", "role": "power_user"}' # ID: 2

curl -X POST http://localhost:8000/auth/register \
  -d '{"username": "charlie", "password": "charlie-pass", "role": "admin"}' # ID: 3

# Login each user
# Alice: Bearer 1 (USER)
# Bob: Bearer 2 (POWER_USER)
# Charlie: Bearer 3 (ADMIN)

# Alice can execute: list_files, disk_space
# Bob can execute: list_files, disk_space, environment_variables
# Charlie can execute: everything + needs OTP for critical
```

## Migrating from API Key Auth

Old way (API key):
```bash
curl -X POST http://localhost:8000/execute \
  -H "X-API-Key: my-key" \
  -d '{"command": "echo test"}'
```

New way (user-based):
```bash
# Register user
curl -X POST http://localhost:8000/auth/register \
  -d '{"username": "user1", "password": "pass", "role": "user"}'

# Login to get token
curl -X POST http://localhost:8000/auth/login \
  -d '{"username": "user1", "password": "pass"}'

# Use token for all requests
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer 1" \
  -d '{"intent": "list_files", "description": "show files"}'
```

## Troubleshooting

### "Invalid role" error
Roles must be: `viewer`, `user`, `power_user`, `admin`

### "Bearer token required" error
Add header: `Authorization: Bearer <user-id>`

### "Permission denied" on safe command
Check user role and command classification in `COMMAND_LEVELS`

### OTP not working
- Ensure authenticator time is synced (Settings → Sync time)
- Check you're using current 6-digit code (changes every 30s)
- Re-enable OTP if codes keep failing

## Advanced Configuration

To add custom command sensitivity levels, edit `app.py`:

```python
COMMAND_LEVELS = {
    "your_command": CommandLevel.CRITICAL,  # Critical level
    "another_command": CommandLevel.SENSITIVE,
    ...
}
```

To add new roles, edit `auth.py`:

```python
class Role(str, Enum):
    CUSTOM_ROLE = "custom_role"

ROLE_PERMISSIONS = {
    Role.CUSTOM_ROLE: [CommandLevel.SAFE, CommandLevel.MODERATE],
    ...
}
```
