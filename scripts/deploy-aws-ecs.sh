#!/bin/bash
# AWS ECS Deployment Script for Jarvis
# Prerequisites: AWS CLI installed, configured credentials, IAM permissions

set -e

# Configuration
AWS_REGION="${AWS_REGION:-us-east-1}"
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_REPO_NAME="jarvis"
ECR_REGISTRY="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
IMAGE_TAG="${1:-2.2.0}"
CLUSTER_NAME="jarvis-cluster"
SERVICE_NAME="jarvis-service"
TASK_FAMILY="jarvis-task"
CONTAINER_NAME="jarvis"
CONTAINER_PORT=8000

echo "🚀 Deploying Jarvis to AWS ECS"
echo "Region: $AWS_REGION"
echo "Account: $AWS_ACCOUNT_ID"
echo "Image tag: $IMAGE_TAG"

# 1. Create ECR Repository
echo "📦 Creating ECR repository..."
aws ecr create-repository \
  --repository-name $ECR_REPO_NAME \
  --region $AWS_REGION \
  2>/dev/null || echo "Repository already exists"

# 2. Build and push image to ECR
echo "🔨 Building Docker image..."
docker build -t $ECR_REPO_NAME:$IMAGE_TAG .

echo "📤 Pushing to ECR..."
aws ecr get-login-password --region $AWS_REGION | \
  docker login --username AWS --password-stdin $ECR_REGISTRY

docker tag $ECR_REPO_NAME:$IMAGE_TAG $ECR_REGISTRY/$ECR_REPO_NAME:$IMAGE_TAG
docker tag $ECR_REPO_NAME:$IMAGE_TAG $ECR_REGISTRY/$ECR_REPO_NAME:latest
docker push $ECR_REGISTRY/$ECR_REPO_NAME:$IMAGE_TAG
docker push $ECR_REGISTRY/$ECR_REPO_NAME:latest

echo "✅ Image pushed: $ECR_REGISTRY/$ECR_REPO_NAME:$IMAGE_TAG"

# 3. Create ECS Cluster (if doesn't exist)
echo "🏗️  Creating ECS cluster..."
aws ecs create-cluster \
  --cluster-name $CLUSTER_NAME \
  --region $AWS_REGION \
  2>/dev/null || echo "Cluster already exists"

# 4. Create CloudWatch Log Group
LOG_GROUP="/ecs/jarvis"
echo "📝 Creating CloudWatch log group..."
aws logs create-log-group \
  --log-group-name $LOG_GROUP \
  --region $AWS_REGION \
  2>/dev/null || echo "Log group already exists"

# 5. Register Task Definition
echo "📋 Registering ECS task definition..."
cat > task-definition.json <<EOF
{
  "family": "$TASK_FAMILY",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "256",
  "memory": "512",
  "containerDefinitions": [
    {
      "name": "$CONTAINER_NAME",
      "image": "$ECR_REGISTRY/$ECR_REPO_NAME:$IMAGE_TAG",
      "portMappings": [
        {
          "containerPort": $CONTAINER_PORT,
          "hostPort": $CONTAINER_PORT,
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
          "valueFrom": "arn:aws:secretsmanager:$AWS_REGION:$AWS_ACCOUNT_ID:secret:jarvis-api-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "$LOG_GROUP",
          "awslogs-region": "$AWS_REGION",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "healthCheck": {
        "command": [
          "CMD-SHELL",
          "curl -f http://localhost:$CONTAINER_PORT/health || exit 1"
        ],
        "interval": 30,
        "timeout": 5,
        "retries": 3,
        "startPeriod": 10
      }
    }
  ]
}
EOF

aws ecs register-task-definition \
  --cli-input-json file://task-definition.json \
  --region $AWS_REGION

# 6. Create ECS Service
echo "🚀 Creating ECS service..."
aws ecs create-service \
  --cluster $CLUSTER_NAME \
  --service-name $SERVICE_NAME \
  --task-definition $TASK_FAMILY \
  --desired-count 1 \
  --launch-type FARGATE \
  --region $AWS_REGION \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-12345678],securityGroups=[sg-12345678],assignPublicIp=ENABLED}" \
  2>/dev/null || echo "Service already exists (updating...)"

# 7. Update service with latest image
echo "🔄 Updating service..."
aws ecs update-service \
  --cluster $CLUSTER_NAME \
  --service $SERVICE_NAME \
  --task-definition $TASK_FAMILY \
  --region $AWS_REGION \
  --force-new-deployment

echo "✅ Deployment complete!"
echo "📊 View logs: aws logs tail $LOG_GROUP --follow"
echo "🔗 Get service URL: aws ecs describe-services --cluster $CLUSTER_NAME --services $SERVICE_NAME --region $AWS_REGION"
