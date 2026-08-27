#!/bin/bash
# Azure Container Instances Deployment Script for Jarvis
# Prerequisites: Azure CLI installed, logged in, az container commands available

set -e

# Configuration
RESOURCE_GROUP="${RESOURCE_GROUP:-jarvis-rg}"
LOCATION="${LOCATION:-eastus}"
REGISTRY_NAME="${REGISTRY_NAME:-jarvisregistry}"
IMAGE_NAME="jarvis"
IMAGE_TAG="${1:-2.2.0}"
CONTAINER_NAME="jarvis-agent"
CONTAINER_PORT=8000
CPU="1.0"
MEMORY="1.5"

echo "🚀 Deploying Jarvis to Azure Container Instances"
echo "Resource Group: $RESOURCE_GROUP"
echo "Location: $LOCATION"
echo "Image tag: $IMAGE_TAG"

# 1. Create Resource Group
echo "📦 Creating resource group..."
az group create \
  --name $RESOURCE_GROUP \
  --location $LOCATION \
  2>/dev/null || echo "Resource group already exists"

# 2. Create Azure Container Registry
echo "🏗️  Creating container registry..."
az acr create \
  --resource-group $RESOURCE_GROUP \
  --name $REGISTRY_NAME \
  --sku Basic \
  2>/dev/null || echo "Registry already exists"

# 3. Login to ACR
echo "🔐 Logging in to ACR..."
az acr login --name $REGISTRY_NAME

# 4. Build and push image
echo "🔨 Building and pushing image to ACR..."
az acr build \
  --registry $REGISTRY_NAME \
  --image $IMAGE_NAME:$IMAGE_TAG \
  --image $IMAGE_NAME:latest \
  .

REGISTRY_URL="${REGISTRY_NAME}.azurecr.io"
echo "✅ Image pushed: $REGISTRY_URL/$IMAGE_NAME:$IMAGE_TAG"

# 5. Get ACR credentials
echo "🔑 Retrieving ACR credentials..."
REGISTRY_USERNAME=$(az acr credential show \
  --name $REGISTRY_NAME \
  --query "username" -o tsv)

REGISTRY_PASSWORD=$(az acr credential show \
  --name $REGISTRY_NAME \
  --query "passwords[0].value" -o tsv)

# 6. Create Key Vault for secrets (optional)
VAULT_NAME="jarvis-vault-$(date +%s)"
echo "🔐 Creating Key Vault..."
az keyvault create \
  --resource-group $RESOURCE_GROUP \
  --name $VAULT_NAME \
  --location $LOCATION \
  2>/dev/null || echo "Using existing vault"

# 7. Deploy Container Instance
echo "🚀 Deploying container instance..."
az container create \
  --resource-group $RESOURCE_GROUP \
  --name $CONTAINER_NAME \
  --image $REGISTRY_URL/$IMAGE_NAME:$IMAGE_TAG \
  --ports $CONTAINER_PORT \
  --registry-login-server $REGISTRY_URL \
  --registry-username $REGISTRY_USERNAME \
  --registry-password $REGISTRY_PASSWORD \
  --cpu $CPU \
  --memory $MEMORY \
  --environment-variables \
    PYTHONUNBUFFERED=1 \
    JARVIS_API_KEY='your-secure-key-here' \
  --restart-policy OnFailure \
  --location $LOCATION

echo "✅ Container deployed!"

# 8. Get container IP
echo "⏳ Waiting for container to start..."
sleep 10

CONTAINER_IP=$(az container show \
  --resource-group $RESOURCE_GROUP \
  --name $CONTAINER_NAME \
  --query ipAddress.ip -o tsv)

echo "✅ Jarvis is running!"
echo "🔗 Access at: http://$CONTAINER_IP:$CONTAINER_PORT"
echo "📚 API docs: http://$CONTAINER_IP:$CONTAINER_PORT/docs"

# 9. Show logs
echo ""
echo "📝 Container logs:"
az container logs \
  --resource-group $RESOURCE_GROUP \
  --name $CONTAINER_NAME \
  --tail 20

echo ""
echo "📊 View logs: az container logs --resource-group $RESOURCE_GROUP --name $CONTAINER_NAME --follow"
