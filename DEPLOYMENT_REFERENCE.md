# Complete Jarvis Deployment Reference

## Project Overview

**Jarvis v2.2.0** - Secure AI agent with:
- ✅ 42 NLP intents
- ✅ Role-based access control (4 roles)
- ✅ OTP 2FA for critical commands
- ✅ Audit logging
- ✅ GitHub Actions CI/CD
- ✅ Multi-cloud deployment

---

## Quick Start Deployment

### Option 1: Local Development (5 minutes)

```bash
cd C:\Users\mphot\projects\jarvis

# Build
docker build -t jarvis-agent:2.2.0 .

# Run
docker run -d \
  -p 8000:8000 \
  -e JARVIS_API_KEY="test-key-123" \
  -v jarvis-data:/app/data \
  --name jarvis-agent \
  jarvis-agent:2.2.0

# Test
curl http://localhost:8000/health

# Register user
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "password123", "role": "user"}'

# Login
curl -X POST http://localhost:8000/auth/login \
  -d '{"username": "alice", "password": "password123"}'

# Execute command
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer 1" \
  -d '{"intent": "list_files", "description": "show files"}'
```

### Option 2: AWS ECS (20 minutes)

```bash
cd C:\Users\mphot\projects\jarvis

# Prerequisites
aws configure  # Setup AWS credentials

# Deploy
bash scripts/deploy-aws-ecs.sh 2.2.0

# Or use CloudFormation
aws cloudformation create-stack \
  --stack-name jarvis \
  --template-body file://cloudformation/jarvis-ecs.yaml \
  --parameters ParameterKey=ImageTag,ParameterValue=2.2.0

# Monitor
aws logs tail /ecs/jarvis --follow
```

### Option 3: Azure Container Instances (15 minutes)

```bash
cd C:\Users\mphot\projects\jarvis

# Prerequisites
az login
az account set --subscription "sub-id"

# Deploy
export RESOURCE_GROUP="jarvis-rg"
export LOCATION="eastus"
bash scripts/deploy-azure-aci.sh 2.2.0

# Get IP
az container show --resource-group jarvis-rg --name jarvis-agent \
  --query ipAddress.ip -o tsv
```

### Option 4: Google Cloud Run (15 minutes)

```bash
cd C:\Users\mphot\projects\jarvis

# Prerequisites
gcloud auth login
gcloud config set project your-project-id

# Deploy
export PROJECT_ID="your-project"
export REGION="us-central1"
bash scripts/deploy-gcp-cloudrun.sh 2.2.0

# Get URL
gcloud run services describe jarvis --region=$REGION --format='value(status.url)'
```

### Option 5: Kubernetes (20 minutes)

```bash
cd C:\Users\mphot\projects\jarvis

# Prerequisites: kubectl configured, cluster running
# AWS EKS: eksctl create cluster --name jarvis-cluster
# Azure AKS: az aks create --resource-group jarvis-rg --name jarvis-aks
# GCP GKE: gcloud container clusters create jarvis-cluster

# Deploy
bash scripts/deploy-k8s.sh

# Monitor
kubectl logs -f -n jarvis -l app=jarvis
```

---

## Deployment Decision Matrix

| Platform | Cost/mo | Setup Time | Scalability | Best For |
|----------|---------|------------|-------------|----------|
| **Docker** | $0 | 2 min | Single machine | Development |
| **AWS ECS** | $15-30 | 20 min | Auto-scale | Production |
| **Azure ACI** | $30-50 | 15 min | Manual scale | Quick deploy |
| **GCP Cloud Run** | $18-50 | 15 min | Full auto-scale | Serverless |
| **Kubernetes** | $30-100 | 30 min | Full control | Enterprise |

---

## File Structure

```
jarvis/
├── app.py                           # Main app (14.5 KB)
├── auth.py                          # Auth module
├── requirements.txt                 # Python deps (pyotp, fastapi, uvicorn)
├── Dockerfile                       # Multi-stage build
├── docker-compose.yml               # Local dev
├── .github/workflows/
│   └── docker-build.yml             # GitHub Actions CI/CD
├── scripts/
│   ├── deploy-aws-ecs.sh            # AWS ECS deployment
│   ├── deploy-azure-aci.sh          # Azure ACI deployment
│   ├── deploy-gcp-cloudrun.sh       # Google Cloud Run deployment
│   └── deploy-k8s.sh                # Kubernetes deployment
├── cloudformation/
│   └── jarvis-ecs.yaml              # CloudFormation template
├── k8s/
│   └── jarvis-deployment.yaml       # K8s manifests
├── README.md                        # User guide
├── SECURITY.md                      # Auth & permissions
├── DEVELOPMENT.md                   # Dev setup
├── DEPLOYMENT.md                    # Deployment options
├── CLOUD_DEPLOYMENT.md              # Cloud provider guides
├── GITHUB_SETUP.md                  # CI/CD setup
├── SUMMARY.md                       # v2.2.0 overview
└── .env.example                     # Config template
```

---

## Documentation Map

| Document | Purpose | Audience |
|----------|---------|----------|
| **README.md** | API usage, features | End users |
| **SECURITY.md** | Auth, roles, OTP | System admins |
| **DEVELOPMENT.md** | Local setup, contributing | Developers |
| **DEPLOYMENT.md** | Legacy deployment (now in CLOUD_DEPLOYMENT.md) | DevOps |
| **CLOUD_DEPLOYMENT.md** | AWS, Azure, GCP, K8s guides | DevOps/Cloud engineers |
| **GITHUB_SETUP.md** | GitHub Actions CI/CD | DevOps |
| **SUMMARY.md** | Feature overview v2.2.0 | Everyone |

