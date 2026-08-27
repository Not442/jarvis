# How to Run Jarvis - Complete Guide

Choose your method below. **Easiest: Start with Local Docker (5 minutes).**

---

## 🟢 Method 1: Local Docker (Easiest - 5 minutes)

### Step 1: Navigate to Project
```bash
cd C:\Users\mphot\projects\jarvis
```

### Step 2: Start Jarvis
```bash
docker compose up -d
```

**What this does:**
- Builds the Docker image
- Starts the container on port 8000
- Creates `jarvis-data` volume for persistence

### Step 3: Verify It's Running
```bash
# Check container status
docker ps

# Check logs
docker logs jarvis-agent

# Test health
curl http://localhost:8000/health
```

✅ **If you see:** `{"status": "healthy", "agent": "jarvis", "version": "2.2.0"}`

### Step 4: Access Jarvis

**Option A: Browser (Easiest)**
- Go to: http://localhost:8000/docs
- Interactive Swagger UI appears
- Try requests from browser

**Option B: Command Line**

#### Register a User
```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "alice",
    "password": "password123",
    "role": "user"
  }'
```

**Response:**
```json
{
  "success": true,
  "message": "User created (ID: 1). OTP Secret: M4PWHOY24A7VIBQUZ6H2..."
}
```

#### Login
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "alice",
    "password": "password123"
  }'
```

**Response:**
```json
{
  "success": true,
  "token": "1",
  "username": "alice",
  "role": "user"
}
```

**Save this token!** You'll use it for all commands.

#### Check Permissions
```bash
curl http://localhost:8000/auth/permissions \
  -H "Authorization: Bearer 1"
```

**Response:**
```json
{
  "success": true,
  "permissions": {
    "role": "user",
    "allowed_levels": ["safe", "moderate"],
    "allowed_commands": ["list_files", "disk_space", "network_status", ...],
    "total": 15
  }
}
```

#### Execute a Command (Safe)
```bash
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer 1" \
  -H "Content-Type: application/json" \
  -d '{
    "intent": "list_files",
    "description": "show me the files"
  }'
```

**Response:**
```json
{
  "success": true,
  "intent": "list_files",
  "output": "app.py\tdata\nrequirements.txt\n",
  "command_id": 1
}
```

### Step 5: Stop Jarvis (when done)
```bash
docker compose down
```

### Step 6: View Data
```bash
# View command history
docker exec jarvis-agent sqlite3 /app/data/jarvis.db \
  "SELECT timestamp, command FROM command_history LIMIT 10;"

# View audit log
docker exec jarvis-agent sqlite3 /app/data/jarvis.db \
  "SELECT timestamp, action, command FROM audit_log LIMIT 20;"
```

---

## 🟡 Method 2: Run Docker Manually (if compose fails)

```bash
# 1. Build image
docker build -t jarvis-agent:2.2.0 .

# 2. Run container
docker run -d \
  -p 8000:8000 \
  -e JARVIS_API_KEY="test-key-123" \
  -v jarvis-data:/app/data \
  --name jarvis-agent \
  jarvis-agent:2.2.0

# 3. Check it's running
docker ps

# 4. Test
curl http://localhost:8000/health

# 5. Stop (when done)
docker stop jarvis-agent
docker rm jarvis-agent
```

---

## 🟠 Method 3: AWS ECS (Cloud - 20 minutes)

### Prerequisites
- AWS Account
- AWS CLI installed: `aws --version`
- Credentials configured: `aws configure`

### Deploy
```bash
cd C:\Users\mphot\projects\jarvis

# Run deployment script
bash scripts/deploy-aws-ecs.sh 2.2.0
```

**What happens automatically:**
1. Creates ECR repository
2. Builds Docker image
3. Pushes to ECR
4. Creates ECS cluster
5. Creates CloudWatch log group
6. Registers task definition
7. Creates ECS service with load balancer

### Get the URL
```bash
# Find load balancer DNS
aws elbv2 describe-load-balancers --names jarvis-alb \
  --query 'LoadBalancers[0].DNSName' -o text
```

**Result:** `http://jarvis-alb-123456.us-east-1.elb.amazonaws.com`

### Test It
```bash
# Replace with your URL
curl http://jarvis-alb-123456.us-east-1.elb.amazonaws.com/health
```

### View Logs
```bash
aws logs tail /ecs/jarvis --follow
```

### Stop It (Save Money)
```bash
aws ecs delete-service --cluster jarvis-cluster --service jarvis-service --force
aws ecs delete-cluster --cluster jarvis-cluster
aws ecr delete-repository --repository-name jarvis --force
```

---

## 🟣 Method 4: Azure Container Instances (Quick Cloud - 15 minutes)

### Prerequisites
- Azure Account
- Azure CLI installed: `az --version`
- Logged in: `az login`

### Deploy
```bash
cd C:\Users\mphot\projects\jarvis

export RESOURCE_GROUP="jarvis-rg"
export LOCATION="eastus"

bash scripts/deploy-azure-aci.sh 2.2.0
```

### Get the IP Address
```bash
az container show --resource-group jarvis-rg --name jarvis-agent \
  --query ipAddress.ip -o tsv
```

**Result:** `40.123.45.67` (example)

### Test It
```bash
curl http://40.123.45.67:8000/health
```

### View Logs
```bash
az container logs --resource-group jarvis-rg --name jarvis-agent --follow
```

### Stop It (Save Money)
```bash
az container delete --resource-group jarvis-rg --name jarvis-agent --yes
az group delete --resource-group jarvis-rg --yes
```

---

## 🔵 Method 5: Google Cloud Run (Serverless - 15 minutes)

### Prerequisites
- Google Cloud Account
- Google Cloud CLI: `gcloud --version`
- Logged in: `gcloud auth login`

