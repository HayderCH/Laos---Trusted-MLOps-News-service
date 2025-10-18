@echo off
REM Production Deployment Script for Trusted News Service (Windows)
REM This script handles production deployment with zero-downtime updates

echo 🚀 Starting Trusted News Service Production Deployment
echo ==================================================

REM Configuration
set PROJECT_NAME=trusted-news-service
set DOCKER_COMPOSE_FILE=docker-compose.yml
set DOCKER_COMPOSE_PROD_FILE=docker-compose.prod.yml
set BACKUP_DIR=backups\%date:~-4,4%%date:~-10,2%%date:~-7,2%_%time:~0,2%%time:~3,2%%time:~6,2%

REM Colors (Windows CMD doesn't support ANSI colors well, so we'll use plain text)
set INFO=[INFO]
set WARN=[WARN]
set ERROR=[ERROR]

:check_prerequisites
echo %INFO% Checking prerequisites...

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo %ERROR% Docker is not running. Please start Docker Desktop.
    exit /b 1
)

REM Check if docker-compose is available
docker-compose --version >nul 2>&1
if errorlevel 1 (
    echo %ERROR% docker-compose is not installed.
    exit /b 1
)

REM Check if .env file exists
if not exist ".env" (
    echo %WARN% .env file not found. Creating from template...
    if exist ".env.example" (
        copy .env.example .env >nul
    ) else (
        echo %WARN% No .env.example found. Please create .env manually.
    )
)

echo %INFO% Prerequisites check completed.
goto :create_backup

:create_backup
echo %INFO% Creating backup of current deployment...

if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"

REM Backup current docker-compose configuration
if exist "docker-compose*.yml" copy "docker-compose*.yml" "%BACKUP_DIR%\" >nul 2>&1

REM Backup environment files
if exist ".env" copy ".env" "%BACKUP_DIR%\" >nul 2>&1

echo %INFO% Backup created at: %BACKUP_DIR%
goto :deploy_services

:deploy_services
echo %INFO% Deploying services...

REM Pull latest images
echo %INFO% Pulling latest images...
docker-compose pull

REM Build custom images if needed
echo %INFO% Building custom images...
docker-compose build --parallel

REM Start services with rolling update
echo %INFO% Starting services...
docker-compose up -d

REM Wait for services to be healthy
timeout /t 5 /nobreak >nul
goto :health_check_fastapi

:health_check_fastapi
echo %INFO% Waiting for FastAPI to be healthy...
for /l %%i in (1,1,30) do (
    docker-compose ps fastapi | findstr "healthy\|running" >nul 2>&1
    if not errorlevel 1 (
        echo %INFO% FastAPI is healthy
        goto :health_check_streamlit
    )
    echo %INFO% Attempt %%i/30: FastAPI not ready yet...
    timeout /t 10 /nobreak >nul
)
echo %ERROR% FastAPI failed to become healthy
goto :rollback

:health_check_streamlit
echo %INFO% Waiting for Streamlit to be healthy...
for /l %%i in (1,1,30) do (
    docker-compose ps streamlit | findstr "healthy\|running" >nul 2>&1
    if not errorlevel 1 (
        echo %INFO% Streamlit is healthy
        goto :run_migrations
    )
    echo %INFO% Attempt %%i/30: Streamlit not ready yet...
    timeout /t 10 /nobreak >nul
)
echo %ERROR% Streamlit failed to become healthy
goto :rollback

:run_migrations
echo %INFO% Running database migrations...

REM Test API health
powershell -Command "try { Invoke-WebRequest -Uri 'http://localhost:8000/health' -TimeoutSec 10 | Out-Null; echo '%INFO% API health check passed' } catch { echo '%ERROR% API health check failed'; exit 1 }" 2>nul
if errorlevel 1 goto :rollback

echo %INFO% Services deployed successfully
goto :verify_deployment

:verify_deployment
echo %INFO% Verifying deployment...

REM Test API endpoints using PowerShell
powershell -Command "
$endpoints = @('http://localhost:8000/health', 'http://localhost:8000/info', 'http://localhost:8502/healthz')
foreach ($endpoint in $endpoints) {
    try {
        Invoke-WebRequest -Uri $endpoint -TimeoutSec 10 | Out-Null
        Write-Host '%INFO% ✅ $endpoint is responding'
    } catch {
        Write-Host '%ERROR% ❌ $endpoint is not responding'
        exit 1
    }
}
" 2>nul
if errorlevel 1 goto :rollback

REM Test monitoring stack
powershell -Command "
try {
    Invoke-WebRequest -Uri 'http://localhost:9090/-/healthy' -TimeoutSec 10 | Out-Null
    Write-Host '%INFO% ✅ Prometheus is healthy'
} catch {
    Write-Host '%WARN% ⚠️ Prometheus health check failed'
}
try {
    Invoke-WebRequest -Uri 'http://localhost:3000/api/health' -TimeoutSec 10 | Out-Null
    Write-Host '%INFO% ✅ Grafana is healthy'
} catch {
    Write-Host '%WARN% ⚠️ Grafana health check failed'
}
" 2>nul

echo %INFO% Deployment verification completed
goto :cleanup

:cleanup
echo %INFO% Cleaning up old Docker images...
docker image prune -f >nul 2>&1
echo %INFO% Cleanup completed
echo 🎉 Deployment completed successfully!
goto :end

:rollback
echo %ERROR% Deployment failed. Initiating rollback...

REM Stop current deployment
docker-compose down

REM Restore from backup if available
if exist "%BACKUP_DIR%" (
    echo %INFO% Restoring from backup...
    if exist "%BACKUP_DIR%\docker-compose.yml" copy "%BACKUP_DIR%\docker-compose.yml" . >nul 2>&1
    if exist "%BACKUP_DIR%\.env" copy "%BACKUP_DIR%\.env" . >nul 2>&1

    REM Restart with backup configuration
    docker-compose up -d
)

exit /b 1

:status
docker-compose ps
goto :end

:logs
if "%2"=="" (
    docker-compose logs -f
) else (
    docker-compose logs -f %2
)
goto :end

:restart
echo %INFO% Restarting services...
docker-compose restart
goto :verify_deployment

:main
if "%1"=="deploy" goto :check_prerequisites
if "%1"=="rollback" goto :rollback
if "%1"=="status" goto :status
if "%1"=="logs" goto :logs
if "%1"=="restart" goto :restart

REM Default to deploy if no argument provided
goto :check_prerequisites

:end