#!/bin/bash
# Google Cloud Run Deployment Script for Jarvis
# Prerequisites: gcloud CLI installed, authenticated, PROJECT_ID set

set -e

# Configuration
PROJECT_ID="${PROJECT_ID:-your-gcp-project}"
SERVICE_NAME="jarvis"
REGION="${REGION:-us-central1}"
IMAGE_TAG="${1:-2.2.0}"
MEMORY="512Mi"
CPU="1"

echo "🚀 Deploying Jarvis to Google Cloud Run"
echo "Project: $PROJECT_ID"
echo "Region: $REGION"
echo "Image tag: $IMAGE_TAG"

# 1. Set project
echo "📦 Setting GCP project..."
gcloud config set project $PROJECT_ID

# 2. Create artifact registry repository
REPO_NAME="jarvis-repo"
echo "🏗️  Creating Artifact Registry repository..."
gcloud artifacts repositories create $REPO_NAME \
  --repository-format=docker \
  --location=$REGION \
  2>/dev/null || echo "Repository already exists"

# 3. Configure Docker auth
echo "🔐 Configuring Docker authentication..."
gcloud auth configure-docker ${REGION}-docker.pkg.dev

# 4. Build and push image
IMAGE_URL="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO_NAME}/${SERVICE_NAME}:${IMAGE_TAG}"
echo "🔨 Building and pushing image..."
gcloud builds submit \
  --tag $IMAGE_URL \
  --region=$REGION

echo "✅ Image pushed: $IMAGE_URL"

# 5. Create service account
SERVICE_ACCOUNT="jarvis-sa"
echo "👤 Creating service account..."
gcloud iam service-accounts create $SERVICE_ACCOUNT \
  --display-name="Jarvis Cloud Run Service Account" \
  2>/dev/null || echo "Service account already exists"

# 6. Grant necessary permissions
echo "🔑 Granting permissions..."
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/logging.logWriter" \
  --quiet 2>/dev/null

# 7. Deploy to Cloud Run
echo "🚀 Deploying to Cloud Run..."
gcloud run deploy $SERVICE_NAME \
  --image=$IMAGE_URL \
  --region=$REGION \
  --platform=managed \
  --memory=$MEMORY \
  --cpu=$CPU \
  --allow-unauthenticated \
  --service-account="${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --set-env-vars="PYTHONUNBUFFERED=1,JARVIS_API_KEY=your-secure-key-here" \
  --timeout=3600 \
  --max-instances=10

echo "✅ Deployment complete!"

# 8. Get service URL
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME \
  --region=$REGION \
  --format='value(status.url)')

echo "🔗 Service URL: $SERVICE_URL"
echo "📚 API docs: ${SERVICE_URL}/docs"
echo "🏥 Health check: ${SERVICE_URL}/health"

# 9. Show logs
echo ""
echo "📊 View logs:"
echo "gcloud run logs read $SERVICE_NAME --region=$REGION --limit=50 --follow"

echo ""
echo "✅ Jarvis is running on Cloud Run!"
echo "💡 To require authentication, remove --allow-unauthenticated and set up Cloud IAM"
