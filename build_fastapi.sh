#!/bin/bash
echo "Building FastAPI Docker image with optimized settings..."

# Enable Docker BuildKit for better performance and caching
export DOCKER_BUILDKIT=1

# Build with memory limits and parallel processing
docker build \
    --file Dockerfile.fastapi \
    --tag trusted-news-service:fastapi \
    --memory 4g \
    --memory-swap 8g \
    --build-arg BUILDKIT_INLINE_CACHE=1 \
    .

echo "Build complete!"
echo "Run with: docker run -p 8000:8000 trusted-news-service:fastapi"