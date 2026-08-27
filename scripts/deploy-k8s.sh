#!/bin/bash
# Kubernetes Deployment Script for Jarvis
# Works on any K8s cluster: AWS EKS, Azure AKS, GCP GKE, minikube, etc.

set -e

NAMESPACE="${NAMESPACE:-jarvis}"
IMAGE="${IMAGE:-prosskay/jarvis:2.2.0}"
REPLICAS="${REPLICAS:-2}"

echo "🚀 Deploying Jarvis to Kubernetes"
echo "Namespace: $NAMESPACE"
echo "Image: $IMAGE"
echo "Replicas: $REPLICAS"

# 1. Create namespace
echo "📦 Creating namespace..."
kubectl create namespace $NAMESPACE --dry-run=client -o yaml | kubectl apply -f -

# 2. Create secret for API key
echo "🔐 Creating secret..."
kubectl create secret generic jarvis-secret \
  --from-literal=api-key="your-very-secure-key-min-32-chars" \
  --namespace=$NAMESPACE \
  --dry-run=client -o yaml | kubectl apply -f -

# 3. Apply deployment
echo "📋 Applying deployment..."
kubectl apply -f k8s/jarvis-deployment.yaml -n $NAMESPACE

# 4. Wait for rollout
echo "⏳ Waiting for deployment..."
kubectl rollout status deployment/jarvis -n $NAMESPACE --timeout=5m

# 5. Get service info
echo "✅ Deployment complete!"
echo ""
echo "🔗 Service Info:"
kubectl get service jarvis-service -n $NAMESPACE

SERVICE_IP=$(kubectl get service jarvis-service -n $NAMESPACE -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || echo "pending")

if [ "$SERVICE_IP" = "pending" ] || [ -z "$SERVICE_IP" ]; then
  echo "⏳ LoadBalancer IP pending (may take a few minutes)..."
  echo "Monitor with: kubectl get service jarvis-service -n $NAMESPACE --watch"
else
  echo "🌐 Access Jarvis at: http://$SERVICE_IP:80"
  echo "📚 API docs: http://$SERVICE_IP:80/docs"
fi

# 6. Show pod info
echo ""
echo "📊 Pods:"
kubectl get pods -n $NAMESPACE

echo ""
echo "📝 Logs:"
echo "kubectl logs -f -n $NAMESPACE -l app=jarvis"

echo ""
echo "🛠️  Useful commands:"
echo "  View deployment: kubectl get deployment -n $NAMESPACE"
echo "  View pods: kubectl get pods -n $NAMESPACE"
echo "  View logs: kubectl logs -f -n $NAMESPACE -l app=jarvis"
echo "  Port forward: kubectl port-forward -n $NAMESPACE svc/jarvis-service 8000:80"
echo "  Update image: kubectl set image deployment/jarvis jarvis=prosskay/jarvis:2.3.0 -n $NAMESPACE"
echo "  Scale: kubectl scale deployment jarvis --replicas=5 -n $NAMESPACE"
