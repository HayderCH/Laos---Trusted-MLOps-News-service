-- Database initialization script for Trusted News Service
-- This script creates the necessary tables and indexes for production use

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create schemas
CREATE SCHEMA IF NOT EXISTS trusted_news;
SET search_path TO trusted_news, public;

-- Users table for authentication (if needed)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE,
    hashed_password VARCHAR(255),
    is_active BOOLEAN DEFAULT true,
    is_superuser BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Experiments table for A/B testing
CREATE TABLE IF NOT EXISTS experiments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(50) DEFAULT 'draft',
    traffic_split JSONB DEFAULT '{}',
    primary_metric VARCHAR(100),
    secondary_metrics JSONB DEFAULT '[]',
    start_date TIMESTAMP WITH TIME ZONE,
    end_date TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES users(id)
);

-- Experiment variants
CREATE TABLE IF NOT EXISTS experiment_variants (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    experiment_id UUID NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    weight DECIMAL(5,4) DEFAULT 0.0,
    config JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Model versions table
CREATE TABLE IF NOT EXISTS model_versions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    version VARCHAR(50) NOT NULL,
    model_type VARCHAR(100),
    framework VARCHAR(100),
    metrics JSONB DEFAULT '{}',
    artifacts_path VARCHAR(500),
    is_active BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deployed_at TIMESTAMP WITH TIME ZONE,
    UNIQUE(name, version)
);

-- Predictions log for monitoring
CREATE TABLE IF NOT EXISTS predictions_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    model_version_id UUID REFERENCES model_versions(id),
    experiment_id UUID REFERENCES experiments(id),
    input_data JSONB,
    prediction JSONB,
    confidence DECIMAL(5,4),
    processing_time_ms INTEGER,
    client_ip INET,
    user_agent TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
) PARTITION BY RANGE (created_at);

-- Create partitions for predictions_log (last 30 days)
DO $$
DECLARE
    start_date DATE := CURRENT_DATE - INTERVAL '30 days';
    end_date DATE := CURRENT_DATE + INTERVAL '1 day';
    partition_date DATE;
BEGIN
    partition_date := start_date;
    WHILE partition_date < end_date LOOP
        EXECUTE format('CREATE TABLE IF NOT EXISTS predictions_log_%s PARTITION OF predictions_log FOR VALUES FROM (%L) TO (%L)',
                      to_char(partition_date, 'YYYY_MM_DD'),
                      partition_date,
                      partition_date + INTERVAL '1 day');
        partition_date := partition_date + INTERVAL '1 day';
    END LOOP;
END $$;

-- API metrics table
CREATE TABLE IF NOT EXISTS api_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    endpoint VARCHAR(255) NOT NULL,
    method VARCHAR(10) NOT NULL,
    status_code INTEGER NOT NULL,
    response_time_ms INTEGER,
    request_size_bytes INTEGER,
    response_size_bytes INTEGER,
    client_ip INET,
    user_id UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
) PARTITION BY RANGE (created_at);

-- Create partitions for api_metrics (last 30 days)
DO $$
DECLARE
    start_date DATE := CURRENT_DATE - INTERVAL '30 days';
    end_date DATE := CURRENT_DATE + INTERVAL '1 day';
    partition_date DATE;
BEGIN
    partition_date := start_date;
    WHILE partition_date < end_date LOOP
        EXECUTE format('CREATE TABLE IF NOT EXISTS api_metrics_%s PARTITION OF api_metrics FOR VALUES FROM (%L) TO (%L)',
                      to_char(partition_date, 'YYYY_MM_DD'),
                      partition_date,
                      partition_date + INTERVAL '1 day');
        partition_date := partition_date + INTERVAL '1 day';
    END LOOP;
END $$;

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_experiments_status ON experiments(status);
CREATE INDEX IF NOT EXISTS idx_experiments_created_at ON experiments(created_at);
CREATE INDEX IF NOT EXISTS idx_experiment_variants_experiment_id ON experiment_variants(experiment_id);
CREATE INDEX IF NOT EXISTS idx_model_versions_active ON model_versions(is_active);
CREATE INDEX IF NOT EXISTS idx_predictions_log_model_version ON predictions_log(model_version_id);
CREATE INDEX IF NOT EXISTS idx_predictions_log_experiment ON predictions_log(experiment_id);
CREATE INDEX IF NOT EXISTS idx_predictions_log_created_at ON predictions_log(created_at);
CREATE INDEX IF NOT EXISTS idx_api_metrics_endpoint ON api_metrics(endpoint);
CREATE INDEX IF NOT EXISTS idx_api_metrics_created_at ON api_metrics(created_at);
CREATE INDEX IF NOT EXISTS idx_api_metrics_status ON api_metrics(status_code);

