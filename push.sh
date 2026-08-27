#!/bin/bash
set -e

IMAGE_TAG="$1"
if [ -z "$IMAGE_TAG" ]; then
    echo "Usage: ./push.sh <docker-username>/<image-name>:<version>"
    echo "Example: ./push.sh myusername/jarvis:2.0.0"
    exit 1
fi

echo "Building image: $IMAGE_TAG"
docker build -t "$IMAGE_TAG" .

echo "Pushing to Docker Hub: $IMAGE_TAG"
docker push "$IMAGE_TAG"

echo "Successfully pushed $IMAGE_TAG to Docker Hub"
docker inspect "$IMAGE_TAG" --format='Image: {{.RepoTags}} | Size: {{.Size}} bytes'
