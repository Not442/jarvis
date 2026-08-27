# Development Guide - Jarvis Agent

## Local Setup

### Prerequisites
- Python 3.11+
- Docker & Docker Compose
- Git

### Installation

1. **Clone the repository:**
```bash
git clone https://github.com/YOUR_USERNAME/jarvis.git
cd jarvis
```

2. **Create virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
pip install pytest pytest-asyncio httpx  # For testing
```

4. **Set environment variables:**
```bash
cp .env.example .env
# Edit .env and set a secure API key
```

5. **Run locally:**
```bash
python app.py
# API will be available at http://localhost:8000
# Swagger UI at http://localhost:8000/docs
```

### Using Docker Compose

```bash
docker compose up --build
```

Access at `http://localhost:8000`

## Adding New Intents

Edit the `INTENT_MAP` dictionary in `app.py`:

```python
INTENT_MAP = {
    "your_intent_name": "your-command-here",
    "another_intent": "another command"
}
```

Example:
```python
"list_running_services": "systemctl list-units --type=service --state=running",
"restart_docker": "systemctl restart docker",
```

Then test:
```bash
curl -X POST http://localhost:8000/nlp/intent \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{"intent": "your_intent_name", "description": "test"}'
```

## Adding New Commands to Whitelist

Edit `SAFE_COMMANDS` in `app.py`:

```python
SAFE_COMMANDS = {
    # ... existing commands
    "new_command",
    "another_command"
}
```

## Testing

### Run syntax check:
```bash
python -m py_compile app.py
```

### Run unit tests (when added):
```bash
pytest tests/ -v
```

### Manual API testing:
```bash
# Health check
curl http://localhost:8000/health

# Execute command
curl -X POST http://localhost:8000/execute \
  -H "X-API-Key: test-key" \
  -H "Content-Type: application/json" \
  -d '{"command": "echo hello"}'

# Use intent
curl -X POST http://localhost:8000/nlp/intent \
  -H "X-API-Key: test-key" \
  -H "Content-Type: application/json" \
  -d '{"intent": "list_files", "description": "show files"}'

# List all intents
curl http://localhost:8000/intents -H "X-API-Key: test-key"

# View history
curl http://localhost:8000/history?limit=10 -H "X-API-Key: test-key"
```

## Code Structure

```
jarvis/
├── app.py                 # Main FastAPI application
├── requirements.txt       # Python dependencies
├── Dockerfile            # Multi-stage Docker build
├── docker-compose.yml    # Compose orchestration
├── .env                  # Environment variables (git ignored)
├── .github/
│   └── workflows/
│       └── docker-build.yml  # GitHub Actions CI/CD
├── README.md             # User documentation
├── DEVELOPMENT.md        # This file
└── DEPLOYMENT.md         # Deployment guide
```

## Security Best Practices

1. **Never commit `.env` files** — use `.env.example` template
2. **Use strong API keys** in production (min 32 chars)
3. **Whitelist commands carefully** — only approved commands execute
4. **Review PRs before merging** — check for command/intent additions
5. **Rotate secrets regularly** — update Docker Hub tokens
6. **Use branch protection** — require reviews before main merges

## Git Workflow

1. **Create feature branch:**
```bash
git checkout -b feature/add-new-intents
```

2. **Make changes and test:**
```bash
# Edit files, test locally
docker compose up --build
```

3. **Commit and push:**
```bash
git add .
git commit -m "feat: add new intents for service management"
git push origin feature/add-new-intents
```

4. **Create Pull Request:**
- Go to GitHub
- PR will trigger CI checks (build, security scan, tests)
- Merge after approval

5. **Tag releases:**
```bash
git tag -a v2.1.0 -m "Release v2.1.0"
git push origin v2.1.0
# GitHub Actions will auto-build and push to Docker Hub
```

## Troubleshooting

### Build fails locally
```bash
# Clean and rebuild
docker compose down -v
docker compose up --build
```

### API not responding
```bash
# Check logs
docker logs jarvis-agent

# Check container health
docker ps
docker inspect jarvis-agent
```

### Database issues
```bash
# Remove database and restart
docker volume rm jarvis-data
docker compose up
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes and test
4. Commit with clear messages
5. Push and create a PR
6. Wait for CI checks to pass
7. Request review from maintainers

## Questions?

- Check `/docs` endpoint for API documentation
- Review existing intents in `INTENT_MAP`
- Check GitHub Issues for known issues
