#!/bin/bash

# Rally Load Testing Setup Script
# This script sets up the Rally load testing environment

set -e

echo "🚀 Setting up Rally Load Testing Environment..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

# Check if Poetry is installed
if ! command -v poetry &> /dev/null; then
    echo "❌ Poetry is not installed. Please install Poetry first."
    exit 1
fi

# Install dependencies
echo "📦 Installing Python dependencies..."
poetry install

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cat > .env << EOF
# Elasticsearch version
ELASTIC_VERSION=8.12.2

# Rally configuration
RALLY_HOME=.rally

# Optional: Customize cluster settings
# ES_JAVA_OPTS="-Xms2g -Xmx2g"
EOF
    echo "✅ Created .env file with default settings"
fi

# Start Elasticsearch cluster
echo "🐳 Starting Elasticsearch cluster..."
poetry run poe cluster_up

# Wait for cluster to be ready
echo "⏳ Waiting for cluster to be ready..."
max_attempts=30
attempt=0

while [ $attempt -lt $max_attempts ]; do
    if curl -s http://localhost:9200/_cluster/health > /dev/null 2>&1; then
        echo "✅ Cluster is ready!"
        break
    fi
    echo "⏳ Waiting for cluster... (attempt $((attempt + 1))/$max_attempts)"
    sleep 10
    ((attempt++))
done

if [ $attempt -eq $max_attempts ]; then
    echo "❌ Cluster failed to start within expected time"
    exit 1
fi

# Test Rally installation
echo "🧪 Testing Rally installation..."
poetry run poe rally_help > /dev/null
echo "✅ Rally is working correctly"

# Show cluster status
echo "📊 Cluster Status:"
poetry run poe cluster_status

# Show available tracks
echo "📋 Available custom tracks:"
echo "  - ecommerce-products: E-commerce product catalog testing"
echo "  - log-aggregation: High-volume log ingestion testing"
echo "  - time-series-metrics: Time-series metrics and monitoring"

echo ""
echo "🎉 Setup complete! You can now run load tests with:"
echo "  poetry run poe rally_ecommerce"
echo "  poetry run poe rally_logs"
echo "  poetry run poe rally_metrics"
echo "  poetry run poe rally_quick_benchmark"
echo ""
echo "For more options, run: poetry run poe --help"