### Deploy
```bash
cd C:\Users\mphot\projects\jarvis

export PROJECT_ID="your-gcp-project-id"
export REGION="us-central1"

bash scripts/deploy-gcp-cloudrun.sh 2.2.0
```

### Get the Service URL
```bash
gcloud run services describe jarvis --region=$REGION \
  --format='value(status.url)'
```

**Result:** `https://jarvis-xxx.run.app`

### Test It
```bash
curl https://jarvis-xxx.run.app/health
```

### View Logs
```bash
gcloud run logs read jarvis --limit=50 --follow
```

### Stop It (Free tier: stays running unless you delete)
```bash
gcloud run services delete jarvis --region=$REGION --quiet
```

---

## ⚫ Method 6: Kubernetes (Advanced - 20 minutes)

### Prerequisites
- Kubernetes cluster running
  - **Local:** `minikube start`
  - **AWS:** `eksctl create cluster --name jarvis-cluster`
  - **Azure:** `az aks create --resource-group jarvis-rg --name jarvis-aks`
  - **GCP:** `gcloud container clusters create jarvis-cluster`
- `kubectl` installed and configured

### Deploy
```bash
cd C:\Users\mphot\projects\jarvis

bash scripts/deploy-k8s.sh
```

### Get the Service IP
```bash
kubectl get service jarvis-service -n jarvis
```

### Test It
```bash
kubectl port-forward -n jarvis svc/jarvis-service 8000:80 &
curl http://localhost:8000/health
```

### View Logs
```bash
kubectl logs -f -n jarvis -l app=jarvis
```

### Stop It
```bash
kubectl delete namespace jarvis
```

---

## 📋 Quick Comparison

| Method | Time | Cost | Easiest | Production |
|--------|------|------|---------|-----------|
| **Local Docker** | 2 min | $0 | ✅✅✅ | ❌ |
| **AWS ECS** | 20 min | $15-30/mo | ✅ | ✅✅✅ |
| **Azure ACI** | 15 min | $30-50/mo | ✅✅ | ✅ |
| **Cloud Run** | 15 min | $18-50/mo | ✅✅ | ✅✅ |
| **Kubernetes** | 20 min | $30-100+/mo | ❌ | ✅✅✅ |

---

## 🧪 Testing After Starting

### Test 1: Health Check
```bash
curl http://localhost:8000/health
```

### Test 2: API Docs
```bash
# Open in browser
http://localhost:8000/docs

# Or try with curl
curl http://localhost:8000/ | python -m json.tool
```

### Test 3: Full Workflow
```bash
# 1. Register
curl -X POST http://localhost:8000/auth/register \
  -d '{"username": "test", "password": "test123", "role": "user"}'

# 2. Login (get token from response)
curl -X POST http://localhost:8000/auth/login \
  -d '{"username": "test", "password": "test123"}'

# 3. Execute command (replace 1 with your token)
curl -X POST http://localhost:8000/nlp/intent \
  -H "Authorization: Bearer 1" \
  -d '{"intent": "list_files", "description": "test"}'
```

### Test 4: View Command History
```bash
curl http://localhost:8000/history?limit=10 \
  -H "Authorization: Bearer 1"
```

---

## 🐛 Troubleshooting

### Problem: Port 8000 already in use

**Docker:**
```bash
# Use different port
docker run -p 9000:8000 ...

# Or kill the process using port 8000
# Windows: netstat -ano | findstr :8000
```

**Solution:** Stop other containers:
```bash
docker ps
docker stop <container-id>
```

### Problem: Container won't start

**Check logs:**
```bash
docker logs jarvis-agent
```

**Common causes:**
- Port already in use
- Volume permission issues
- Out of memory

**Solution:**
```bash
docker compose down -v
docker compose up -d
```

### Problem: Connection refused

**Check if running:**
```bash
curl http://localhost:8000/health
```

**If not running:**
```bash
docker compose up -d
docker logs jarvis-agent
```

### Problem: "Bearer token required"

**Add Authorization header:**
```bash
# This fails:
curl http://localhost:8000/auth/permissions

# This works:
curl http://localhost:8000/auth/permissions \
  -H "Authorization: Bearer 1"
```

### Problem: Permission denied

**User role doesn't allow that command:**
```bash
# Register as power_user instead of user
curl -X POST http://localhost:8000/auth/register \
  -d '{"username": "alice", "password": "pass", "role": "power_user"}'
```

---

## 📊 Common Commands Reference

```bash
# LOCAL DOCKER
docker compose up -d              # Start
docker compose down               # Stop
docker logs jarvis-agent          # Logs
docker ps                         # Status
curl http://localhost:8000/health # Test

# AWS ECS
bash scripts/deploy-aws-ecs.sh 2.2.0
aws logs tail /ecs/jarvis --follow
aws ecs list-services --cluster jarvis-cluster

# AZURE ACI
bash scripts/deploy-azure-aci.sh 2.2.0
az container logs --resource-group jarvis-rg --name jarvis-agent
az container show --resource-group jarvis-rg --name jarvis-agent

# GOOGLE CLOUD RUN
bash scripts/deploy-gcp-cloudrun.sh 2.2.0
gcloud run logs read jarvis --limit=50
gcloud run services describe jarvis --region=us-central1

# KUBERNETES
bash scripts/deploy-k8s.sh
kubectl logs -f -n jarvis -l app=jarvis
kubectl get pods -n jarvis
```

---

## ✅ You're Ready!

**Recommended:** Start with **Method 1 (Local Docker)** to test, then pick a cloud platform for production.

**Pick one method above and follow the steps!**

Questions? See [INDEX.md](INDEX.md) for documentation links.
