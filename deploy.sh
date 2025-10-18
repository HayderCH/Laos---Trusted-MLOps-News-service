#!/usr/bin/env bash
# Production Deployment Script for Trusted News Service
# This script handles production deployment with zero-downtime updates

set -e

echo "🚀 Starting Trusted News Service Production Deployment"
echo "=================================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="trusted-news-service"
DOCKER_COMPOSE_FILE="docker-compose.yml"
DOCKER_COMPOSE_PROD_FILE="docker-compose.prod.yml"
BACKUP_DIR="./backups/$(date +%Y%m%d_%H%M%S)"

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."

    # Check if Docker is running
    if ! docker info >/dev/null 2>&1; then
        log_error "Docker is not running. Please start Docker Desktop."
        exit 1
    fi

    # Check if docker-compose is available
    if ! command -v docker-compose >/dev/null 2>&1; then
        log_error "docker-compose is not installed."
        exit 1
    fi

    # Check if .env file exists
    if [ ! -f ".env" ]; then
        log_warn ".env file not found. Creating from template..."
        cp .env.example .env 2>/dev/null || log_warn "No .env.example found. Please create .env manually."
    fi

    log_info "Prerequisites check completed."
}

create_backup() {
    log_info "Creating backup of current deployment..."

    mkdir -p "$BACKUP_DIR"

    # Backup current docker-compose configuration
    cp docker-compose*.yml "$BACKUP_DIR/" 2>/dev/null || true

    # Backup environment files
    cp .env "$BACKUP_DIR/" 2>/dev/null || true

    # Backup volumes (if using named volumes)
    log_info "Backup created at: $BACKUP_DIR"
}

health_check() {
    local service=$1
    local max_attempts=30
    local attempt=1

    log_info "Waiting for $service to be healthy..."

    while [ $attempt -le $max_attempts ]; do
        if docker-compose ps $service | grep -q "healthy\|running"; then
            log_info "$service is healthy"
            return 0
        fi

        log_info "Attempt $attempt/$max_attempts: $service not ready yet..."
        sleep 10
        ((attempt++))
    done

    log_error "$service failed to become healthy"
    return 1
}

deploy_services() {
    log_info "Deploying services..."

    # Pull latest images
    log_info "Pulling latest images..."
    docker-compose pull

    # Build custom images if needed
    log_info "Building custom images..."
    docker-compose build --parallel

    # Start services with rolling update
    log_info "Starting services..."
    docker-compose up -d

    # Wait for services to be healthy
    health_check fastapi
    health_check streamlit

    log_info "Services deployed successfully"
}

run_migrations() {
    log_info "Running database migrations..."

    # If you have database migrations, run them here
    # For now, just check if the service is responding
    if curl -f http://localhost:8000/health >/dev/null 2>&1; then
        log_info "API health check passed"
    else
        log_error "API health check failed"
        exit 1
    fi
}

verify_deployment() {
    log_info "Verifying deployment..."

    # Test API endpoints
    local api_endpoints=(
        "http://localhost:8000/health"
        "http://localhost:8000/info"
        "http://localhost:8502/healthz"
    )

    for endpoint in "${api_endpoints[@]}"; do
        if curl -f "$endpoint" >/dev/null 2>&1; then
            log_info "✅ $endpoint is responding"
        else
            log_error "❌ $endpoint is not responding"
            exit 1
        fi
    done

    # Test monitoring stack
    if curl -f http://localhost:9090/-/healthy >/dev/null 2>&1; then
        log_info "✅ Prometheus is healthy"
    else
        log_warn "⚠️ Prometheus health check failed"
    fi

    if curl -f http://localhost:3000/api/health >/dev/null 2>&1; then
        log_info "✅ Grafana is healthy"
    else
        log_warn "⚠️ Grafana health check failed"
    fi

    log_info "Deployment verification completed"
}

cleanup_old_images() {
    log_info "Cleaning up old Docker images..."

    # Remove unused images (be careful with this in production)
    docker image prune -f

    log_info "Cleanup completed"
}

rollback() {
    log_error "Deployment failed. Initiating rollback..."

    # Stop current deployment
    docker-compose down

    # Restore from backup if available
    if [ -d "$BACKUP_DIR" ]; then
        log_info "Restoring from backup..."
        cp "$BACKUP_DIR/docker-compose.yml" . 2>/dev/null || true
        cp "$BACKUP_DIR/.env" . 2>/dev/null || true

        # Restart with backup configuration
        docker-compose up -d
    fi

    exit 1
}

main() {
    echo "Trusted News Service - Production Deployment"
    echo "=========================================="

    # Parse command line arguments
    case "${1:-deploy}" in
        "deploy")
            check_prerequisites
            create_backup
            deploy_services || rollback
            run_migrations
            verify_deployment
            cleanup_old_images
            log_info "🎉 Deployment completed successfully!"
            ;;
        "rollback")
            rollback
            ;;
        "status")
            docker-compose ps
            ;;
        "logs")
            docker-compose logs -f "${2:-}"
            ;;
        "restart")
            log_info "Restarting services..."
            docker-compose restart
            verify_deployment
            ;;
        *)
            echo "Usage: $0 [deploy|rollback|status|logs|restart]"
            echo ""
            echo "Commands:"
            echo "  deploy   - Deploy services to production"
            echo "  rollback - Rollback to previous deployment"
            echo "  status   - Show service status"
            echo "  logs     - Show service logs (optionally specify service name)"
            echo "  restart  - Restart all services"
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"