---

## Environment Variables

| Variable | Purpose | Default | Example |
|----------|---------|---------|---------|
| `JARVIS_API_KEY` | API key for legacy auth | (required) | `your-secret-key-32-chars` |
| `PYTHONUNBUFFERED` | Live logging | `1` | `1` |
| `LOG_LEVEL` | Logging level | `INFO` | `DEBUG` |

---

## Key Endpoints

| Endpoint | Method | Auth | Purpose |
|----------|--------|------|---------|
| `/health` | GET | - | Health check |
| `/auth/register` | POST | - | Create user |
| `/auth/login` | POST | - | Get bearer token |
| `/auth/otp/enable` | POST | Bearer | Enable 2FA |
| `/auth/permissions` | GET | Bearer | View permissions |
| `/nlp/intent` | POST | Bearer | Execute command |
| `/intents` | GET | Bearer | List all intents |
| `/history` | GET | Bearer | View command log |
| `/docs` | GET | - | Swagger UI |

---

## User Roles & Permissions

### Viewer (Read-only)
- Can execute: safe commands only
- Examples: list_files, system_time, current_user

### User (Standard)
- Can execute: safe + moderate commands
- Added: disk_space, network_status, list_processes

### Power User (Advanced)
- Can execute: safe + moderate + sensitive commands
- Added: environment_variables, list_connections

### Admin (Full Access)
- Can execute: ALL commands
- CRITICAL commands require OTP
- Examples: running_apps, process management

---

## Example Workflows

### Workflow 1: Setup & First Use

```bash
# 1. Deploy (choose one method above)
docker compose up -d

# 2. Register user
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "pass123", "role": "user"}'

# 3. Login
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "pass123"}' | jq -r '.token')

# 4. Check permissions
curl http://localhost:8000/auth/permissions \
  -H "Authorization: Bearer $TOKEN" | jq

# 5. Execute safe command
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"intent": "list_files", "description": "show files"}'
```

### Workflow 2: Admin with OTP

```bash
# 1. Create admin user
curl -X POST http://localhost:8000/auth/register \
  -d '{"username": "admin", "password": "admin123", "role": "admin"}'

# 2. Login (get token, e.g., "2")
curl -X POST http://localhost:8000/auth/login \
  -d '{"username": "admin", "password": "admin123"}'

# 3. Enable OTP
curl -X POST http://localhost:8000/auth/otp/enable \
  -H "Authorization: Bearer 2"

# 4. Scan QR in Google Authenticator

# 5. Execute critical command with OTP
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer 2" \
  -d '{"intent": "running_apps", "description": "list", "otp_code": "123456"}'
```

### Workflow 3: Permission Denied

```bash
# User (token "1") tries sensitive command
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer 1" \
  -d '{"intent": "environment_variables", "description": "show env"}'

# Response: 403 - "Role 'user' cannot execute 'sensitive' command"
```

---

## Monitoring & Health

### Health Check

```bash
curl http://localhost:8000/health
# Response: {"status": "healthy", "version": "2.2.0"}
```

### View Command History

```bash
curl http://localhost:8000/history?limit=20 \
  -H "Authorization: Bearer 1"
```

### Check Database

```bash
# Docker
docker exec jarvis-agent sqlite3 /app/data/jarvis.db \
  "SELECT timestamp, action, command FROM audit_log LIMIT 20;"

# Kubernetes
kubectl exec -it -n jarvis <pod-name> -- \
  sqlite3 /app/data/jarvis.db "SELECT * FROM audit_log;"
```

---

## Troubleshooting Checklist

- [ ] Container/pod running? `docker ps` or `kubectl get pods`
- [ ] Port accessible? `curl http://localhost:8000/health`
- [ ] Logs show errors? `docker logs` or `kubectl logs`
- [ ] Database accessible? Check `/app/data/jarvis.db` mount
- [ ] API key set correctly? Check env variables
- [ ] User registered? Try `/auth/register`
- [ ] Token valid? Verify with `/auth/permissions`

---

## Version History

| Version | Date | Features |
|---------|------|----------|
| 2.0.0 | 2024 | Initial: 8 intents, API auth |
| 2.1.0 | 2024 | Expanded: 42 intents, fuzzy matching |
| 2.2.0 | 2024 | Secure: RBAC, OTP 2FA, audit logging |
| 2.3.0+ | TBD | Cloud-native features, metrics, webhooks |

---

## Support Resources

- **Documentation:** See files above
- **GitHub:** Push to repo, enable Issues/Discussions
- **Docker Hub:** `prosskay/jarvis:2.2.0`
- **Logs:** Platform-specific (CloudWatch, Monitor, Cloud Logging, etc.)
- **Community:** Docker community forums

---

## Next Steps

1. ✅ Choose deployment platform
2. ✅ Run deployment script
3. ✅ Register first user
4. ✅ Test with safe command
5. ✅ Enable monitoring/logging
6. ✅ Set up auto-scaling
7. ✅ Configure SSL/TLS
8. ✅ Plan disaster recovery
9. ✅ Share with team
10. ✅ Monitor & iterate

---

**Ready to deploy Jarvis? Pick your platform and run the deployment script!** 🚀
