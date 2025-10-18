@echo off
echo Building FastAPI Docker image with optimized settings...

REM Enable Docker BuildKit for better performance and caching
set DOCKER_BUILDKIT=1

@echo off
echo Building FastAPI Docker image with optimized settings...

REM Enable Docker BuildKit for better performance and caching
set DOCKER_BUILDKIT=1

REM Build with increased timeouts and memory limits
docker build ^
    --file Dockerfile.fastapi ^
    --tag trusted-news-service:fastapi ^
    --memory 4g ^
    --memory-swap 8g ^
    --build-arg BUILDKIT_INLINE_CACHE=1 ^
    --build-arg BUILDKIT_PROGRESS=plain ^
    .

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ✅ Build successful!
    echo Run with: docker run -p 8000:8000 trusted-news-service:fastapi
) else (
    echo.
    echo ❌ Build failed!
    echo Try increasing memory limits or check network connectivity
    exit /b 1
)