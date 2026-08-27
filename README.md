# Jarvis v2.0.0 - Computer Control Agent

Containerized agent system with command execution, NLP intent processing, authentication, and persistent logging.

## Features

- **API Key Authentication**: Secure all endpoints with `X-API-Key` header
- **Command Execution**: Safely run whitelisted system commands
- **NLP Intent Processing**: Convert natural language to commands (e.g., "show_directory" → "pwd")
- **Command History**: SQLite database logs all executed commands
- **System Info**: Get OS, hostname, user details
- **Swagger UI**: Interactive API documentation at `/docs`

## Quick Start

### Local with Docker Compose

```bash
# Set API key
export JARVIS_API_KEY="your-secret-key"

# Start
docker compose up --pull always -d

# Test
curl -H "X-API-Key: your-secret-key" http://localhost:8000/health
```

### Docker Run

```bash
docker run -d \
  -p 8000:8000 \
  -e JARVIS_API_KEY="your-secret-key" \
  -v jarvis-data:/app/data \
  --name jarvis-agent \
  jarvis-agent:latest
```

## API Endpoints

All endpoints require `X-API-Key` header except `/health` and `/`.

### GET /health
Health check (no auth required)
```json
{"status": "healthy", "agent": "jarvis", "version": "2.0.0"}
```

### POST /execute
Execute a system command
```bash
curl -X POST http://localhost:8000/execute \
  -H "X-API-Key: your-secret-key" \
  -H "Content-Type: application/json" \
  -d '{"command": "dir"}'
```

### POST /nlp/intent
Convert natural language to command
```bash
curl -X POST http://localhost:8000/nlp/intent \
  -H "X-API-Key: your-secret-key" \
  -H "Content-Type: application/json" \
  -d '{"intent": "list_files", "description": "show me all files"}'
```

**Available intents:**
- `list_files` → dir/ls
- `show_directory` → pwd
- `current_user` → whoami
- `system_time` → date
- `network_status` → ipconfig
- `disk_space` → df -h
- `list_processes` → tasklist
- `system_info` → systeminfo

### GET /history?limit=10
Get command execution history
```bash
curl http://localhost:8000/history?limit=20 \
  -H "X-API-Key: your-secret-key"
```

### GET /config
Get agent configuration
```bash
curl http://localhost:8000/config \
  -H "X-API-Key: your-secret-key"
```

## Whitelisted Commands

System commands available for execution:
`dir`, `ls`, `echo`, `pwd`, `whoami`, `date`, `ping`, `ipconfig`, `ifconfig`, `tasklist`, `ps`, `df`, `du`, `cat`, `grep`, `find`, `tar`, `zip`, and more.

## Persistence

- **Database**: `/app/data/jarvis.db` (SQLite)
- **Volume**: Mount `jarvis-data:/app/data` to persist command history

## Security

⚠️ **Important**: Change the default API key in `.env` or set `JARVIS_API_KEY` environment variable in production.

- API key authentication on all sensitive endpoints
- Command whitelist (only approved commands execute)
- Command timeout: 30 seconds (configurable)
- No shell injection via input validation

## Deployment to Docker Hub

```bash
# Build and push
docker login
./push.sh your-username/jarvis:2.0.0

# Pull and run anywhere
docker pull your-username/jarvis:2.0.0
docker run -d -p 8000:8000 -e JARVIS_API_KEY="key" your-username/jarvis:2.0.0
```

## Environment Variables

- `JARVIS_API_KEY`: API key for authentication (default: "jarvis-default-key-change-in-production")
- `PYTHONUNBUFFERED`: Enable live logs (default: 1)
- `LOG_LEVEL`: Logging level (default: INFO)

## Docker Images

- Base: `python:3.11-slim` (multi-stage build)
- Final size: ~200MB
- Health check: 30s interval

## License

MIT