-- Full-text search indexes
CREATE INDEX IF NOT EXISTS idx_experiments_name_gin ON experiments USING gin (name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_experiments_description_gin ON experiments USING gin (description gin_trgm_ops);

-- Views for analytics
CREATE OR REPLACE VIEW experiment_performance AS
SELECT
    e.id,
    e.name,
    e.status,
    COUNT(p.id) as total_predictions,
    AVG(p.confidence) as avg_confidence,
    AVG(p.processing_time_ms) as avg_processing_time,
    COUNT(CASE WHEN p.confidence > 0.8 THEN 1 END) as high_confidence_predictions
FROM experiments e
LEFT JOIN predictions_log p ON e.id = p.experiment_id
GROUP BY e.id, e.name, e.status;

CREATE OR REPLACE VIEW api_performance AS
SELECT
    endpoint,
    method,
    status_code,
    COUNT(*) as request_count,
    AVG(response_time_ms) as avg_response_time,
    MIN(response_time_ms) as min_response_time,
    MAX(response_time_ms) as max_response_time,
    PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY response_time_ms) as p95_response_time,
    PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY response_time_ms) as p99_response_time
FROM api_metrics
WHERE created_at >= NOW() - INTERVAL '24 hours'
GROUP BY endpoint, method, status_code;

-- Row Level Security (RLS) policies (if needed)
-- ALTER TABLE users ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE experiments ENABLE ROW LEVEL SECURITY;

-- Create default admin user (change password in production!)
-- Password is 'admin123' - change this immediately!
INSERT INTO users (username, email, hashed_password, is_superuser)
VALUES ('admin', 'admin@trusted-news.local',
        '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewfLkIwF5qkZbQyK',
        true)
ON CONFLICT (username) DO NOTHING;

-- Insert sample experiment
INSERT INTO experiments (name, description, status, traffic_split, primary_metric)
VALUES ('default_experiment', 'Default A/B testing experiment', 'active',
        '{"control": 0.5, "treatment": 0.5}', 'accuracy')
ON CONFLICT DO NOTHING;

-- Insert sample model version
INSERT INTO model_versions (name, version, model_type, framework, is_active, metrics)
VALUES ('news-classifier', '1.0.0', 'transformer', 'pytorch', true,
        '{"accuracy": 0.87, "precision": 0.89, "recall": 0.85, "f1": 0.87}')
ON CONFLICT DO NOTHING;

-- Grant permissions
GRANT USAGE ON SCHEMA trusted_news TO trusted_news;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA trusted_news TO trusted_news;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA trusted_news TO trusted_news;

-- Create maintenance function for partition cleanup
CREATE OR REPLACE FUNCTION cleanup_old_partitions(days_old INTEGER DEFAULT 90)
RETURNS INTEGER AS $$
DECLARE
    partition_name TEXT;
    deleted_count INTEGER := 0;
BEGIN
    FOR partition_name IN
        SELECT tablename
        FROM pg_tables
        WHERE schemaname = 'trusted_news'
        AND tablename LIKE 'predictions_log_%'
        AND tablename < 'predictions_log_' || to_char(CURRENT_DATE - INTERVAL '90 days', 'YYYY_MM_DD')
    LOOP
        EXECUTE 'DROP TABLE IF EXISTS trusted_news.' || partition_name;
        deleted_count := deleted_count + 1;
    END LOOP;

    FOR partition_name IN
        SELECT tablename
        FROM pg_tables
        WHERE schemaname = 'trusted_news'
        AND tablename LIKE 'api_metrics_%'
        AND tablename < 'api_metrics_' || to_char(CURRENT_DATE - INTERVAL '90 days', 'YYYY_MM_DD')
    LOOP
        EXECUTE 'DROP TABLE IF EXISTS trusted_news.' || partition_name;
        deleted_count := deleted_count + 1;
    END LOOP;

    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Create function to get experiment statistics
CREATE OR REPLACE FUNCTION get_experiment_stats(experiment_uuid UUID)
RETURNS TABLE (
    total_predictions BIGINT,
    avg_confidence DECIMAL,
    avg_processing_time DECIMAL,
    high_confidence_ratio DECIMAL
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        COUNT(p.id)::BIGINT,
        ROUND(AVG(p.confidence)::DECIMAL, 4),
        ROUND(AVG(p.processing_time_ms)::DECIMAL, 2),
        ROUND((COUNT(CASE WHEN p.confidence > 0.8 THEN 1 END)::DECIMAL /
               NULLIF(COUNT(*), 0)::DECIMAL), 4)
    FROM predictions_log p
    WHERE p.experiment_id = experiment_uuid
    AND p.created_at >= CURRENT_DATE - INTERVAL '30 days';
END;
$$ LANGUAGE plpgsql;

-- Comments for documentation
COMMENT ON TABLE users IS 'User accounts for authentication and authorization';
COMMENT ON TABLE experiments IS 'A/B testing experiments configuration';
COMMENT ON TABLE experiment_variants IS 'Variants within A/B testing experiments';
COMMENT ON TABLE model_versions IS 'Versioned ML models with metadata';
COMMENT ON TABLE predictions_log IS 'Log of all model predictions for monitoring';
COMMENT ON TABLE api_metrics IS 'API endpoint performance metrics';

-- Create indexes on foreign keys for better performance
CREATE INDEX IF NOT EXISTS idx_predictions_log_experiment_id_created_at
ON predictions_log(experiment_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_api_metrics_endpoint_created_at
ON api_metrics(endpoint, created_at DESC);