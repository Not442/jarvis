# Deployment Guide - Jarvis Agent

## Docker Hub

### Manual Push
```bash
docker login
docker build -t prosskay/jarvis:2.1.0 .
docker push prosskay/jarvis:2.1.0
```

### Automatic (GitHub Actions)
1. Set secrets in GitHub:
   - `DOCKER_USERNAME` — your Docker Hub username
   - `DOCKER_TOKEN` — your Docker Hub access token

2. Push to main/develop or create a tag:
```bash
git push origin main
# OR
git tag v2.1.0
git push origin v2.1.0
```

3. GitHub Actions will automatically:
   - Build the image
   - Run security scans
   - Push to Docker Hub
   - Tag as `latest` (if main branch)

## Local Docker Compose

### Production Setup
```bash
export JARVIS_API_KEY="your-very-secure-key-min-32-chars"
docker compose up -d
```

Verify:
```bash
curl http://localhost:8000/health \
  -H "X-API-Key: your-very-secure-key-min-32-chars"
```

### Persistence
- Command history stored in `jarvis-data` volume
- Persists across container restarts
- Backup: `docker run --rm -v jarvis-data:/data -v $(pwd):/backup alpine tar czf /backup/jarvis-backup.tar.gz /data`

## Cloud Deployment

### AWS ECS

1. **Create ECR repository:**
```bash
aws ecr create-repository --repository-name jarvis
```

2. **Push image:**
```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com
docker tag prosskay/jarvis:latest YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/jarvis:latest
docker push YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/jarvis:latest
```

3. **Create ECS task definition** (jarvis-task.json):
```json
{
  "family": "jarvis",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "256",
  "memory": "512",
  "containerDefinitions": [
    {
      "name": "jarvis",
      "image": "YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/jarvis:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "hostPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "PYTHONUNBUFFERED",
          "value": "1"
        }
      ],
      "secrets": [
        {
          "name": "JARVIS_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:YOUR_ACCOUNT_ID:secret:jarvis-api-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/jarvis",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

4. **Register task:**
```bash
aws ecs register-task-definition --cli-input-json file://jarvis-task.json
```

5. **Create ECS service:**
```bash
aws ecs create-service \
  --cluster default \
  --service-name jarvis-service \
  --task-definition jarvis \
  --desired-count 1 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=ENABLED}"
```

### Azure Container Instances

1. **Create resource group:**
```bash
az group create --name jarvis-rg --location eastus
```

2. **Create container:**
```bash
az container create \
  --resource-group jarvis-rg \
  --name jarvis-container \
  --image prosskay/jarvis:latest \
  --ports 8000 \
  --environment-variables JARVIS_API_KEY=your-secure-key \
  --cpu 1 \
  --memory 0.5
```

3. **Get IP address:**
```bash
az container show --resource-group jarvis-rg --name jarvis-container --query ipAddress.ip
```

### Google Cloud Run

```bash
# Build and push to Google Container Registry
gcloud builds submit --tag gcr.io/PROJECT_ID/jarvis

# Deploy
gcloud run deploy jarvis \
  --image gcr.io/PROJECT_ID/jarvis \
  --platform managed \
  --memory 512Mi \
  --set-env-vars JARVIS_API_KEY=your-secure-key \
  --allow-unauthenticated
```

## Kubernetes Deployment

### Create namespace:
```bash
kubectl create namespace jarvis
```

### Create deployment (jarvis-deployment.yaml):
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: jarvis
  namespace: jarvis
spec:
  replicas: 2
  selector:
    matchLabels:
      app: jarvis
  template:
    metadata:
      labels:
        app: jarvis
    spec:
      containers:
      - name: jarvis
        image: prosskay/jarvis:latest
        ports:
        - containerPort: 8000
        env:
        - name: PYTHONUNBUFFERED
          value: "1"
        - name: JARVIS_API_KEY
          valueFrom:
            secretKeyRef:
              name: jarvis-secret
              key: api-key
        resources:
          requests:
            memory: "256Mi"
            cpu: "100m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 10
        volumeMounts:
        - name: data
          mountPath: /app/data
      volumes:
      - name: data
        emptyDir: {}
---
apiVersion: v1
kind: Service
metadata:
  name: jarvis-service
  namespace: jarvis
spec:
  selector:
    app: jarvis
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
---
apiVersion: v1
kind: Secret
metadata:
  name: jarvis-secret
  namespace: jarvis
type: Opaque
stringData:
  api-key: "your-very-secure-key-min-32-chars"
```

### Deploy:
```bash
kubectl apply -f jarvis-deployment.yaml

# Check status
kubectl get pods -n jarvis
kubectl logs -n jarvis -f deployment/jarvis

# Get service IP
kubectl get svc -n jarvis
```

## Monitoring & Logging

### Docker logs:
```bash
docker logs -f jarvis-agent
```

### View command history:
```bash
curl http://localhost:8000/history?limit=50 \
  -H "X-API-Key: your-key"
```

### Export database:
```bash
docker cp jarvis-agent:/app/data/jarvis.db ./jarvis-backup.db
```

## Scaling & Load Balancing

For production:
1. Use Docker Swarm or Kubernetes
2. Place behind reverse proxy (Nginx, Traefik)
3. Use load balancer (AWS ALB, Azure LB)
4. Enable horizontal pod autoscaling (Kubernetes)

## SSL/TLS

Use reverse proxy (Nginx):
```nginx
server {
    listen 443 ssl;
    server_name jarvis.example.com;
    
    ssl_certificate /etc/letsencrypt/live/jarvis.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/jarvis.example.com/privkey.pem;
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## Backup & Recovery

### Backup SQLite database:
```bash
docker exec jarvis-agent cp /app/data/jarvis.db /app/data/jarvis-backup-$(date +%Y%m%d).db
docker cp jarvis-agent:/app/data/jarvis-backup-*.db ./backups/
```

### Restore:
```bash
docker cp ./jarvis-backup.db jarvis-agent:/app/data/jarvis.db
docker restart jarvis-agent
```

## Troubleshooting

### Container keeps restarting
```bash
docker logs jarvis-agent
docker inspect jarvis-agent --format='{{.State}}'
```

### Out of memory
```bash
docker stats jarvis-agent
# Increase memory in docker-compose.yml or cloud provider settings
```

### API key errors
Verify `JARVIS_API_KEY` environment variable is set and matches request headers.

## Production Checklist

- [ ] API key is strong (min 32 chars, random)
- [ ] `.env` file not committed to git
- [ ] SSL/TLS certificate configured
- [ ] Database backups scheduled
- [ ] Logs aggregated (CloudWatch, ELK stack)
- [ ] Monitoring alerts set up
- [ ] Rate limiting configured (if public)
- [ ] Security scan passed
- [ ] Documentation updated
- [ ] Disaster recovery plan documented
