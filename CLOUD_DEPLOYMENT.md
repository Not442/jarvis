# Cloud Deployment Guide - Jarvis v2.2.0

Deploy Jarvis to AWS ECS, Azure ACI, Google Cloud Run, or Kubernetes.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [AWS ECS Deployment](#aws-ecs-deployment)
3. [Azure Container Instances](#azure-container-instances)
4. [Google Cloud Run](#google-cloud-run)
5. [Kubernetes Deployment](#kubernetes-deployment)
6. [Monitoring & Logging](#monitoring--logging)
7. [Cost Estimation](#cost-estimation)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Common
- Docker installed locally
- Git repo pushed to GitHub
- Docker image built: `prosskay/jarvis:2.2.0` on Docker Hub

### For Each Platform

**AWS ECS:**
- AWS CLI installed (`aws --version`)
- AWS Account with IAM permissions
- ECR, ECS, CloudWatch access

**Azure ACI:**
- Azure CLI installed (`az --version`)
- Azure Account with subscription
- Container Registry permissions

**Google Cloud Run:**
- Google Cloud CLI (`gcloud --version`)
- GCP Project with billing enabled
- Artifact Registry permissions

**Kubernetes:**
- `kubectl` installed
- Kubernetes cluster (EKS, AKS, GKE, minikube, etc.)
- Cluster admin access

---

## AWS ECS Deployment

### 1. Setup AWS Credentials

```bash
# Configure AWS CLI
aws configure
# Enter: AWS Access Key, Secret Key, Region (us-east-1), Output (json)

# Verify
aws sts get-caller-identity
```

### 2. Run Deployment Script

```bash
cd C:\Users\mphot\projects\jarvis
bash scripts/deploy-aws-ecs.sh 2.2.0
```

This script:
- Creates ECR repository
- Builds and pushes image to ECR
- Creates ECS cluster
- Creates CloudWatch log group
- Registers task definition
- Creates ECS service
- Sets up auto-scaling

### 3. Manual Setup (Alternative)

If script fails, do manually:

```bash
# 1. Get AWS account ID
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export AWS_REGION=us-east-1
export ECR_REGISTRY="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

# 2. Create ECR repo
aws ecr create-repository --repository-name jarvis --region $AWS_REGION

# 3. Login to ECR
aws ecr get-login-password --region $AWS_REGION | \
  docker login --username AWS --password-stdin $ECR_REGISTRY

# 4. Push image
docker tag prosskay/jarvis:2.2.0 $ECR_REGISTRY/jarvis:2.2.0
docker push $ECR_REGISTRY/jarvis:2.2.0

# 5. Create ECS cluster
aws ecs create-cluster --cluster-name jarvis-cluster --region $AWS_REGION

# 6. Create task definition (see template below)
aws ecs register-task-definition --cli-input-json file://task-def.json --region $AWS_REGION

# 7. Create service
aws ecs create-service \
  --cluster jarvis-cluster \
  --service-name jarvis-service \
  --task-definition jarvis-task \
  --desired-count 1 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=ENABLED}" \
  --region $AWS_REGION
```

### 4. Verify Deployment

```bash
# Check cluster
aws ecs list-clusters

# Check services
aws ecs list-services --cluster jarvis-cluster

# Check tasks
aws ecs list-tasks --cluster jarvis-cluster

# View logs
aws logs tail /ecs/jarvis --follow
```

### 5. Get Load Balancer URL

```bash
# Create ALB (if not auto-created)
aws ec2 create-load-balancer \
  --name jarvis-alb \
  --subnets subnet-xxx subnet-yyy

# Attach to ECS service
aws ecs update-service \
  --cluster jarvis-cluster \
  --service jarvis-service \
  --load-balancers targetGroupArn=arn:aws:elasticloadbalancing:...

# Get URL
aws elbv2 describe-load-balancers --names jarvis-alb
```

---

## Azure Container Instances

### 1. Setup Azure CLI

```bash
# Install Azure CLI (if needed)
# Windows: choco install azure-cli
# Mac: brew install azure-cli
# Linux: curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash

# Login
az login

# List subscriptions
az account list

# Set default subscription
az account set --subscription "subscription-id"
```

### 2. Run Deployment Script

```bash
cd C:\Users\mphot\projects\jarvis
export RESOURCE_GROUP="jarvis-rg"
export LOCATION="eastus"
bash scripts/deploy-azure-aci.sh 2.2.0
```

### 3. Manual Deployment (Alternative)

```bash
# 1. Create resource group
az group create --name jarvis-rg --location eastus

# 2. Create container registry
az acr create --resource-group jarvis-rg --name jarvisregistry --sku Basic

# 3. Build and push
az acr build --registry jarvisregistry --image jarvis:2.2.0 .

# 4. Deploy container instance
az container create \
  --resource-group jarvis-rg \
  --name jarvis-agent \
  --image jarvisregistry.azurecr.io/jarvis:2.2.0 \
  --ports 8000 \
  --registry-login-server jarvisregistry.azurecr.io \
  --registry-username <username> \
  --registry-password <password> \
  --cpu 1 \
  --memory 1.5 \
  --environment-variables JARVIS_API_KEY="your-key" PYTHONUNBUFFERED=1

# 5. Get IP address
az container show --resource-group jarvis-rg --name jarvis-agent \
  --query ipAddress.ip -o tsv
```

### 4. Verify Deployment

```bash
# Check container
az container show --resource-group jarvis-rg --name jarvis-agent

# View logs
az container logs --resource-group jarvis-rg --name jarvis-agent --follow

# Get IP
az container show --resource-group jarvis-rg --name jarvis-agent \
  --query ipAddress.fqdn -o tsv
```

---

## Google Cloud Run

### 1. Setup Google Cloud CLI

```bash
# Install gcloud (if needed)
# https://cloud.google.com/sdk/docs/install

# Login
gcloud auth login

# Set project
gcloud config set project your-project-id

# Enable APIs
gcloud services enable run.googleapis.com
gcloud services enable cloudbuild.googleapis.com
gcloud services enable artifactregistry.googleapis.com
```

### 2. Run Deployment Script

```bash
cd C:\Users\mphot\projects\jarvis
export PROJECT_ID="your-gcp-project"
export REGION="us-central1"
bash scripts/deploy-gcp-cloudrun.sh 2.2.0
```

### 3. Manual Deployment (Alternative)

```bash
# 1. Create Artifact Registry repository
gcloud artifacts repositories create jarvis-repo \
  --repository-format=docker \
  --location=us-central1

# 2. Configure Docker auth
gcloud auth configure-docker us-central1-docker.pkg.dev

# 3. Build and push
gcloud builds submit \
  --tag us-central1-docker.pkg.dev/PROJECT_ID/jarvis-repo/jarvis:2.2.0

# 4. Deploy to Cloud Run
gcloud run deploy jarvis \
  --image=us-central1-docker.pkg.dev/PROJECT_ID/jarvis-repo/jarvis:2.2.0 \
  --region=us-central1 \
  --platform=managed \
  --memory=512Mi \
  --cpu=1 \
  --allow-unauthenticated \
  --set-env-vars="PYTHONUNBUFFERED=1,JARVIS_API_KEY=your-key"

# 5. Get service URL
gcloud run services describe jarvis --region=us-central1 \
  --format='value(status.url)'
```

### 4. Verify Deployment

```bash
# Check service
gcloud run services describe jarvis --region=us-central1

# View logs
gcloud run logs read jarvis --limit=50 --follow

# Test endpoint
SERVICE_URL=$(gcloud run services describe jarvis --region=us-central1 --format='value(status.url)')
curl ${SERVICE_URL}/health
```

---

## Kubernetes Deployment

### 1. Setup Kubernetes Cluster

Choose one:

**AWS EKS:**
```bash
eksctl create cluster \
  --name jarvis-cluster \
  --region us-east-1 \
  --nodegroup-name jarvis-nodes \
  --node-type t3.small \
  --nodes 2
```

**Azure AKS:**
```bash
az aks create \
  --resource-group jarvis-rg \
  --name jarvis-aks \
  --node-count 2 \
  --vm-set-type VirtualMachineScaleSets
```

**Google GKE:**
```bash
gcloud container clusters create jarvis-cluster \
  --num-nodes=2 \
  --zone=us-central1-a
```

**Local minikube:**
```bash
minikube start --cpus=4 --memory=4096
```

### 2. Run Deployment Script

```bash
cd C:\Users\mphot\projects\jarvis
bash scripts/deploy-k8s.sh
```

### 3. Manual Deployment (Alternative)

```bash
# 1. Create namespace
kubectl create namespace jarvis

# 2. Create secret
kubectl create secret generic jarvis-secret \
  --from-literal=api-key="your-secure-key" \
  -n jarvis

# 3. Apply deployment
kubectl apply -f k8s/jarvis-deployment.yaml -n jarvis

# 4. Wait for rollout
kubectl rollout status deployment/jarvis -n jarvis

# 5. Get service IP
kubectl get service jarvis-service -n jarvis
```

### 4. Verify Deployment

```bash
# Check pods
kubectl get pods -n jarvis

# Check service
kubectl get service -n jarvis

# View logs
kubectl logs -f -n jarvis -l app=jarvis

# Port forward (for local testing)
kubectl port-forward -n jarvis svc/jarvis-service 8000:80
```

### 5. Scale & Update

```bash
# Scale replicas
kubectl scale deployment jarvis --replicas=5 -n jarvis

# Update image
kubectl set image deployment/jarvis jarvis=prosskay/jarvis:2.3.0 -n jarvis

# Check rollout
kubectl rollout status deployment/jarvis -n jarvis

# Rollback if needed
kubectl rollout undo deployment/jarvis -n jarvis
```

---

## Monitoring & Logging

### AWS CloudWatch

```bash
# View logs
aws logs tail /ecs/jarvis --follow

# Create alarm
aws cloudwatch put-metric-alarm \
  --alarm-name jarvis-high-cpu \
  --alarm-actions arn:aws:sns:us-east-1:xxx:alarms \
  --metric-name CPUUtilization \
  --namespace AWS/ECS \
  --statistic Average \
  --period 300 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold
```

### Azure Monitor

```bash
# View logs
az container logs --resource-group jarvis-rg --name jarvis-agent --follow

# Create alert
az monitor metrics alert create \
  --name jarvis-cpu-alert \
  --resource-group jarvis-rg \
  --scopes /subscriptions/.../resourceGroups/jarvis-rg/providers/Microsoft.ContainerInstance/containerGroups/jarvis-agent \
  --condition "avg Percentage CPU > 80"
```

### Google Cloud Logging

```bash
# View logs
gcloud run logs read jarvis --limit=100 --follow

# Create log sink
gcloud logging sinks create jarvis-logs \
  bigquery.googleapis.com/projects/PROJECT_ID/datasets/jarvis_logs \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="jarvis"'
```

### Kubernetes Logs

```bash
# Pod logs
kubectl logs -f -n jarvis <pod-name>

# All pod logs
kubectl logs -f -n jarvis -l app=jarvis

# Describe pod (for errors)
kubectl describe pod -n jarvis <pod-name>

# Events
kubectl get events -n jarvis
```

---

## Cost Estimation

### AWS ECS (Fargate)

- **Compute:** $0.04664 per vCPU-hour + $0.00512 per GB-hour
- **Example (256 CPU, 512 MB):** ~$14/month + data transfer
- **Data:** $0.02 per GB outbound (first 1 GB free)

### Azure Container Instances

- **Compute:** $0.0000463 per second per vCPU + $0.0000116 per second per GB
- **Example (1 CPU, 1.5 GB, 24/7):** ~$30/month

### Google Cloud Run

- **Compute:** $0.00002400 per vCPU-second + $0.0000050 per GB-second
- **Requests:** $0.40 per million requests (first 2M free)
- **Example (1 CPU, 512MB, 24/7):** ~$18/month + request costs

### Kubernetes (EKS/AKS/GKE)

- **Nodes:** Size depends (t3.small ~$15/month)
- **Cluster:** Free on AWS, ~$0.10/hour on Azure/GCP
- **Example (2 t3.small nodes):** ~$30-50/month

---

## Troubleshooting

### Container won't start

**AWS ECS:**
```bash
# Check task logs
aws ecs describe-tasks --cluster jarvis-cluster --tasks <task-arn>
aws logs tail /ecs/jarvis --follow
```

**Azure ACI:**
```bash
az container logs --resource-group jarvis-rg --name jarvis-agent
az container show --resource-group jarvis-rg --name jarvis-agent
```

**Cloud Run:**
```bash
gcloud run logs read jarvis --limit=50
```

**Kubernetes:**
```bash
kubectl describe pod -n jarvis <pod-name>
kubectl logs -n jarvis <pod-name>
```

### High CPU/Memory

- Increase resource limits in task definition/deployment
- Add caching layer (Redis)
- Implement rate limiting
- Optimize database queries

### Connection timeout

- Check security groups/firewall rules
- Verify load balancer configuration
- Test health check endpoint
- Check service discovery

### Database errors

- Verify volume mounts
- Check database permissions
- Monitor disk space
- Backup/restore SQLite

---

## Cleanup & Deletion

### AWS ECS
```bash
aws ecs delete-service --cluster jarvis-cluster --service jarvis-service --force
aws ecs delete-cluster --cluster jarvis-cluster
aws ecr delete-repository --repository-name jarvis --force
```

### Azure ACI
```bash
az container delete --resource-group jarvis-rg --name jarvis-agent
az group delete --resource-group jarvis-rg
```

### Cloud Run
```bash
gcloud run services delete jarvis --region=us-central1
```

### Kubernetes
```bash
kubectl delete namespace jarvis
```

---

## Next Steps

1. **Choose your platform** and complete deployment
2. **Set up monitoring** for health & performance
3. **Configure auto-scaling** for production traffic
4. **Enable SSL/TLS** with certificates
5. **Set up CI/CD** to auto-deploy on code push
6. **Implement backup** procedures
7. **Plan disaster recovery** strategy
